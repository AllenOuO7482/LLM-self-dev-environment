"""
currently deprecated
"""

from pydantic import BaseModel, Field

class FunctionArgs(BaseModel):
    data_type: str
    var_name: str
    value: str