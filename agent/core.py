from openai import OpenAI
from pathlib import Path
import logging
import importlib
import inspect

from config import *
from tools import *
# from agent.parser import parse
# from tools.args import FunctionArgs

# class ResponseFormat(BaseModel):
#     content: str = Field(description="The response message to the user.")
#     command: Optional[str] = Field(description="The command to execute (e.g. 'run_code'). Return None if no command is needed.")
#     params: Optional[FunctionArgs] = Field(default=None, description="The parameters for the command. Return None if no command is needed.")

class LLMAgent:
    def __init__(self) -> None:
        self.client = OpenAI(
            base_url=SETTINGS.get('base_url'),
            api_key=SETTINGS.get('api_key'),  
        )

        with open(str(Path(__file__).parent/"system_prompt.txt"), 'r') as f:
            self.system_prompt = f.read()
            
        with open(str(Path(__file__).parent/"function_prompt.txt"), 'r') as f:
            self.function_prompt = f.read()

        with open(str(Path(__file__).parent/"function_docs.txt"), 'w') as f:
            f.write("Available functions:\n\n")
            modules = [importlib.import_module(name) for name in ['tools.files', 'tools.basics', 'runtime.custom_functions']]
            for module in modules:
                functions = inspect.getmembers(module, predicate=inspect.isfunction)
                for func in functions:
                    signature = inspect.signature(func[1])
                    doc = inspect.getdoc(func[1])
                    f.write(f"{func[0]}{signature}\n")

                    if doc is not None:
                        f.write(f"    {repr(doc)}\n\n") 
                    else:
                        f.write("\n")

        with open(str(Path(__file__).parent/"function_docs.txt"), 'r') as f:
            self.function_docs = f.read()

        full_system_prompt = f"{self.system_prompt}\n\n{self.function_prompt}\n\n{self.function_docs}"
        
        self.history = [{"role": "system", "content": full_system_prompt}]
        # self.response_format = ResponseFormat
        
    def get_normal_response(self):
        response=self.client.chat.completions.create(
            model=SETTINGS.get('model'),  
            messages=self.history,
            temperature=0.6,
        )

        return response.choices[0].message.content

    def get_response(self):
        response = self.client.chat.completions.create(
            model=SETTINGS.get('model'),  
            messages=self.history,
            temperature=0.6,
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
        with open(str(Path(__file__).parent/"runtime/output.txt"), 'r') as f:
            content = f.read()
        
        with open(str(Path(__file__).parent/"runtime/output.txt"), 'w') as f:
            f.write("")

        return content if content else "No previous output."
        
    def run(self):
        pass