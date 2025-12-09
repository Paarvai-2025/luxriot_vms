import json
from dataclasses import dataclass, asdict, fields, is_dataclass
from typing import Type, TypeVar, cast, get_type_hints, get_origin, get_args

T = TypeVar('T', bound='DataClassJsonSerializable')


@dataclass
class DataClassJsonSerializable:
    """ 
    A dataclass that can be serialized to and deserialized from JSON.

    Inherit from this class to add JSON serialization and deserialization
    to your dataclass.

    Example:

    @dataclass
    class Person(DataClassJsonSerializable):
        name: str
        age: int

    person = Person(name='Alice', age=30) # Create a new instance

    json_str = person.to_json() # Serialize to JSON

    new_person = Person.from_json(json_str) # Deserialize from JSON

    """

    def to_json(self, indent=None) -> str:
        return json.dumps(asdict(self), indent=indent)

    def to_dict(self) -> dict:
        return asdict(self)

    @classmethod
    def from_json(cls: Type[T], json_str: str) -> T:
        if not is_dataclass(cls):
            raise TypeError('from_json must be called with a dataclass type')

        data = json.loads(json_str)
        field_names = {f.name for f in fields(cls)}
        filtered_data = {k: v for k, v in data.items() if k in field_names}

        # Get type hints for the class fields
        type_hints = get_type_hints(cls)

        # Check types
        for key, value in filtered_data.items():
            expected_type = type_hints.get(key)
            if expected_type:
                origin = get_origin(expected_type)
                args = get_args(expected_type)
                if origin is list and isinstance(value, list):
                    if not all(isinstance(item, args[0]) for item in value):
                        raise TypeError(f"Expected type {expected_type} for field '{key}', but got {type(value)}")
                elif not isinstance(value, expected_type):
                    raise TypeError(f"Expected type {expected_type} for field '{key}', but got {type(value)}")

        return cast(T, cls(**filtered_data))
