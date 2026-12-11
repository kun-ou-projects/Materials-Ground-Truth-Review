
import copy
import json
import re
from review_scope import scoped_rows, in_scope


def normalize_name(name):

    return re.sub(
        r"[\W_]+",
        "",
        str(name).casefold()
    )


def fingerprint(value):

    return json.dumps(
        value,
        sort_keys=True,
        ensure_ascii=False,
        allow_nan=False
    )


# =====================================
# 1. Material matching suggestions
# =====================================

def suggest_material(
    material_name,
    material,
    candidates
):

    exact = [
        name for name in candidates
        if normalize_name(name)
        == normalize_name(material_name)
    ]

    if len(exact) == 1:
        return exact[0]

    def scientific_composition_processing(item):
        data = item.get("composition_processing", {})
        return {
            row["path"]: row["value"]
            for row in scoped_rows(data, ("__material__", "composition_processing"))
        }

    signature = scientific_composition_processing(material)
    if not any(path[0] == "Composition_at%" for path in signature) or not any(path[0] == "Processing" for path in signature):
        return None
    matches = [name for name,candidate in candidates.items() if scientific_composition_processing(candidate) == signature]

    if len(matches) == 1:
        return matches[0]

    return None


# =====================================
# 2. Testing record matching
# =====================================

def record_signature(record):

    return fingerprint({
        json.dumps(row["path"], ensure_ascii=False): row["value"]
        for row in scoped_rows(record, ("__material__", "properties", "Records", 0))
        if row["path"] and row["path"][0] in {"Testing_Conditions", "Specimen_Geometry"}
    })



def suggest_record(record, candidates):

    conditions = record.get(
        "Testing_Conditions", {}
    )

    # Require basic identifying information
    for field in [
        "Testing_Temperature_C",
        "Loading_Mode"
    ]:

        if conditions.get(field) in (
            None, "", "Not Reported"
        ):

            return None

    signature = record_signature(record)

    matches = [
        key for key, candidate in candidates.items()
        if record_signature(candidate) == signature
    ]

    if len(matches) == 1:
        return matches[0]

    return None


def record_label(record):

    conditions = record.get(
        "Testing_Conditions", {}
    )

    geometry = record.get(
        "Specimen_Geometry", {}
    )

    mode = conditions.get(
        "Loading_Mode", "Not Reported"
    )

    temperature = conditions.get(
        "Testing_Temperature_C", "Not Reported"
    )

    strain_rate = conditions.get(
        "Strain_Rate_per_s", "Not Reported"
    )

    dimensions = [
        f"{key}: {value}"
        for key, value in geometry.items()
        if in_scope(("__material__", "properties", "Records", 0, "Specimen_Geometry", key)) and value not in (
            None, "", "Not Reported"
        )
    ]

    label = (
        f"{mode} | Temperature: {temperature}"
        f" | Strain rate: {strain_rate}"
    )

    if dimensions:

        label += " | " + ", ".join(dimensions)

    return label


# =====================================
# 3. Generate unique material names
# =====================================

def unique_name(name, existing):

    if name not in existing:
        return name

    index = 2

    while f"{name} ({index})" in existing:
        index += 1

    return f"{name} ({index})"


# =====================================
# 4. Convert aligned records back to JSON
# =====================================

def restore_paper(aligned_data):

    result = copy.deepcopy(aligned_data)

    for material in result.values():

        properties = material["properties"]

        records = properties["Records"]

        if not isinstance(records, dict):

            raise ValueError(
                "Aligned Records must be an object."
            )

        properties["Records"] = [
            records[key]
            for key in sorted(
                records,
                key=lambda key: int(key[1:])
            )
        ]

    return result
