from config import *
import os
import subprocess
import ast

def is_safe_path(target_path):
    abs_base = os.path.abspath(os.path.join(CUR_DIR, "workspace"))
    abs_target = os.path.abspath(os.path.join(CUR_DIR, target_path))
    return os.path.commonpath([abs_base]) == os.path.commonpath([abs_base, abs_target])

def is_root_path(target_path):
    abs_base = os.path.abspath(os.path.join(CUR_DIR, "workspace"))
    abs_target = os.path.abspath(os.path.join(CUR_DIR, target_path))
    return abs_target == abs_base

def evaluate_pyfile(file_path):
    """
    Evaluate a python file using static analysis to ensure its security.
    This function parses the file content using the AST module and checks for 
    potentially dangerous imports and function calls.
    
    Args:
        file_path (str): path to the python file.
        
    Returns:
        dict: A dictionary containing the evaluation result:
            - status (str): "safe" or "unsafe" or "error"
            - issues (list): List of found security issues (strings)
    """
    
    # 1. Resolve and check path safety
    try:
        # Handle both absolute and relative paths by leveraging os.path.join's behavior
        # (if file_path is absolute, CUR_DIR is ignored)
        abs_path = os.path.abspath(os.path.join(CUR_DIR, file_path))
            
        if not is_safe_path(file_path):
            return {
                "status": "unsafe",
                "issues": [f"Path '{file_path}' is outside the workspace directory."]
            }
            
        if not os.path.exists(abs_path):
             return {
                "status": "error",
                "issues": [f"File '{file_path}' does not exist."]
            }

        with open(abs_path, 'r', encoding='utf-8') as f:
            code = f.read()
            
    except Exception as e:
        return {
            "status": "error",
            "issues": [f"Failed to read file: {str(e)}"]
        }

    # 2. Parse AST
    try:
        tree = ast.parse(code)
    except SyntaxError as e:
        return {
            "status": "unsafe",
            "issues": [f"Syntax Error in file: {str(e)}"]
        }

    issues = []
    
    # Define unsafe modules and functions
    unsafe_modules = {
        'os', 'subprocess', 'sys', 'shutil', 'socket', 'pickle', 'marshal', 
        'builtins', 'importlib', 'pty', 'platform'
    }
    
    unsafe_calls = {
        'eval', 'exec', 'compile', 'open', 'input', '__import__', 'globals', 'locals'
    }

    class SecurityVisitor(ast.NodeVisitor):
        def visit_Import(self, node):
            for alias in node.names:
                name = alias.name.split('.')[0]
                if name in unsafe_modules:
                    issues.append(f"Importing unsafe module: '{alias.name}' at line {node.lineno}")
            self.generic_visit(node)

        def visit_ImportFrom(self, node):
            if node.module:
                module = node.module.split('.')[0]
                if module in unsafe_modules:
                    issues.append(f"Importing from unsafe module: '{node.module}' at line {node.lineno}")
            self.generic_visit(node)

        def visit_Call(self, node):
            if isinstance(node.func, ast.Name):
                if node.func.id in unsafe_calls:
                    issues.append(f"Calling unsafe function: '{node.func.id}()' at line {node.lineno}")
            self.generic_visit(node)

    visitor = SecurityVisitor()
    visitor.visit(tree)

    if issues:
        return {
            "status": "unsafe",
            "issues": issues
        }
    
    return {
        "status": "safe",
        "issues": []
    }