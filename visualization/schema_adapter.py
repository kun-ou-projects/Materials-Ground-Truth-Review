
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent

sys.path.insert(
    0,
    str(PROJECT_ROOT / "new_prompt")
)

from cpmp_prompts_schemas import (
    NUM,
    TXT,
    BOOL01,
    STEP,
    GLOBAL_STEP,
    STRUCT_CODE,
    MECH_CODE,
    composition_processing_schema,
    microstructure_schema,
    properties_schema
)


NOT_REPORTED = {"const": "Not Reported"}


def integer_range(minimum, maximum=None):

    schema = {
        "type": "integer",
        "minimum": minimum
    }

    if maximum is not None:
        schema["maximum"] = maximum

    return schema


def convert_schema(hint):

    # Nested object
    if isinstance(hint, dict):

        return {
            "type": "object",
            "properties": {
                key: convert_schema(value)
                for key, value in hint.items()
            },
            "required": list(hint.keys()),
            "additionalProperties": False
        }

    # Array template
    if isinstance(hint, list):

        return {
            "type": "array",
            "items": convert_schema(hint[0])
            if hint else {}
        }

    # Shared type definitions
    if hint == NUM:
        return {
            "type": ["number", "string", "null"]
        }

    if hint == TXT:
        return {
            "type": ["string", "null"]
        }

    if hint == BOOL01:
        return {
            "anyOf": [
                integer_range(0, 1),
                NOT_REPORTED
            ]
        }

    if hint == STEP:
        return integer_range(1)

    if hint == GLOBAL_STEP:
        return {
            "anyOf": [
                integer_range(1),
                NOT_REPORTED
            ]
        }

    if hint == STRUCT_CODE:
        return {
            "anyOf": [
                integer_range(0, 17),
                NOT_REPORTED
            ]
        }

    if hint == MECH_CODE:
        return {
            "anyOf": [
                integer_range(1, 16),
                {"type": "null"}
            ]
        }

    # Temperature category
    if hint.startswith("integer 1-4"):
        return {
            "anyOf": [
                integer_range(1, 4),
                NOT_REPORTED
            ]
        }

    # Working condition
    if hint.startswith('"hot working"'):
        return {
            "enum": [
                "hot working",
                "cold working",
                "Not Reported"
            ]
        }

    # Figure-derived field type
    if hint.startswith('"annotated"'):
        return {
            "enum": [
                "annotated",
                "read_from_plot"
            ]
        }

    # Other chemical elements
    if hint.startswith("object or null"):
        return {
            "type": ["object", "null"],
            "additionalProperties": convert_schema(NUM)
        }

    # Elastic constants
    if hint.startswith("object ("):
        return {
            "anyOf": [
                {
                    "type": "object",
                    "additionalProperties": convert_schema(NUM)
                },
                NOT_REPORTED
            ]
        }

    # Processing parameters
    if hint.startswith("object,"):
        return {"type": "object"}

    # Other string fields
    return {"type": "string"}


SECTION_SCHEMAS = {
    "composition_processing": convert_schema(
        composition_processing_schema
    ),

    "microstructure": convert_schema(
        microstructure_schema
    ),

    "properties": convert_schema(
        properties_schema
    )
}


MATERIAL_SCHEMA = {
    "type": "object",

    "properties": {
        **SECTION_SCHEMAS,

        "processing_route": {
            "type": "object"
        },

        "figure_check": {
            "type": "array"
        }
    },

    "required": [
        "composition_processing",
        "processing_route",
        "microstructure",
        "properties",
        "figure_check"
    ],

    "additionalProperties": False
}


PAPER_SCHEMA = {
    "type": "object",
    "minProperties": 1,
    "additionalProperties": MATERIAL_SCHEMA
}
