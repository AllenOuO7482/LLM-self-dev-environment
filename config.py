from pathlib import Path
import os
from pydantic import BaseModel

CUR_DIR = str(Path(__file__).parent)

SETTINGS = {
    'base_url': os.getenv('LLM_base_url', 'http://127.0.0.1:1234/v1'),
    'api_key': os.getenv('LLM_api_key', 'lm-studio'),
    'model': os.getenv('LLM_model', 'google/gemma-3-12b'),
    'temperature': float(os.getenv('LLM_temperature', 0.6)),
    'auto_terminate_on_idle': os.getenv('LLM_auto_terminate', 'True').lower() == 'true',
    'stream_output': os.getenv('LLM_stream_output', 'True').lower() == 'true',
    'max_history_tokens': os.getenv('max_history_tokens', 2048),
}
