"""Portable first-pass review snapshots."""
import copy
import hashlib
import io
import json
import zipfile
from second_pass_workflow import field_id, set_nested_value
from review_scope import scoped_rows

TARGET = {"Uncertain", "Corrected"}
RESOLVED = {"Verified", "Corrected"}
FIRST = TARGET | {"Verified"}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False).encode("utf-8")


def status_counts(data, statuses):
    counts = dict.fromkeys(["Pending", "Verified", "Corrected", "Uncertain"], 0)
    for row in scoped_rows(data):
        status = statuses.get(field_id(row["path"]), "Pending")
        counts[status if status in counts else "Pending"] += 1
    return counts


def target_rows(manifest):
    result = []
    for row in scoped_rows(manifest["reviewed_data"]):
        key = field_id(row["path"])
        status = manifest["field_statuses"][key]
        if status in TARGET:
            result.append({**row, "key": key, "first_status": status})
    return sorted(result, key=lambda row: row["first_status"] != "Uncertain")


def build_handoff(paper_id, reviewer_id, reviewer, revision, original, reviewed, statuses, pdf):
    # Keep only paths present in the saved snapshot.
    clean = {field_id(row["path"]): statuses.get(field_id(row["path"]), "Pending") for row in scoped_rows(reviewed)}
    if not clean or any(status not in FIRST for status in clean.values()):
        raise ValueError("First-pass review contains Pending fields.")
    if not pdf or len(pdf) > 100 * 1024 * 1024:
        raise ValueError("PDF missing or larger than 100 MiB.")
    manifest = dict(version=2, type="first_pass_handoff", paper_id=paper_id,
                    reviewer_id=reviewer_id, reviewer=reviewer, revision=revision,
                    original_data=original, reviewed_data=reviewed, field_statuses=clean,
                    pdf_sha256=digest(pdf))
    raw = encode(manifest)
    if len(raw) > 30 * 1024 * 1024:
        raise ValueError("Review manifest exceeds 30 MiB.")
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("handoff.json", raw)
        z.writestr("paper.pdf", pdf)
    return buffer.getvalue()


def read_handoff(raw):
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        if sorted(z.namelist()) != ["handoff.json", "paper.pdf"]:
            raise ValueError("Invalid first-pass package contents.")
        if z.getinfo("handoff.json").file_size > 30 * 1024 * 1024 or z.getinfo("paper.pdf").file_size > 100 * 1024 * 1024:
            raise ValueError("Handoff package exceeds size limits.")
        manifest = json.loads(z.read("handoff.json"))
        pdf = z.read("paper.pdf")
    if manifest.get("type") != "first_pass_handoff" or manifest.get("version") not in (1, 2):
        raise ValueError("Unsupported first-pass package.")
    if digest(pdf) != manifest["pdf_sha256"] or not pdf.startswith(b"%PDF-"):
        raise ValueError("Invalid or mismatched PDF.")
    if not isinstance(manifest["paper_id"], str) or not isinstance(manifest["reviewer_id"], str) or not isinstance(manifest["reviewer"], str) or type(manifest["revision"]) is not int:
        raise ValueError("Invalid handoff identity.")
    data, statuses = manifest["reviewed_data"], manifest["field_statuses"]
    if not isinstance(data, dict) or not data or not isinstance(statuses, dict):
        raise ValueError("Invalid review data.")
    keys = {field_id(row["path"]) for row in scoped_rows(data)}
    if not keys.issubset(statuses) or any(statuses[k] not in FIRST for k in keys):
        raise ValueError("First-pass status map incomplete or invalid.")
    manifest["field_statuses"] = {k: statuses[k] for k in keys}
    return manifest, pdf, digest(encode(manifest))


def candidate_data(manifest, decisions):
    data = copy.deepcopy(manifest["reviewed_data"])
    targets = {row["key"]: row for row in target_rows(manifest)}
    if set(decisions) - set(targets):
        raise ValueError("Decision outside assigned review scope.")
    for key, decision in decisions.items():
        row = targets[key]
        status = decision["status"]
        if status not in FIRST:
            raise ValueError("Invalid second-pass decision.")
        value = decision["value"]
        if (isinstance(value, (dict, list)) and value) or ((isinstance(value, (dict, list)) or isinstance(row["value"], (dict, list))) and type(value) is not type(row["value"])):
            raise ValueError("Structural changes require administrator review.")
        changed = encode(value) != encode(row["value"])
        if status == "Verified" and changed:
            raise ValueError("Use Corrected when changing a value.")
        if status == "Corrected" and not changed:
            raise ValueError("Use Verified when keeping the first-pass value.")
        data = set_nested_value(data, row["path"], value)
    return data


def unresolved_keys(manifest, decisions):
    return [row["key"] for row in target_rows(manifest) if decisions.get(row["key"], {}).get("status") not in RESOLVED]
