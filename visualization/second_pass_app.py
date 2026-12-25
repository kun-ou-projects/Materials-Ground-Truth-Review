"""Expert B confirms A's targets, edits material/record structure and finalizes directly."""
import hashlib
import json
from datetime import datetime, timezone
import pandas as pd
import streamlit as st
from auth import require_role
from database import db, final_ground_truth, collection as papers
from editor import display_value, parse_value, show_status_highlight
from smart_widgets import render_field_widget
from review_validation import validate_paper
from templates import new_material, new_testing_record
from second_pass_core import read_handoff, encode
from second_pass_workflow import initialize, review_rows, pending_rows, transform, apply_decision, migrate_draft, review_progress, TARGET, RESOLVED, REVIEW_POLICY

user = require_role("admin", "expert")
reviewer_id = user.get("reviewer_id") or user.get("account_id") or user["email"]
st.title("Second-pass Review")
st.caption("Review A's Corrected and Uncertain fields. A's Verified fields are accepted by default and remain editable. B's additions are accepted directly under New.")
uploaded = st.file_uploader("Upload First-pass Handoff", type=["zip"])
if uploaded is None:
    st.stop()
try:
    manifest, pdf, source_id = read_handoff(uploaded.getvalue())
except Exception as exc:
    st.error(f"Unable to open handoff: {exc}")
    st.stop()
if manifest["reviewer_id"] == reviewer_id or manifest["reviewer"] == user["email"]:
    st.error("A different reviewer must perform the second pass.")
    st.stop()
paper_id = manifest["paper_id"]
original = papers.find_one({"paper_id": paper_id})
if original is not None and encode(original["original_data"]) != encode(manifest["original_data"]):
    st.error("Original paper data conflicts with the local database.")
    st.stop()
st.write(f"Paper: {paper_id} | First reviewer: {manifest['reviewer_id']} | Second reviewer: {reviewer_id}")
st.caption("Only use packages from your project coordinator. Package hashes are integrity checks, not digital signatures.")

# No overwrite, and no editing after finalization.
existing = final_ground_truth.find_one({"paper_id": paper_id})
if existing is not None:
    if existing.get("source_id") != source_id or existing.get("second_reviewer_id") != reviewer_id or existing.get("second_reviewer") != user["email"]:
        st.warning("This paper already has a final Ground Truth. It cannot be overwritten here.")
        st.stop()
    st.success("Final Ground Truth saved. No administrator adjudication is required.")
    st.download_button("Download Final Ground Truth JSON", encode(existing["ground_truth"]), file_name="ground_truth.json")
    from final_exchange import make_final_package
    st.download_button("Download Final Ground Truth Package", make_final_package(existing), file_name="final_ground_truth_package.json")
    if st.button("Go to Paper Evaluation"):
        st.session_state["evaluation_target_paper"] = paper_id
        st.switch_page("evaluation_app.py")
    st.stop()

store = db["second_pass_drafts_v2"]
key = hashlib.sha256(encode([source_id, reviewer_id])).hexdigest()
# Store serialized draft to avoid MongoDB dotted-field keys in arbitrary scientific JSON paths.
store.update_one({"_id": key}, {"$setOnInsert": {"draft_json": encode(initialize(manifest)).decode(), "revision": 0, "reviewer": user["email"]}}, upsert=True)
record = store.find_one({"_id": key})
if record["reviewer"] != user["email"]:
    st.error("This draft belongs to a different account.")
    st.stop()
draft = migrate_draft(json.loads(record["draft_json"]))
revision = record["revision"]


def save_draft(proposed, action):
    if final_ground_truth.find_one({"paper_id": paper_id}, {"_id":1}):
        raise ValueError("Paper already finalized.")
    proposed["history"].append({"action": action, "reviewer": user["email"], "timestamp": datetime.now(timezone.utc).isoformat()})
    result = store.update_one({"_id":key,"revision":revision}, {"$set":{"draft_json":encode(proposed).decode()},"$inc":{"revision":1}})
    if result.matched_count != 1:
        raise ValueError("Draft changed in another session. Reload before saving.")
    st.rerun()

with st.sidebar.expander("Manage Materials / Testing Records"):
    st.caption("Save field edits before structural changes. Added and duplicated fields are accepted directly; use the New filter to enter or edit their values.")
    action = st.selectbox("Action", ["Add Material Sample", "Duplicate Material", "Rename Material", "Delete Material", "Add Testing Record", "Delete Testing Record"])
    material = st.selectbox("Material", list(draft["data"]), key=f"manage_{key}_{revision}")
    name = st.text_input("New material name").strip() if action in {"Add Material Sample", "Duplicate Material", "Rename Material"} else None
    records = draft["data"][material]["properties"]["Records"]
    index = st.selectbox("Record", list(range(len(records))), format_func=lambda i:f"Record {i+1}") if action == "Delete Testing Record" and records else None
    reason = st.text_area("Reason for structural change")
    confirmed = st.checkbox("Confirm structural change", key=f"structure_confirm_{key}_{revision}_{action}_{material}_{index}")
    if st.button("Apply Structural Change", disabled=not confirmed or not reason.strip()):
        try:
            template = new_material(name) if action == "Add Material Sample" else new_testing_record() if action == "Add Testing Record" else None
            proposed = transform(draft, action, material, name, index, template)
            save_draft(proposed, {"operation":action,"material":material,"name":name,"record_index":index,"reason":reason})
        except (ValueError, KeyError, TypeError) as exc:
            st.error(str(exc))

rows = review_rows(draft)
remaining = pending_rows(draft)
progress = review_progress(draft)
total = progress["required_total"]
resolved = progress["required_resolved"]
st.progress(resolved / total if total else 1.0)
st.caption(f"Mandatory second-pass review: {resolved}/{total} completed | Remaining: {total-resolved}")
st.caption(f"A-Verified fields accepted by default: {progress['default_accepted']} (editable under Verified or All Fields)")
if progress["optional_unresolved"]:
    st.warning(f"{progress['optional_unresolved']} optional Verified fields were reopened and must be resolved before submission.")
st.caption(f"B-added fields accepted directly: {progress['new_accepted']}")
if remaining:
    with st.expander("Fields still requiring confirmation"):
        st.dataframe(pd.DataFrame([{"Field":r["field"],"First-pass status":r["first_status"],"Second-pass status":r["status"]} for r in remaining]), hide_index=True)
left, right = st.columns([1,1])
with left:
    st.subheader("Original PDF")
    st.pdf(pdf,height=900)
with right:
    st.subheader("Fields to recheck")
    scope = st.radio("First-pass status",["Requires Review","All Fields","Corrected","Uncertain","Verified","New"],horizontal=True,key=f"scope_v3_{key}")
    only_remaining = st.checkbox("Only unresolved fields",value=False,key=f"remaining_v3_{key}")
    visible = [r for r in rows if (
        scope == "All Fields" or (scope == "Requires Review" and r["status"] not in RESOLVED)
        or r["first_status"] == scope
    ) and (not only_remaining or r["status"] not in RESOLVED)]
    groups = {}
    for row in visible:
        groups.setdefault(" / ".join(map(str,row["path"][:-1])),[]).append(row)
    if groups:
        group = st.selectbox("Data Category",list(groups),key=f"group_{key}_{scope}_{only_remaining}_{revision}")
        token = hashlib.sha256(encode([key,revision,scope,only_remaining,group])).hexdigest()[:24]
        st.caption("Save before changing filters/categories. Changed values are automatically marked Corrected; corrections still require an evidence note. For unchanged required fields, select Verified.")
        with st.form(f"second_form_{token}"):
            inputs=[]
            for i,row in enumerate(groups[group]):
                show_status_highlight(row["path"][-1],row["first_status"])
                policy_label = ("Required review" if row["first_status"] in TARGET
                                else "Optional review" if row["first_status"] == "Verified"
                                else "Added by Expert B")
                st.caption(f"Expert A: {row['first_status']} | Second pass: {row['status']} | {policy_label}")
                st.text(display_value(row["value"]))
                raw = render_field_widget(row["path"],row["value"],f"value_{token}_{i}")
                options=["Pending","Verified","Corrected","Uncertain"]
                if row["first_status"] == "Verified" and row["status"] == "Accepted":
                    options.insert(0,"Accepted")
                if row["first_status"] == "New":
                    st.caption("Accepted directly by Expert B — no review status required.")
                    status = "Corrected"
                else:
                    status=st.selectbox("Second-pass decision",options,index=options.index(row["status"]),key=f"status_{token}_{i}")
                note=st.text_input("Evidence / notes",value=draft["decisions"].get(row["key"],{}).get("note",""),key=f"note_{token}_{i}")
                inputs.append((row,raw,status,note))
                st.divider()
            save=st.form_submit_button("Save Second-pass Category",type="primary")
        if save:
            try:
                proposed=draft
                for row,raw,status,note in inputs:
                    proposed=apply_decision(proposed,row["key"],parse_value(raw,row["value"]),status,note)
                save_draft(proposed,{"operation":"save_category","category":group})
            except (ValueError,TypeError,KeyError) as exc:
                st.error(str(exc))
    else:
        st.info("No fields match this filter.")

st.divider()
st.subheader("Finalize Ground Truth")
try:
    issues=validate_paper(draft["data"])
except (ValueError,TypeError,KeyError) as exc:
    st.error(f"Invalid data structure: {exc}")
    st.stop()
if issues:
    st.dataframe(pd.DataFrame(issues),hide_index=True)
errors=[x for x in issues if x["Level"]=="Error"]
if remaining:
    st.warning("Resolve every mandatory field and any reopened optional field before finalizing. Pending and Uncertain are unresolved in the second pass.")
confirmed=st.checkbox("I confirm the saved second-pass review, structural changes and validation warnings. A's Verified fields are accepted by default; Corrected and Uncertain require review.",key=f"confirm_{key}_{revision}_{REVIEW_POLICY}")
if st.button("Submit Final Ground Truth",type="primary",disabled=bool(remaining or errors) or not confirmed):
    current=store.find_one({"_id":key,"revision":revision})
    if current is None:
        st.error("Draft changed. Reload before finalizing.")
        st.stop()
    document={"paper_id":paper_id,"ground_truth":draft["data"],"original_data":manifest["original_data"],"source_id":source_id,"review_mode":"sequential_two_pass","review_policy":REVIEW_POLICY,"first_pass":manifest,"second_reviewer_id":reviewer_id,"second_reviewer":user["email"],"second_pass_revision":revision,"second_pass_decisions":draft["decisions"],"first_status_after_structure":draft["first"],"structure_history":draft["history"],"completed_at":datetime.now(timezone.utc).isoformat(),"reviewed_at":datetime.now(timezone.utc)}
    result=final_ground_truth.update_one({"paper_id":paper_id},{"$setOnInsert":document},upsert=True)
    if result.upserted_id is not None:
        st.session_state["evaluation_target_paper"] = paper_id
        st.switch_page("evaluation_app.py")
    else:
        st.error("Ground Truth already exists. No data overwritten.")
