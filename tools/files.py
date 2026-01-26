"""
file management functions
if file paths are not absolute, they are relative to 'workspace'

legal file paths:
- 'test.py' = 'workspace/test.py'
- 'workspace/test.py' = 'workspace/test.py'
- 'folder1/folder2/test.py' = 'workspace/folder1/folder2/test.py'

illegal file paths:
- '../../test.py'
- 'workspace', 'workspace/'
- ''
- 'C:/Users/user/Desktop/test.py'
"""

import os
import sys
import shutil
from pathlib import Path
import inspect

from config import CUR_DIR
from tools.safety import is_safe_path, is_root_path

def _resolve_path(file_path: str) -> str:
    """
    Resolve the file path to an absolute path.
    Handles paths starting with 'workspace' or not.
    """
    # Normalize path separators
    clean_path = str(Path(file_path)).replace('\\', '/')
    
    # Check if it starts with 'workspace' (as a directory)
    # matching 'workspace' or 'workspace/...'
    if clean_path == 'workspace' or clean_path.startswith('workspace/'):
        return os.path.abspath(os.path.join(CUR_DIR, file_path))
    else:
        return os.path.abspath(os.path.join(CUR_DIR, 'workspace', file_path))

def read_file(file_path: str) -> str:
    full_path = _resolve_path(file_path)
    
    if not is_safe_path(full_path):
        return f"Error: Path '{file_path}' is not safe to access."
        
    if not os.path.exists(full_path):
        return f"Error: File '{file_path}' does not exist."
        
    if not os.path.isfile(full_path):
        return f"Error: '{file_path}' is not a file."
        
    try:
        with open(full_path, 'r', encoding='utf-8') as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"

def write_file(file_path: str, content: str) -> None:
    full_path = _resolve_path(file_path)
    
    if not is_safe_path(full_path):
        return f"Error: Path '{file_path}' is not safe to access."
    
    try:
        # Create parent directories if they don't exist
        os.makedirs(os.path.dirname(full_path), exist_ok=True)
        
        with open(full_path, 'w', encoding='utf-8') as f:
            f.write(content)
        return f"Successfully wrote to '{file_path}'"
    except Exception as e:
        return f"Error writing file: {str(e)}"

def delete_file(file_path: str) -> None:
    full_path = _resolve_path(file_path)
    
    if not is_safe_path(full_path):
        return f"Error: Path '{file_path}' is not safe to delete."
        
    if not os.path.exists(full_path):
        return f"Error: File '{file_path}' does not exist."
        
    if not os.path.isfile(full_path):
        return f"Error: '{file_path}' is not a file."
        
    try:
        os.remove(full_path)
        return f"Successfully deleted '{file_path}'"
    except Exception as e:
        return f"Error deleting file: {str(e)}"

def create_folder(file_path: str) -> None:
    full_path = _resolve_path(file_path)
    
    if not is_safe_path(full_path):
        return f"Error: Path '{file_path}' is not safe to access."
        
    try:
        os.makedirs(full_path, exist_ok=True)
        return f"Successfully created folder '{file_path}'"
    except Exception as e:
        return f"Error creating folder: {str(e)}"

def delete_folder(file_path: str) -> None:
    full_path = _resolve_path(file_path)
    
    if not is_safe_path(full_path) or is_root_path(full_path):
        return f"Error: Path '{file_path}' is not safe to delete."
        
    if not os.path.exists(full_path):
        return f"Error: Folder '{file_path}' does not exist."
        
    if not os.path.isdir(full_path):
        return f"Error: '{file_path}' is not a directory."
        
    try:
        shutil.rmtree(full_path)
        return f"Successfully deleted folder '{file_path}'"
    except Exception as e:
        return f"Error deleting folder: {str(e)}"

module = sys.modules['tools.files']
functions = inspect.getmembers(
    module, 
    predicate=lambda x: inspect.isfunction(x) and not (
        x.__name__.startswith('_') or 
        x.__name__.startswith('is')
    )
)

functions_dict = {}
for func in functions:
    functions_dict[func[0]] = func[1]