import os
# from contextlib import redirect_stdout, redirect_stderr

from config import *
from agent.core import LLMAgent

def main():
    agent = LLMAgent()
    agent.run()

if __name__ == "__main__":
    main()