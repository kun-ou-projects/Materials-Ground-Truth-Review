
import math
from collections import defaultdict
from review_scope import in_scope

from evaluation_config import (
    NOT_REPORTED,
    DEFAULT_RELATIVE_TOLERANCE,
    DEFAULT_ABSOLUTE_TOLERANCE
)


MISSING = object()


def is_number(value):

    return (
        type(value) in (int, float)
        and math.isfinite(value)
    )


def is_excluded(path):
    return len(path) >= 2 and path[1] not in {"composition_processing", "microstructure", "properties"}


def get_category(path):

    if len(path) < 2:
        return "Other"

    section = path[1]

    if section == "composition_processing":

        if "Composition_at%" in path:
            return "Composition"

        if "Synthesis" in path:
            return "Synthesis"

        if "Post_Processing" in path:
            return "Post-Processing"

    if section == "microstructure":

        if "Matrix" in path:
            return "Matrix"

        if any(
            name in path
            for name in [
                "First_Precipitate",
                "Second_Precipitate",
                "Third_Precipitate"
            ]
        ):
            return "Precipitates"

        if "Microstructural_Features" in path:
            return "Microstructural Features"

    if section == "properties":

        if "Testing_Conditions" in path:
            return "Testing Conditions"

        if "Specimen_Geometry" in path:
            return "Specimen Geometry"

        if "Plastic_Deformation_Mechanism" in path:
            return "Plastic Deformation Mechanism"

        for category in [
            "Strength",
            "Ductility",
            "Elasticity",
            "Fracture",
            "Fatigue",
            "Creep"
        ]:

            if category in path:
                return category

    return "Other"


def flatten_for_evaluation(data, path=()):

    result = {}

    if is_excluded(path):
        return result

    if isinstance(data, dict):

        for key, value in data.items():

            result.update(
                flatten_for_evaluation(
                    value,
                    path + (key,)
                )
            )

    elif isinstance(data, list):

        for index, value in enumerate(data):

            result.update(
                flatten_for_evaluation(
                    value,
                    path + (index,)
                )
            )

    else:

        if in_scope(path):
            result[path] = data

    return result


def is_mechanism_code(path):

    return (
        bool(path)
        and str(path[-1]).endswith(
            "_Mechanism_Code"
        )
    )


def is_absent(value):

    return (
        value is MISSING
        or value is None
        or value == NOT_REPORTED
    )


def is_unknown_ground_truth(path, value):

    return (
        value is None
        and not is_mechanism_code(path)
    )


def display_value(value):

    if value is MISSING:
        return "[Missing Field]"

    if value is None:
        return "null"

    return str(value)


def is_exact_field(path):

    field = str(path[-1]) if path else ""

    return (
        field.endswith("_Code")
        or field in {
            "Temperature_Category",
            "Additive_Manufacturing",
            "HIP",
            "In_Situ_Characterization"
        }
    )


def values_match(
    predicted,
    truth,
    path=(),
    relative_tolerance=0.0,
    absolute_tolerance=0.0
):

    # Binary and categorical codes must match exactly
    if is_exact_field(path):

        return (
            type(predicted) is int
            and type(truth) is int
            and predicted == truth
        )

    # Numeric values
    if is_number(predicted) and is_number(truth):

        difference = abs(predicted - truth)

        allowed_error = max(
            absolute_tolerance,
            relative_tolerance * abs(truth)
        )

        return difference <= allowed_error

    # String values
    if (
        isinstance(predicted, str)
        and isinstance(truth, str)
    ):

        normalized_prediction = " ".join(
            predicted.split()
        )

        normalized_truth = " ".join(
            truth.split()
        )

        return (
            normalized_prediction
            == normalized_truth
        )

    return (
        type(predicted) is type(truth)
        and predicted == truth
    )



def evaluate_field(
    path,
    predicted,
    truth,
    relative_tolerance=0.0,
    absolute_tolerance=0.0
):

    result = {
        "Field": " / ".join(map(str, path)),
        "Category": get_category(path),
        "LLM": display_value(predicted),
        "Ground Truth": display_value(truth),
        "Result": "",
        "TP": 0,
        "FP": 0,
        "FN": 0,
        "TN": 0,
        "Absolute Error": None,
        "Squared Error": None
    }

    if is_unknown_ground_truth(path, truth):

        result["Result"] = "Excluded: Unknown GT"

        return result

    pred_absent = is_absent(predicted)
    truth_absent = is_absent(truth)

    # Both sides contain no reported fact
    if pred_absent and truth_absent:

        result["Result"] = "TN"
        result["TN"] = 1

    # LLM extracted a value not present in GT
    elif not pred_absent and truth_absent:

        result["Result"] = "FP"
        result["FP"] = 1

    # LLM failed to extract a reported value
    elif pred_absent and not truth_absent:

        result["Result"] = "FN"
        result["FN"] = 1

    # Both sides contain reported values
    else:

        matched = values_match(
            predicted,
            truth,
            path=path,
            relative_tolerance=relative_tolerance,
            absolute_tolerance=absolute_tolerance
        )

        if matched:

            result["Result"] = "TP"
            result["TP"] = 1

        else:

            result["Result"] = "Wrong Value"
            result["FP"] = 1
            result["FN"] = 1

        # Numeric error for comparable numeric values
        if (
            is_number(predicted)
            and is_number(truth)
            and not is_exact_field(path)
        ):

            difference = predicted - truth

            result["Absolute Error"] = abs(
                difference
            )

            result["Squared Error"] = (
                difference ** 2
            )

    return result


def evaluate_paper(
    predicted_data,
    ground_truth,
    relative_tolerance=DEFAULT_RELATIVE_TOLERANCE,
    absolute_tolerance=DEFAULT_ABSOLUTE_TOLERANCE
):

    if (
        relative_tolerance < 0
        or absolute_tolerance < 0
    ):

        raise ValueError(
            "Tolerances must be nonnegative."
        )

    pred_map = flatten_for_evaluation(
        predicted_data
    )

    truth_map = flatten_for_evaluation(
        ground_truth
    )

    all_paths = sorted(
        set(pred_map) | set(truth_map),
        key=lambda path: tuple(map(str, path))
    )

    rows = []

    for path in all_paths:

        predicted = pred_map.get(
            path,
            MISSING
        )

        truth = truth_map.get(
            path,
            MISSING
        )

        # Do not create artificial TNs from an absent
        # field on one side and an empty value on the other
        if (
            (predicted is MISSING or truth is MISSING)
            and is_absent(predicted)
            and is_absent(truth)
        ):
            continue

        result = evaluate_field(
            path,
            predicted,
            truth,
            relative_tolerance,
            absolute_tolerance
        )

        rows.append(result)

    return rows


def safe_divide(numerator, denominator):

    if denominator == 0:
        return None

    return numerator / denominator


def calculate_metrics(rows):

    evaluated = [
        row for row in rows

        if not row["Result"].startswith(
            "Excluded"
        )
    ]

    tp = sum(row["TP"] for row in evaluated)
    fp = sum(row["FP"] for row in evaluated)
    fn = sum(row["FN"] for row in evaluated)
    tn = sum(row["TN"] for row in evaluated)

    precision = safe_divide(
        tp,
        tp + fp
    )

    recall = safe_divide(
        tp,
        tp + fn
    )

    f1 = safe_divide(
        2 * tp,
        2 * tp + fp + fn
    )

    accuracy = safe_divide(
        tp + tn,
        len(evaluated)
    )

    # Exclude jointly absent fields
    active_fields = len(evaluated) - tn

    active_accuracy = safe_divide(
        tp,
        active_fields
    )

    wrong_values = sum(
        row["Result"] == "Wrong Value"
        for row in evaluated
    )

    extra_values = sum(
        row["Result"] == "FP"
        for row in evaluated
    )

    missing_values = sum(
        row["Result"] == "FN"
        for row in evaluated
    )

    absolute_errors = [
        row["Absolute Error"]
        for row in evaluated
        if row["Absolute Error"] is not None
    ]

    squared_errors = [
        row["Squared Error"]
        for row in evaluated
        if row["Squared Error"] is not None
    ]

    mae = safe_divide(
        sum(absolute_errors),
        len(absolute_errors)
    )

    mse = safe_divide(
        sum(squared_errors),
        len(squared_errors)
    )

    rmse = (
        math.sqrt(mse)
        if mse is not None
        else None
    )

    return {
        "Evaluated Fields": len(evaluated),

        "Excluded Fields": (
            len(rows) - len(evaluated)
        ),

        "TP": tp,
        "FP": fp,
        "FN": fn,
        "TN": tn,

        "Wrong Values": wrong_values,
        "Extra Values": extra_values,
        "Missing Values": missing_values,

        "Precision": precision,
        "Recall": recall,
        "F1": f1,
        "Accuracy": accuracy,

        "Accuracy Excluding TN": active_accuracy,

        "Numeric Pairs": len(absolute_errors),

        "MAE": mae,
        "RMSE": rmse
    }


def calculate_category_metrics(rows):

    groups = defaultdict(list)

    for row in rows:

        groups[
            row["Category"]
        ].append(row)

    results = []

    for category, group in groups.items():

        metrics = calculate_metrics(group)

        # Do not pool errors measured in different units
        metrics.pop("MAE", None)
        metrics.pop("RMSE", None)

        results.append({
            "Category": category,
            **metrics
        })

    return results


def calculate_numeric_field_metrics(rows):

    groups = defaultdict(list)

    for row in rows:

        if row["Absolute Error"] is not None:

            field = row["Field"].split(
                " / "
            )[-1]

            groups[field].append(row)

    results = []

    for field, group in groups.items():

        metrics = calculate_metrics(group)

        results.append({
            "Field": field,
            "Numeric Pairs": metrics["Numeric Pairs"],
            "MAE": metrics["MAE"],
            "RMSE": metrics["RMSE"]
        })

    return results


