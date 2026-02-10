import contextlib
from openai import OpenAI
from pathlib import Path
import logging
import importlib
import inspect
try:
    import keyboard
except ImportError:
    keyboard = None
import sys
import threading
import time
from contextlib import redirect_stdout, redirect_stderr

from config import *
from agent.parser import parse_text_function_call

class LLMAgent:
    def __init__(self) -> None:
        self.functions_dict = {}
        
        self.client = OpenAI(
            base_url=SETTINGS.get('base_url'),
            api_key=SETTINGS.get('api_key'),  
        )

        self.update_system_prompt_and_function_dict()
        self.goal = []
        self.history = []
        self.pausing = False
        self.execution_settings = {
            'user_input_during_running': False,
        }

        if not os.path.exists(os.path.join(CUR_DIR, "runtime")):
            os.makedirs(os.path.join(CUR_DIR, "runtime"), exist_ok=True)

        with open(os.path.join(CUR_DIR, "runtime/full_system_prompt.txt"), 'w', encoding='utf-8') as f:
            f.write(self.full_system_prompt)
        
        # self.response_format = ResponseFormat
    
    def keyboard_listener(self):
        if keyboard is None:
            print("Keyboard module not available. Pause/Resume disabled.")
            return

        try:
            print("Keyboard listener started. Press \ to pause/resume.")
            self.pausing = False
            pressed = False
            while True:
                try:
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
                except ImportError:
                     # This happens if keyboard is imported but underlying libs are missing (e.g. on Linux without X)
                     print("Keyboard control disabled (ImportError during execution).")
                     break
                except Exception:
                    # Often 'You must be root...'
                    print("Keyboard control disabled (Permission denied or other error).")
                    break
        except Exception as e:
            print(f"Keyboard listener failed to start: {e}")

    def update_system_prompt_and_function_dict(self):
        with open(str(Path(__file__).parent/"system_prompt.txt"), 'r', encoding='utf-8') as f:
            self.system_prompt = f.read()
            
        with open(str(Path(__file__).parent/"function_prompt.txt"), 'r', encoding='utf-8') as f:
            self.function_prompt = f.read()

        with open(str(Path(__file__).parent/"function_docs.txt"), 'w', encoding='utf-8') as f:
            f.write("### Available functions:\n\n")
            self.functions_dict = {}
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

        with open(str(Path(__file__).parent/"function_docs.txt"), 'r', encoding='utf-8') as f:
            self.function_docs = f.read()

        self.full_system_prompt = f"{self.system_prompt}\n\n{self.function_prompt}\n\n{self.function_docs}"

    def get_normal_response(self):
        response=self.client.chat.completions.create(
            model=SETTINGS.get('model'),
            messages=self.history,
            temperature=SETTINGS.get('temperature', 0.6),
        )

        return response.choices[0].message.content

    def get_response(self, history, stream=False):
        response = self.client.chat.completions.create(
            model=SETTINGS.get('model'),
            messages=[{"role": "system", "content": self.full_system_prompt}] + history,
            temperature=SETTINGS.get('temperature', 0.6),
            stream=stream,
        )

        # output the response in real-time
        if stream:
            response_content = ""
            for chunk in response:
                if chunk.choices[0].delta.content:
                    content = chunk.choices[0].delta.content
                    print(content, end="", flush=True)
                    response_content += content
            print("")
        else:
            response_content = response.choices[0].message.content
        
        # Try to parse function call
        parsed_call = parse_text_function_call(response_content)
        
        if parsed_call:
             return {"type": "function_call", "content": response_content, "call": parsed_call}
        
        return {"type": "text", "content": response_content}

    def get_prev_output(self):
        with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'r', encoding='utf-8') as f:
            content = f.read()
        
        # Clear the file
        with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'w', encoding='utf-8') as f:
            f.write("")

        return content if content else ""

    def execute_tool(self, call_data):
        func = self.functions_dict.get(call_data['function'])
        if func: return func(**call_data['args'])
        
    def run_once(self, history):
        response = self.get_response(history, stream=SETTINGS.get('stream_output', False))
        call = response.get('call')
        if call:
            try:
                output = self.execute_tool(call)
            except SystemExit:
                # print("\n[Agent]: ", response['content'])
                raise
            
            with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'w', encoding='utf-8') as f:
                if output:
                    f.write(output)
                else:
                    f.write("Successfully executed")
        else:
            with open(str(Path(__file__).parent.parent/"runtime/output.txt"), 'w', encoding='utf-8') as f:
                f.write("continue")

        return response['content']

    def run(self):
        t = threading.Thread(target=self.keyboard_listener, daemon=True)
        t.start()
        # user should input the goal
        goal = input("Input the goal to Agent: ")
        self.goal.append({
            "role": "user", 
            "content": goal
        })
        print("\n[User]: ", goal)
        # check if activity.log exists, if not, create it
        if not os.path.exists(os.path.join(CUR_DIR, "logs/activity.log")):
            os.makedirs(os.path.join(CUR_DIR, "logs"), exist_ok=True)
            with open(os.path.join(CUR_DIR, "logs/activity.log"), 'w', encoding='utf-8') as f:
                f.write("")

        with open(os.path.join(CUR_DIR, "logs/activity.log"), 'a', encoding='utf-8') as f:
            f.write(f"\n=========== new session started at {time.strftime('%Y-%m-%d %H:%M:%S', time.localtime())} ===========\n")
            f.write(f"\n[User]: {goal}\n")
            while True:
                if not self.pausing:
                    try:
                        # catch all output and error message to activity.log
                        with redirect_stdout(f), redirect_stderr(f): 
                            prev_output = self.get_prev_output()
                            if prev_output:
                                self.history.append({
                                    "role": "user", 
                                    "content": f"After the previous run, here is the output:\n{prev_output}\n"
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
                                        user_input = "Continue"

                                    print(f"\n[User Input]: {user_input}")
                                    self.history.append({"role": "user", "content": user_input})

                            print("\n[Agent]: ", end="", flush=True)
                            response = self.run_once(self.goal + self.history) # to ensure the goal is always in the history
                            self.history.append({"role": "assistant", "content": response})

                        # cut the history to make it shorter than a number of tokens
                        context_length = 0
                        for i in range(-1, -(len(self.history) + 1), -1):
                            context_length += len(self.history[i]['content'])
                            if context_length > SETTINGS['max_history_tokens']:
                                self.history = self.history[i:]
                                break

                    except Exception as e:
                        print(f"An error occurred: {e}")
                        break
                else:
                    time.sleep(0.05)