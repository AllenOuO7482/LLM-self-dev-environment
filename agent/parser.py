import re
import ast

def parse_text_function_call(text: str):
    """
    Parses a string looking for the format: *used function_name(arg1=val1, arg2=val2)*
    
    Rules:
    - start with *used, end with *
    - Arguments must be keyword arguments (key=value)
    - Values must be literals (strings, numbers, booleans, None, lists/dicts of literals)
    - Variables are NOT allowed (e.g. var1=x is invalid)
    
    Returns:
        dict: {'function': str, 'args': dict} if successful
        None: if pattern not found or validation fails
    """
    # Regex pattern: *used function_name(...) *
    pattern = r"\*used\s+([a-zA-Z_]\w*)\s*\((.*?)\)\s*\*"
    
    match = re.search(pattern, text, re.DOTALL)
    
    if not match:
        return None
    
    func_name = match.group(1)
    args_str = match.group(2)
    
    args = {}
    if not args_str.strip():
        return {"function": func_name, "args": args}
    
    try:
        dummy_code = f"dummy({args_str})"
        tree = ast.parse(dummy_code)
        
        if not isinstance(tree.body[0], ast.Expr) or not isinstance(tree.body[0].value, ast.Call):
            print("Format Error: extracted string is not a valid call parameter list.")
            return None
            
        call_node = tree.body[0].value
        
        if call_node.args:
            print("Format Error: Positional arguments are not allowed. Use key=value.")
            return None
            
        for keyword in call_node.keywords:
            key = keyword.arg
            value_node = keyword.value
            
            try:
                val = ast.literal_eval(value_node)
                args[key] = val
            except ValueError:
                print(f"Format Error: Argument '{key}' has a non-literal value.")
                return None
        
        return {"function": func_name, "args": args}

    except SyntaxError as e:
        print(f"Syntax Error in arguments: {e}")
        return None
    except Exception as e:
        print(f"Unexpected parsing error: {e}")
        return None