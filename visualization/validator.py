
import math

from jsonschema import Draft202012Validator

from schema_adapter import PAPER_SCHEMA
from editor import flatten_json


validator = Draft202012Validator(PAPER_SCHEMA)


def is_number(value):

    return (
        isinstance(value, (int, float))
        and not isinstance(value, bool)
    )


def validate_paper(data):

    issues = []

    def add_issue(level, path, value, message):

        issues.append({
            "Level": level,
            "Field": " / ".join(map(str, path)),
            "Value": str(value),
            "Message": message
        })

    # =====================================
    # 1. JSON Schema validation
    # =====================================

    for error in validator.iter_errors(data):

        add_issue(
            "Error",
            list(error.absolute_path),
            error.instance,
            error.message
        )

    # Avoid scientific checks on malformed structures
    if issues:
        return issues

    # =====================================
    # 2. Numeric validation
    # =====================================

    for row in flatten_json(data):

        path = row["path"]
        value = row["value"]

        if is_number(value):

            if not math.isfinite(value):

                add_issue(
                    "Error",
                    path,
                    value,
                    "NaN and Infinity are not allowed."
                )

            field = str(path[-1]) if path else ""

            if (
                field.endswith("_C")
                and "Temperature" in field
                and value < -273.15
            ):

                add_issue(
                    "Error",
                    path,
                    value,
                    "Temperature below absolute zero."
                )

            if (
                field.endswith(("_nm", "_um", "_mm"))
                or "Holding_Time" in field
            ) and value < 0:

                add_issue(
                    "Error",
                    path,
                    value,
                    "Negative dimension or duration."
                )

    # =====================================
    # 3. Material-level validation
    # =====================================

    for material_name, material in data.items():

        cp = material["composition_processing"]

        # Material name consistency
        if cp["Material"] != material_name:

            add_issue(
                "Warning",
                (
                    material_name,
                    "composition_processing",
                    "Material"
                ),
                cp["Material"],
                "Material name differs from the top-level key."
            )

        # ---------------------------------
        # Composition
        # ---------------------------------

        composition = cp["Composition_at%"]

        numeric_values = []
        has_text_values = False

        for element, value in composition.items():

            if element == "Others":
                value = value["Total"]

            if value in ("Not Reported", None):
                continue

            path = (
                material_name,
                "composition_processing",
                "Composition_at%",
                element
            )

            if is_number(value):

                if not 0 <= value <= 100:

                    add_issue(
                        "Error",
                        path,
                        value,
                        "Atomic percentage must be 0–100."
                    )

                else:

                    numeric_values.append(value)

            else:

                has_text_values = True

        if numeric_values and not has_text_values:

            total = sum(numeric_values)

            if abs(total - 100) > 1:

                add_issue(
                    "Warning",
                    (
                        material_name,
                        "Composition_at%"
                    ),
                    round(total, 4),
                    "Reported composition does not sum "
                    "to approximately 100 at.%."
                )

        # ---------------------------------
        # Processing step validation
        # ---------------------------------

        post_processing = cp[
            "Processing"
        ]["Post_Processing"]

        global_steps = []

        for category, steps in post_processing.items():

            if isinstance(steps, list):

                for index, step in enumerate(steps):

                    if step.get("Step") != index + 1:

                        add_issue(
                            "Error",
                            (
                                material_name,
                                "Post_Processing",
                                category,
                                index,
                                "Step"
                            ),
                            step.get("Step"),
                            "Step must follow category order."
                        )

                    global_step = step.get("Global_Step")

                    if type(global_step) is int:

                        global_steps.append(global_step)

            elif category == "HIP":

                if steps.get("HIP") == 1:

                    global_step = steps.get("Global_Step")

                    if type(global_step) is int:

                        global_steps.append(global_step)

        if len(global_steps) != len(set(global_steps)):

            add_issue(
                "Error",
                (
                    material_name,
                    "Post_Processing",
                    "Global_Step"
                ),
                global_steps,
                "Duplicate global processing steps."
            )

        # ---------------------------------
        # Matrix code consistency
        # ---------------------------------

        matrix = material["microstructure"]["Matrix"]

        for index in range(1, 4):

            name = matrix[f"Matrix_{index}_Name"]
            code = matrix[f"Matrix_{index}_Code"]

            if code == 0 and name != "None":

                add_issue(
                    "Warning",
                    (
                        material_name,
                        "Matrix",
                        f"Matrix_{index}_Code"
                    ),
                    code,
                    "Code 0 indicates an unused phase slot."
                )

        # ---------------------------------
        # Precipitate validation
        # ---------------------------------

        for category in [
            "First_Precipitate",
            "Second_Precipitate",
            "Third_Precipitate"
        ]:

            precipitate = material[
                "microstructure"
            ][category]

            name = precipitate["Precipitate_Name"]
            code = precipitate["Classification_Code"]

            if code == 0 and name != "None":

                add_issue(
                    "Warning",
                    (
                        material_name,
                        category,
                        "Classification_Code"
                    ),
                    code,
                    "Code 0 indicates an unused phase slot."
                )

            fraction = precipitate[
                "Precipitate_Volume_Percentage"
            ]

            if is_number(fraction):

                if not 0 <= fraction <= 100:

                    add_issue(
                        "Error",
                        (
                            material_name,
                            category,
                            "Precipitate_Volume_Percentage"
                        ),
                        fraction,
                        "Volume percentage must be 0–100."
                    )

        # ---------------------------------
        # Mechanism name/code consistency
        # ---------------------------------

        records = material["properties"]["Records"]

        for index, record in enumerate(records):

            mechanisms = record[
                "Plastic_Deformation_Mechanism"
            ]

            for rank in [
                "Primary",
                "Secondary",
                "Tertiary"
            ]:

                name = mechanisms[
                    f"{rank}_Mechanism_Name"
                ]

                code = mechanisms[
                    f"{rank}_Mechanism_Code"
                ]

                if name == "Not Reported" and code is not None:

                    add_issue(
                        "Error",
                        (
                            material_name,
                            "properties",
                            "Records",
                            index,
                            f"{rank}_Mechanism_Code"
                        ),
                        code,
                        "Unreported mechanism must have null code."
                    )

                if (
                    code is not None
                    and name in ("Not Reported", None, "")
                ):

                    add_issue(
                        "Error",
                        (
                            material_name,
                            "properties",
                            "Records",
                            index,
                            f"{rank}_Mechanism_Name"
                        ),
                        name,
                        "Reported mechanism code requires a name."
                    )

    return issues
