from config import *
from tools import base, safety
import os
from contextlib import redirect_stdout, redirect_stderr

def tasks_wrapper():
    """
    ## params
    target: expect a sub-path starting with 'workspace'
    """

    target = 'workspace/../..'
    if safety.is_safe_path(target):
        print("safe")
    else:
        print("not safe")

    if safety.is_path_exist(target):
        print("exist")
    else:
        print("not exist")

def main():
    with open(os.path.join(CUR_DIR, "logs/output.txt"), 'w', encoding='utf-8') as f:
        with redirect_stdout(f), redirect_stderr(f):
            tasks_wrapper()

if __name__ == "__main__":
    main()