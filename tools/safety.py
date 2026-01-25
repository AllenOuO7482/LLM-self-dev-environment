from config import *
import os

def is_safe_path(target_path):
    abs_base = os.path.abspath(os.path.join(CUR_DIR, "workspace"))
    abs_target = os.path.abspath(os.path.join(CUR_DIR, target_path))
    return os.path.commonpath([abs_base]) == os.path.commonpath([abs_base, abs_target]) and abs_base != abs_target

def is_path_exist(target_path):
    return os.path.exists(target_path)