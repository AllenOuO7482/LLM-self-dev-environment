from openai import OpenAI
from pathlib import Path
import logging
import importlib
import inspect
import keyboard
import sys
import threading
import time
from contextlib import redirect_stdout, redirect_stderr

from config import *


class LLMAgent:
    def __init__(self) -> None:
        self.functions_dict = {}
        
        self.client = OpenAI(
            base_url=SETTINGS.get('base_url'),
            api_key=SETTINGS.get('api_key'),  
        )

        with open(str(Path(__file__).parent/"system_prompt.txt"), 'r') as f:
            self.system_prompt = f.read()
            
        with open(str(Path(__file__).parent/"function_prompt.txt"), 'r') as f:
            self.function_prompt = f.read()

        with open(str(Path(__file__).parent/"function_docs.txt"), 'w') as f:
            f.write("### Available functions:\n\n")
            modules = [importlib.import_module(name) for name in ['tools.files', 'tools.basics', 'runtime.custom_functions']]
            for module in modules:
                functions = inspect.getmembers(
                    module, 
                    predicate=lambda x: inspect.isfunction(x) and not (
                        x.__name__.startswith('_') or 
                        x.__name__.startswith('is')
                    )
                )
                for func in functions:
                    signature = inspect.signature(func[1])
                    doc = inspect.getdoc(func[1])
                    f.write(f"{func[0]}{signature}\n")

                    if doc is not None:
                        f.write(f"    {repr(doc)}\n\n") 
                    else:
                        f.write("\n")
                
                self.functions_dict.update(getattr(module, "functions_dict", {}))

        with open(str(Path(__file__).parent/"function_docs.txt"), 'r') as f:
            self.function_docs = f.read()

        self.full_system_prompt = f"{self.system_prompt}\n\n{self.function_prompt}\n\n{self.function_docs}"
        
        self.history = []
        self.pausing = False
        self.execution_settings = {
            'user_input_during_running': False,
        }

        with open(str(Path(__file__).parent.parent/"runtime/full_system_prompt.txt"), 'w') as f:
            f.write(self.full_system_prompt)
        
        # self.response_format = ResponseFormat
    
    def keyboard_listener(self):
        print("Keyboard listener started. Press \ to pause/resume.")
        self.pausing = False
        pressed = False
        while True:
            if keyboard.is_pressed('\\') and not pressed:
                self.pausing = not self.pausing
                if self.pausing:
                    print("Pausing...")
                else:
                    print("Resuming...")

            else:
                for i, key in enumerate(self.execution_settings.keys()):
                    if keyboard.is_pressed(str(i)) and not pressed:
                        pressed = True
                        self.execution_settings[key] = not self.execution_settings[key]
                        if self.execution_settings[key]:
                            print(f"{key} is now enabled.")
                        else:
                            print(f"{key} is now disabled.")
            
            time.sleep(0.05)

    def get_normal_response(self):
        response=self.client.chat.completions.create(
            model=SETTINGS.get('model'),
            messages=self.history,
            temperature=SETTINGS.get('temperature', 0.6),
        )

        return response.choices[0].message.content

    def get_response(self, history):
        response = self.client.chat.completions.create(
            model=SETTINGS.get('model'),
            messages=[{"role": "system", "content": self.full_system_prompt}] + history,
            temperature=SETTINGS.get('temperature', 0.6),
            # response_format=self.response_format,
        )

        response_content = response.choices[0].message.content
        
        # Try to parse function call
        from agent.parser import parse_text_function_call
        parsed_call = parse_text_function_call(response_content)
        
        if parsed_call:
             return {"type": "function_call", "content": response_content, "call": parsed_call}
        
        return {"type": "text", "content": response_content}

    def get_prev_output(self):
        with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'r') as f:
            content = f.read()
        
        # Clear the file
        with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'w') as f:
            f.write("")

        return content if content else ""

    def execute_tool(self, call_data):
        func = self.functions_dict.get(call_data['function'])
        if func: return func(**call_data['args'])

    def update_system_prompt(self):
        pass
        
    def run_once(self, history):
        response = self.get_response(history)
        call = response.get('call')
        if call:
            try:
                output = self.execute_tool(call)
            except SystemExit:
                print("\n[Agent]: ", response['content'])
                raise

            with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'w') as f:
                f.write(output)
        return response['content']

    def run(self):
        t = threading.Thread(target=self.keyboard_listener, daemon=True)
        t.start()
        # user should input the goal
        goal = input("Input the goal to Agent: ")
        self.history.append({
            "role": "user", 
            "content": goal
        })
        print("\n[User]: ", goal)
        
        with open(os.path.join(CUR_DIR, "logs/activity.log"), 'a', encoding='utf-8') as f:
            f.write(f"\n=========== new session started at {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())} ===========\n")
            f.write(f"\n[User]: {goal}\n")
            while True:
                if not self.pausing:
                    with redirect_stdout(f), redirect_stderr(f):
                        prev_output = self.get_prev_output()
                        if prev_output:
                            self.history.append({
                                "role": "user", 
                                "content": f"After the previous run, here is the output: {prev_output}"
                            })

                            print("\n[User]: ", prev_output)
                        
                        # If no tool output and last message was assistant, this might be an infinite loop or idle state
                        if not prev_output and self.history and self.history[-1]['role'] == 'assistant' and self.history[-1]['content'] in ('', '\n') :
                            if SETTINGS.get('auto_terminate_on_idle', False):
                                print("\n[System]: Auto-terminating due to idle state.")
                                break
                            else:
                                sys.__stdout__.write("\n[Agent WAITING for input. Type message or Press Enter to continue...]: ")
                                sys.__stdout__.flush()
                                user_input = sys.stdin.readline().strip()
                                
                                if not user_input:
                                    user_input = "Please continue."

                                print(f"\n[User Input]: {user_input}")
                                self.history.append({"role": "user", "content": user_input})

                        response = self.run_once(self.history)
                        self.history.append({"role": "assistant", "content": response})
                        print("\n[Agent]: ", response)

                else:
                    time.sleep(0.05)