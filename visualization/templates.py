
from schema_adapter import (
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


def create_template(hint):

    if isinstance(hint, dict):

        return {
            key: create_template(value)
            for key, value in hint.items()
        }

    if isinstance(hint, list):
        return []

    if hint == MECH_CODE:
        return None

    if hint == STEP:
        return 1

    if hint.startswith("object or null"):
        return None

    if hint.startswith("object,"):
        return {}

    return "Not Reported"


def new_testing_record():

    return create_template(
        properties_schema["Records"][0]
    )


def new_material(material_name):

    cp = create_template(
        composition_processing_schema
    )

    cp["Material"] = material_name

    microstructure = create_template(
        microstructure_schema
    )

    properties = create_template(
        properties_schema
    )

    properties["Records"] = [
        new_testing_record()
    ]

    return {
        "composition_processing": cp,

        "processing_route": {
            "Route": [],
            "Route_String": "Not Reported",
            "Issues": []
        },

        "microstructure": microstructure,

        "properties": properties,

        "figure_check": []
    }
