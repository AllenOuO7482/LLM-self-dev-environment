from pydantic import BaseModel, Field
from typing import List, Dict, Set, Union, Literal

all_arg_types: list[BaseModel] = []

def _register_args(cls):
    all_arg_types.append(cls)
    return cls

# basic argument structure
# TODO: figure out how to use Field.default_factory

@_register_args
class IntArg(BaseModel):
    arg_type: Literal["integer"] = "integer"
    # key: str = Field(description="param's name (ex: 'count')")
    # value: int = Field(description="int value")
    key: str
    value: int

@_register_args
class FloatArg(BaseModel):
    arg_type: Literal["float"] = "float"
    # key: str = Field(description="param's name (ex: 'length_cm')")
    # value: float = Field(description="float value")
    key: str
    value: float

@_register_args
class StringArg(BaseModel):
    arg_type: Literal["string"] = "string"
    # key: str = Field(description="param's name (ex: 'user_name')")
    # value: str = Field(description="str value")
    key: str
    value: str

@_register_args
class BoolArg(BaseModel):
    arg_type: Literal["boolean"] = "boolean"
    # key: str = Field(description="param's name (ex: 'is_active')")
    # value: bool = Field(description="bool value")
    key: str
    value: bool

basic_types_union = Union[IntArg, FloatArg, StringArg, BoolArg]

# multi-arguments structure
# due to the openai limitations, we removed nested structure temporarily

@_register_args
class ListArg(BaseModel):
    arg_type: Literal["list"] = "list"
    # key: str = Field(description="param's name (ex: 'data_lst')")
    # value: List[basic_types_union] = Field(description="list contains objects") 
    key: str
    value: List[basic_types_union]

@_register_args
class DictArg(BaseModel):
    arg_type: Literal["dictionary"] = "dictionary"
    # key: str = Field(description="param's name (ex: 'metadata')")
    # value: Dict[str, basic_types_union] = Field(description="dict contains keys and values")
    key: str
    value: Dict[str, basic_types_union]

@_register_args
class SetArg(BaseModel):
    arg_type: Literal["set"] = "set"
    # key: str = Field(description="param's name (ex: 'num_set')")
    # value: Set[basic_types_union] = Field(description="set contains objects")
    key: str
    value: Set[basic_types_union]

all_arg_types_union = Union[tuple(all_arg_types)]

types_map = {
    "all_arg_types_union": all_arg_types_union,
    **{cls.__name__: cls for cls in all_arg_types}
}

for model_cls in all_arg_types:
    try:
        model_cls.model_rebuild(_types_namespace=types_map)
    except Exception as e:
        pass

class FunctionArgs(BaseModel):
    args: List[all_arg_types_union]