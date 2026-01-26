from config import *
import os

def is_safe_path(target_path):
    abs_base = os.path.abspath(os.path.join(CUR_DIR, "workspace"))
    abs_target = os.path.abspath(os.path.join(CUR_DIR, target_path))
    return os.path.commonpath([abs_base]) == os.path.commonpath([abs_base, abs_target])

def is_root_path(target_path):
    abs_base = os.path.abspath(os.path.join(CUR_DIR, "workspace"))
    abs_target = os.path.abspath(os.path.join(CUR_DIR, target_path))
    return abs_target == abs_base