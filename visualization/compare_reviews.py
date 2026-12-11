
from editor import (
    flatten_json,
    field_id,
    display_value
)


def flatten_to_map(data):

    result = {}

    for row in flatten_json(data):

        key = field_id(row["path"])

        result[key] = {
            "field": row["field"],
            "value": row["value"]
        }

    return result


def compare_reviews(data_a, data_b):

    map_a = flatten_to_map(data_a)
    map_b = flatten_to_map(data_b)

    keys = sorted(
        set(map_a) | set(map_b)
    )

    rows = []

    for key in keys:

        a = map_a.get(key)
        b = map_b.get(key)

        if a is None:

            status = "Only in Expert B"

        elif b is None:

            status = "Only in Expert A"

        elif (
            a["value"] == b["value"]
            and type(a["value"]) is type(b["value"])
        ):

            status = "Agreed"

        else:

            status = "Different"

        rows.append({
            "Field": (
                a["field"] if a is not None
                else b["field"]
            ),

            "Expert A": (
                display_value(a["value"])
                if a is not None
                else "[Missing Field]"
            ),

            "Expert B": (
                display_value(b["value"])
                if b is not None
                else "[Missing Field]"
            ),

            "Agreement": status
        })

    return rows


def agreement_summary(rows):

    total = len(rows)

    agreed = sum(
        row["Agreement"] == "Agreed"
        for row in rows
    )

    return {
        "total": total,
        "agreed": agreed,
        "disagreed": total - agreed,
        "agreement_rate": (
            agreed / total
            if total else 0
        )
    }
