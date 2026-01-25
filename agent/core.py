from openai import OpenAI
from pathlib import Path
import logging
from pydantic import BaseModel, Field
from typing import List, Optional

from config import *
# from agent.parser import parse
from tools.args import FunctionArgs

class ResponseFormat(BaseModel):
    content: str = Field(description="output your main thought")
    command: Optional[str] = Field(default=None, description="the command to execute (if any)")
    params: Optional[FunctionArgs] = Field(default=None, description="the parameters for the command (if any)")

class LLMAgent:
    def __init__(self) -> None:
        with open(str(Path(__file__).parent/"system_prompt.txt"), 'r') as f:
            self.system_prompt = f.read()
        
        self.history = [{"role": "system", "content": self.system_prompt}]
        self.client = OpenAI(
            base_url=SETTINGS.get('base_url'),
            api_key=SETTINGS.get('api_key'),  
        )

        self.response_format = ResponseFormat
        
    def get_normal_response(self):
        response=self.client.chat.completions.create(
            model=SETTINGS.get('model'),  
            messages=self.history,
            temperature=0.6,
        )

        return response.choices[0].message.content

    def get_response(self):
        response = self.client.chat.completions.parse(
            model=SETTINGS.get('model'),  
            messages=self.history,
            temperature=0.6,
            response_format=self.response_format,
        )

        return response.choices[0].message.parsed

    def run(self):
        pass