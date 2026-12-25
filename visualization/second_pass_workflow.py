"""Pure helpers for editable second-pass snapshots and structural operations."""
import copy
import json
from review_scope import scoped_rows

RESOLVED = {"Verified", "Corrected", "Accepted"}
TARGET = {"Corrected", "Uncertain"}
REVIEW_POLICY = "verified_default_v1"


def effective_status(first, decision=None):
    if first == "New":
        return "Accepted"
    status = (decision or {}).get("status")
    if status == "Accepted" and first != "Verified":
        return "Pending"
    if status is None:
        return "Accepted" if first == "Verified" else "Pending"
    return status if status in {"Pending", "Verified", "Corrected", "Uncertain", "Accepted"} else "Pending"


def migrate_draft(draft):
    """Preserve saved decisions; old forms wrote Pending for untouched Verified fields."""
    if draft.get("review_policy") == REVIEW_POLICY:
        return draft
    new = copy.deepcopy(draft)
    for key, decision in list(new["decisions"].items()):
        if (new["first"].get(key) == "Verified" and decision.get("status") == "Pending"
                and not decision.get("note", "").strip()):
            del new["decisions"][key]
    new["review_policy"] = REVIEW_POLICY
    return new


def field_id(path):
    return json.dumps(list(path), ensure_ascii=False, separators=(",", ":"))


def set_nested_value(data, path, value):
    if not path:
        return value
    current = data
    for part in path[:-1]:
        current = current[part]
    current[path[-1]] = value
    return data


def initialize(manifest):
    data = copy.deepcopy(manifest["reviewed_data"])
    first = dict(manifest["field_statuses"])
    return {"data": data, "first": first, "decisions": {}, "history": [], "review_policy": REVIEW_POLICY}


def review_rows(draft):
    result = []
    for row in scoped_rows(draft["data"]):
        key = field_id(row["path"])
        first = draft["first"].get(key, "New")
        result.append({**row, "key": key, "first_status": first,
                       "status": effective_status(first, draft["decisions"].get(key))})
    return sorted(result, key=lambda r: {"Uncertain": 0, "Corrected": 1, "Verified": 2, "New": 3}.get(r["first_status"], 4))


def review_progress(draft):
    """Count mandatory fields separately from optional A-Verified fields."""
    rows = review_rows(draft)
    required = [r for r in rows if r["first_status"] in TARGET]
    optional = [r for r in rows if r["first_status"] == "Verified"]
    return {
        "required_total": len(required),
        "required_resolved": sum(r["status"] in RESOLVED for r in required),
        "default_accepted": sum(r["status"] == "Accepted" for r in optional),
        "optional_unresolved": sum(r["status"] not in RESOLVED for r in optional),
        "new_accepted": sum(r["first_status"] == "New" for r in rows),
    }


def pending_rows(draft):
    return [r for r in review_rows(draft) if r["first_status"] != "New" and r["status"] not in RESOLVED]


def transform(draft, action, material, name=None, index=None, template=None):
    """Return a copy. Shift record-index maps together; additions are accepted by B without inherited A approvals."""
    new = copy.deepcopy(draft)
    data = new["data"]
    if material not in data:
        raise ValueError("Material not found.")
    if action in {"Add Material Sample", "Duplicate Material", "Rename Material"}:
        if not isinstance(name, str) or not name.strip() or name in data or "\x00" in name:
            raise ValueError("Enter a new, unique material name.")
    if action == "Add Material Sample":
        data[name] = copy.deepcopy(template)
    elif action == "Duplicate Material":
        data[name] = copy.deepcopy(data[material])
        data[name]["composition_processing"]["Material"] = name
        data[name]["figure_check"] = []
    elif action == "Rename Material":
        data[name] = data.pop(material)
        data[name]["composition_processing"]["Material"] = name
    elif action == "Delete Material":
        if len(data) <= 1:
            raise ValueError("Cannot delete the last material.")
        del data[material]
    elif action == "Add Testing Record":
        data[material]["properties"]["Records"].append(copy.deepcopy(template))
    elif action == "Delete Testing Record":
        records = data[material]["properties"]["Records"]
        if type(index) is not int or not 0 <= index < len(records):
            raise ValueError("Select an existing testing record.")
        del records[index]
    else:
        raise ValueError("Unknown operation.")
    for field in ("first", "decisions"):
        remapped = {}
        for key, value in new[field].items():
            path = json.loads(key)
            if path and path[0] == material:
                if action == "Delete Material":
                    continue
                if action == "Rename Material":
                    path[0] = name
                if action in {"Add Testing Record", "Delete Testing Record"} and path[1:3] == ["properties", "Records"]:
                    if len(path) == 3:
                        continue
                    if action == "Delete Testing Record" and isinstance(path[3], int):
                        if path[3] == index:
                            continue
                        if path[3] > index:
                            path[3] -= 1
            remapped[field_id(path)] = value
        current = {field_id(r["path"]) for r in scoped_rows(data)}
        new[field] = {k:v for k,v in remapped.items() if k in current}
    return new


def apply_decision(draft, key, value, status, note):
    rows = {r["key"]: r for r in review_rows(draft)}
    if key not in rows:
        raise ValueError("Field outside second-pass scope.")
    row = rows[key]
    changed = json.dumps(value, sort_keys=True, allow_nan=False) != json.dumps(row["value"], sort_keys=True, allow_nan=False)
    if row["first_status"] == "New":
        status = "Corrected"
    elif status == "Accepted":
        if row["first_status"] != "Verified":
            raise ValueError("Only first-pass Verified fields may be accepted by default.")
        if changed:
            status = "Corrected"
        elif (draft["decisions"].get(key, {}).get("status") not in (None, "Accepted")):
            raise ValueError("This field has been reviewed by B. Select Verified to confirm the saved value.")
        elif key not in draft["decisions"] and not note.strip():
            return copy.deepcopy(draft)
    if status not in {"Pending", "Verified", "Corrected", "Uncertain", "Accepted"}:
        raise ValueError("Invalid status.")
    if changed and status in {"Pending", "Verified", "Accepted"}:
        status = "Corrected"
    if row["first_status"] != "New" and status in {"Corrected", "Uncertain"} and not note.strip():
        raise ValueError("A note is required for corrected or uncertain fields.")
    if changed and status != "Corrected":
        raise ValueError("Select Corrected when modifying the saved value.")
    new = copy.deepcopy(draft)
    new["data"] = set_nested_value(new["data"], row["path"], value)
    new["decisions"][key] = {"status": status, "note": note.strip()}
    current = {field_id(r["path"]) for r in scoped_rows(new["data"])}
    # Newly created leaves are accepted by B; remove obsolete parent keys and approvals.
    for name in ("first", "decisions"):
        new[name] = {k:v for k,v in new[name].items() if k in current}
    return new
