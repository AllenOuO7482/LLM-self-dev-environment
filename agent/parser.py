import json
from tools import base

def parse(text: str):
    try:
        fm_dict = json.loads(text)
    except:
        raise Exception("Incorrect format in raw string")

    content = fm_dict.get('content')
    command_str = fm_dict.get('command')
    params_str = fm_dict.get('params')

    if hasattr(base, command_str):
        command = getattr(base, command_str)
    else:
        command = None

    try:
        params = json.loads(params_str)
    except:
        raise Exception("Incorrect format in params")

    return content, command, params