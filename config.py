from pathlib import Path
import os
from pydantic import BaseModel

CUR_DIR = str(Path(__file__).parent)

SETTINGS = {
    'base_url': 'http://127.0.0.1:1234/v1',
    'api_key': 'lm-studio',
    'model': 'google/gemma-3-12b',
    'temperature': 0.6,
    'auto_terminate_on_idle': True,
    'stream_output': True
}
