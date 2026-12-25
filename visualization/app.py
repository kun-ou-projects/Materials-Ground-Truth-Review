
import json
import copy
import hashlib
import streamlit as st

import pandas as pd

from review_validation import validate_paper

from reviewer_config import REVIEWERS

from field_options import (
    STRUCTURE_CODES,
    MECHANISM_CODES,
    TEMPERATURE_CODES
)
from auth import require_role

from pathlib import Path
from datetime import datetime, timezone

from pdf_viewer import (
    collect_evidence,
    show_pdf_viewer
)

from review_manager import (
    initialize_reviews,
    ReviewerCollection
)

from database import final_ground_truth
from second_pass_core import build_handoff, status_counts
from auth import require_role
from data_manager import manage_data
from editor import (
    edit_section,
    get_groups,
    review_progress,
    bulk_review_category,
    incomplete_fields,
    category_progress,
    RESOLVED_STATUSES
)

current_user = require_role(
    "admin",
    "expert"
)



st.title("Materials Ground Truth Review")


# =====================================
# Reviewer identity
# =====================================


st.sidebar.header("Reviewer Identity")


if current_user["role"] == "admin":

    reviewer_options = list(REVIEWERS.keys())

    default_id = current_user.get(
        "reviewer_id",
        ""
    )

    default_index = (
        reviewer_options.index(default_id)
        if default_id in reviewer_options
        else 0
    )

    reviewer_id = st.sidebar.selectbox(
        "Select Reviewer",
        options=reviewer_options,
        index=default_index,
        format_func=lambda x: REVIEWERS[x]
    )

else:

    reviewer_id = current_user["reviewer_id"]

    st.sidebar.write(
        REVIEWERS[reviewer_id]
    )

reviewer = current_user["email"]

# Initialize independent review documents
initialize_reviews(reviewer_id)


# All subsequent operations are reviewer-specific
collection = ReviewerCollection(
    reviewer_id
)


if collection.count_documents({}) == 0:

    st.info(
        "No papers have been assigned "
        "to this reviewer."
    )

    st.stop()

st.sidebar.success(
    f"Current reviewer: {REVIEWERS[reviewer_id]}"
)



# =====================================
# 1. Overall statistics
# =====================================

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Total Papers",
    collection.count_documents({})
)

c2.metric(
    "Pending",
    collection.count_documents({"status": "pending"})
)

c3.metric(
    "In Progress",
    collection.count_documents({"status": "in_progress"})
)

c4.metric(
    "Reviewed (legacy)",
    collection.count_documents({"status": "reviewed"})
)


# =====================================
# 2. Paper selection
# =====================================

papers = list(
    collection.find(
        {},
        {"paper_id": 1, "status": 1}
    ).sort("paper_id", 1)
)

if not papers:
    st.warning("No papers found.")
    st.stop()

paper_map = {
    p["paper_id"]: p["status"]
    for p in papers
}

st.sidebar.header("Paper Selection")

paper_id = st.sidebar.selectbox(
    "Select Paper",
    list(paper_map),
    format_func=lambda x: f"{x} [{paper_map[x]}]"
)

paper = collection.find_one(
    {"paper_id": paper_id}
)

if paper is None:

    st.warning(
        "This paper is no longer assigned "
        "to the current reviewer."
    )

    st.stop()


final_document = final_ground_truth.find_one({
    "paper_id": paper_id
})

if final_document is not None:

    st.success(
        "The final Ground Truth for this paper "
        "has already been confirmed."
    )

    st.json(
        final_document["ground_truth"],
        expanded=False
    )

    st.stop()
    
original_data = paper["original_data"]


# =====================================
# 3. Load review data and revision
# =====================================

paper_key = hashlib.sha256(
    json.dumps(
        [reviewer_id, paper_id],
        ensure_ascii=False
    ).encode()
).hexdigest()[:16]

review_key = f"review_{paper_key}"

if review_key not in st.session_state:

    current_data = paper.get("draft_data")

    if current_data is None:
        current_data = paper.get("ground_truth")

    if current_data is None:
        current_data = original_data

    st.session_state[review_key] = {
        "data": copy.deepcopy(current_data),
        "revision": paper.get("revision", 0),
        "field_statuses": copy.deepcopy(
            paper.get("field_statuses", {})
        )
    }

review = st.session_state[review_key]
working_data = review["data"]
field_statuses = review["field_statuses"]

if st.sidebar.button("Reload Saved Data"):
    del st.session_state[review_key]
    st.session_state.pop(f"navigation_warning_{paper_key}", None)
    st.rerun()


st.sidebar.write(
    f"Review status: {paper['status']}"
)

manage_data(
    collection,
    paper_id,
    review,
    reviewer
)

# =====================================
# 4. Material and section selection
# =====================================

# Navigation is independent of the selector widgets. A requested destination
# is committed only after the editor form has saved successfully.
nav_key = f"active_navigation_{paper_key}"
warning_key = f"navigation_warning_{paper_key}"
locations = [
    (material, sec, cat)
    for material, sections in working_data.items()
    for sec, data in sections.items()
    for cat in get_groups(data, (material, sec))
]
if not locations:
    st.warning("No review categories available.")
    st.stop()
if st.session_state.get(nav_key) not in locations:
    st.session_state[nav_key] = locations[0]
    st.session_state.pop(warning_key, None)
sample, section, group = st.session_state[nav_key]
position = locations.index((sample, section, group))


def progress_label(name, counts):
    done, total = counts
    symbol = "✓" if done == total else ("◐" if done else "○")
    return f"{symbol} {name} ({done}/{total})"


def navigate_to(target):
    st.session_state[nav_key] = target
    st.session_state.pop(warning_key, None)
    # Reset destination selectors before they are instantiated on next run.
    st.session_state[f"destination_reset_{paper_key}"] = True
    st.rerun()


st.sidebar.caption(f"Current: {sample} / {section} / {group}")
st.sidebar.subheader("Review Navigation")
# The selectors stage a destination; they do not leave the editor form.
selection_keys = [f"destination_{paper_key}_{part}" for part in ("sample", "section", "group")]
if st.session_state.pop(f"destination_reset_{paper_key}", False) or selection_keys[0] not in st.session_state:
    for key, value in zip(selection_keys, (sample, section, group)):
        st.session_state[key] = value

def select_valid(key, options):
    if st.session_state.get(key) not in options:
        st.session_state[key] = options[0]

available_samples = list(dict.fromkeys(m for m, s, g in locations))
select_valid(selection_keys[0], available_samples)
target_sample = st.sidebar.selectbox(
    "Material Sample", available_samples, key=selection_keys[0],
    format_func=lambda m: progress_label(m, review_progress(working_data[m], field_statuses, (m,)))
)
available_sections = list(dict.fromkeys(s for m, s, g in locations if m == target_sample))
select_valid(selection_keys[1], available_sections)
target_section = st.sidebar.selectbox(
    "Data Section", available_sections, key=selection_keys[1],
    format_func=lambda s: progress_label(s, review_progress(working_data[target_sample][s], field_statuses, (target_sample, s)))
)
target_data = working_data[target_sample][target_section]
select_valid(selection_keys[2], list(get_groups(target_data, (target_sample, target_section))))
target_group = st.sidebar.selectbox(
    "Data Category", list(get_groups(target_data, (target_sample, target_section))), key=selection_keys[2],
    format_func=lambda g: progress_label(g, category_progress(target_data, field_statuses, (target_sample, target_section), g))
)
selected_target = (target_sample, target_section, target_group)
st.sidebar.caption("Select a destination, then use Save & Go to Selected Category below the editor.")
hide_missing = st.sidebar.checkbox("Hide Not Reported fields", value=False)
st.sidebar.info("Save the current category before switching papers, filters, or managing data.")

next_target = locations[position + 1] if position + 1 < len(locations) else None
previous_target = locations[position - 1] if position else None
if next_target is None:
    next_label = "Save & Check Review"
elif next_target[0] != sample:
    next_label = "Save & Next Sample"
elif next_target[1] != section:
    next_label = "Save & Next Section"
else:
    next_label = "Save & Next Category"


def pending_on_departure(data, statuses, source, target):
    m, s, g = source
    if target is None:
        return incomplete_fields(data, statuses), "Paper"
    if target[0] != m:
        return incomplete_fields(data[m], statuses, (m,)), "Sample"
    if target[1] != s:
        return incomplete_fields(data[m][s], statuses, (m, s)), "Section"
    return incomplete_fields(data[m][s], statuses, (m, s), g), "Category"


# =====================================
# 5. PDF and editor layout
# =====================================


left, right = st.columns([1, 1])

with left:

    st.subheader("Original PDF")

    pdf_path = paper.get("pdf_path")

    current_section = working_data[sample][section]

    evidence = collect_evidence(
        current_section
    )

    show_pdf_viewer(
        pdf_path=pdf_path,
        paper_key=paper_key,
        evidence=evidence
    )


with right:

    st.subheader("Data Review — First Pass")
    st.caption("Saved status colors: 🟨 Uncertain | 🟩 Verified | 🟦 Corrected | ⬜ Pending")
    counts = status_counts(working_data, field_statuses)
    st.caption(f"Uncertain: {counts['Uncertain']} | Verified: {counts['Verified']} | Corrected: {counts['Corrected']} | Pending: {counts['Pending']}")
    st.caption("Uncertain counts as inspected in the first pass, but is not a resolved Ground Truth field.")

    completed, total_fields = review_progress(
        working_data,
        field_statuses
    )

    st.progress(
        completed / total_fields
        if total_fields else 0
    )

    st.caption(
        f"Paper Progress: "
        f"{completed}/{total_fields} fields reviewed"
    )


    section_completed, section_total = review_progress(
        working_data[sample][section],
        field_statuses,
        prefix=(sample, section)
    )

    st.progress(
        section_completed / section_total
        if section_total else 0
    )

    st.caption(
        f"Section Progress: "
        f"{section_completed}/{section_total}"
    )

    category_done, category_total = category_progress(
        working_data[sample][section], field_statuses, (sample, section), group
    )
    st.progress(category_done / category_total if category_total else 1.0)
    st.caption(f"Category Progress: {category_done}/{category_total} fields reviewed")
    st.write(sample)
    st.caption(f"{section} / {group} — Category {position + 1} of {len(locations)}")

    # Confirmation is displayed only after the draft has been saved.
    pending_nav = st.session_state.get(warning_key)
    if pending_nav:
        target = pending_nav["target"]
        if (pending_nav["source"] != (sample, section, group)
                or pending_nav.get("revision") != review["revision"]
                or (target is not None and target not in locations)):
            st.session_state.pop(warning_key, None)
        else:
            remaining, scope = pending_on_departure(working_data, field_statuses, (sample, section, group), target)
            if remaining:
                st.warning(f"Incomplete {scope} Review: {len(remaining)} fields still require review. Your draft has been saved.")
                st.dataframe(pd.DataFrame(remaining), hide_index=True)
                if target is not None:
                    c_back, c_skip = st.columns(2)
                    if c_back.button("Return to Current Category", key=f"stay_{paper_key}"):
                        st.session_state.pop(warning_key, None)
                        st.rerun()
                    if c_skip.button("Continue Anyway", key=f"skip_{paper_key}"):
                        navigate_to(target)
                else:
                    if st.button("Return to Review", key=f"stay_{paper_key}"):
                        st.session_state.pop(warning_key, None)
                        st.rerun()
                st.stop()
            elif target is not None:
                navigate_to(target)
            else:
                st.session_state.pop(warning_key, None)
                st.success("First-pass inspection complete. Complete validation and prepare the handoff below.")
    if hide_missing:
        st.info("Not Reported fields are hidden but still count toward review completion.")

    section_data = working_data[sample][section]

    original_section = (
        original_data
        .get(sample, {})
        .get(section)
    )

    # Display source evidence
    if isinstance(section_data, dict):

        for key, value in section_data.items():

            if "Source_Text" in key:

                with st.expander(
                    key,
                    expanded=True
                ):
                    st.write(value)

    # Unique editor identity
    editor_key = hashlib.sha256(
        json.dumps([
            reviewer_id,
            paper_id,
            sample,
            section,
            group,
            review["revision"],
            hide_missing
        ]).encode()
    ).hexdigest()

    with st.form(f"form_{editor_key}"):

        try:
            edited_section, changes, new_statuses = edit_section(
                section_data,
                original_section,
                editor_key,
                hide_missing,
                field_statuses,
                (sample, section),
                group
            )

            valid = True

        except ValueError as e:

            st.error(str(e))
            edited_section = section_data
            new_statuses = field_statuses
            changes = []
            valid = False

        comments = st.text_area(
            "Reviewer Comments"
        )

        st.caption(
            "Bulk review confirms remaining visible Pending fields. "
            "Explicit Uncertain, Verified and Corrected decisions are preserved."
        )

        save_draft = st.form_submit_button(
            "Save Draft",
            use_container_width=True
        )

        verify_category = st.form_submit_button(
            "Mark Remaining Visible Fields as Reviewed",
            use_container_width=True
        )

        reset_category = st.form_submit_button(
            "Reset Category Status",
            use_container_width=True
        )

        prev_clicked = st.form_submit_button(
            "Save & Previous Category", disabled=previous_target is None,
            use_container_width=True
        )
        next_clicked = st.form_submit_button(next_label, type="primary", use_container_width=True)
        go_clicked = st.form_submit_button(
            "Save & Go to Selected Category", disabled=selected_target == (sample, section, group),
            use_container_width=True
        )

    # Apply bulk review status
    if valid and (verify_category or reset_category):

        new_statuses, bulk_changes = bulk_review_category(
            edited_section,
            original_section,
            new_statuses,
            (sample, section),
            group,
            hide_missing=hide_missing,
            reset=reset_category,
            visible_data=section_data
        )
        changes.extend(bulk_changes)


    # Save current section
    if (
        save_draft
        or verify_category
        or reset_category
        or prev_clicked
        or next_clicked
        or go_clicked
    ) and valid:

        if not reviewer.strip():
            st.error("Please enter reviewer name.")

        else:

            new_data = copy.deepcopy(working_data)
            new_data[sample][section] = edited_section

            now = datetime.now(timezone.utc)

            history_entry = {
                "action": "save_draft",
                "reviewer": reviewer,
                "timestamp": now,
                "sample": sample,
                "section": section,
                "category": group,
                "changes": changes,
                "comments": comments
            }

            result = collection.update_one(
                {
                    "paper_id": paper_id,
                    "revision": review["revision"]
                },
                {
                    "$set": {
                        "draft_data": new_data,
                        "field_statuses": new_statuses,
                        "status": "in_progress",
                        "reviewer": reviewer,
                        "updated_at": now
                    },
                    "$push": {
                        "history": history_entry
                    },
                    "$inc": {
                        "revision": 1
                    }
                }
            )

            if result.matched_count == 0:

                st.error(
                    "This paper was updated by another "
                    "reviewer. Reload saved data."
                )

            else:

                review["data"] = new_data
                review["field_statuses"] = new_statuses
                review["revision"] += 1

                st.session_state["notice"] = (
                    f"Draft saved: {len(changes)} fields modified."
                )

                st.session_state.pop(warning_key, None)
                if prev_clicked or next_clicked or go_clicked:
                    target = previous_target if prev_clicked else (next_target if next_clicked else selected_target)
                    remaining, scope = pending_on_departure(new_data, new_statuses, (sample, section, group), target)
                    # A structural edit can change category names; never jump to a stale destination.
                    new_locations = [
                        (m, s, g) for m, sections in new_data.items()
                        for s, data in sections.items() for g in get_groups(data, (m, s))
                    ]
                    if new_locations != locations:
                        st.session_state["notice"] = "Draft saved. Categories changed; select a new destination."
                    elif remaining:
                        st.session_state[warning_key] = {"source": (sample, section, group), "target": target, "revision": review["revision"]}
                    elif target is not None:
                        navigate_to(target)
                    else:
                        st.session_state["notice"] = "First-pass inspection complete. Complete validation and prepare the handoff below."
                st.rerun()



# =====================================
# Data Quality Validation
# =====================================

st.divider()

st.subheader("Data Quality Validation")

validation_issues = validate_paper(
    working_data
)

errors = [
    issue for issue in validation_issues
    if issue["Level"] == "Error"
]

warnings = [
    issue for issue in validation_issues
    if issue["Level"] == "Warning"
]

v1, v2, v3 = st.columns(3)

v1.metric(
    "Validation Errors",
    len(errors)
)

v2.metric(
    "Validation Warnings",
    len(warnings)
)

v3.metric(
    "Schema Status",
    "Passed" if not errors else "Failed"
)

if errors:

    st.error(
        "Please resolve all validation errors "
        "before preparing the first-pass handoff."
    )

elif warnings:

    st.warning(
        "Please review the validation warnings."
    )

else:

    st.success(
        "All validation checks passed."
    )

with st.expander(
    "Validation Report",
    expanded=bool(errors)
):

    if validation_issues:

        st.dataframe(
            pd.DataFrame(validation_issues),
            hide_index=True
        )

    else:

        st.write("No validation issues found.")

warnings_confirmed = True

if warnings:

    warnings_confirmed = st.checkbox(
        "I have reviewed all validation warnings "
        "and confirmed the reported values.",
        key=f"warnings_{paper_key}_{review['revision']}"
    )





# =====================================
# 6. Submit complete Ground Truth
# =====================================


st.divider()

st.subheader("First-pass Handoff")
st.caption("Save all changes before preparing the handoff. A handoff is a review snapshot, not final Ground Truth.")
first_remaining = incomplete_fields(working_data, field_statuses)
first_counts = status_counts(working_data, field_statuses)
if first_remaining:
    st.warning(f"{len(first_remaining)} fields still require first-pass review.")
else:
    st.success(
        f"First pass complete. Expert B must review {first_counts['Corrected']} Corrected "
        f"and {first_counts['Uncertain']} Uncertain fields. "
        f"{first_counts['Verified']} Verified fields are accepted by default and remain editable."
    )
    if not errors and warnings_confirmed:
        saved_review = collection.find_one({"paper_id": paper_id})
        if (saved_review is not None and saved_review.get("revision") == review["revision"]
                and saved_review.get("draft_data") == working_data
                and saved_review.get("field_statuses", {}) == field_statuses):
            pdf_path = saved_review.get("pdf_path")
            if pdf_path and Path(pdf_path).is_file():
                handoff_confirm = st.checkbox(
                    "I confirm this is my saved first-pass review, including all Uncertain decisions.",
                    key=f"handoff_confirm_{paper_key}_{review['revision']}"
                )
                if handoff_confirm:
                    try:
                        package = build_handoff(paper_id, reviewer_id, reviewer, review["revision"], original_data, working_data, field_statuses, Path(pdf_path).read_bytes())
                        st.download_button("Download First-pass Handoff", package, file_name="first_pass_handoff.zip", mime="application/zip", key=f"handoff_download_{paper_key}")
                    except (ValueError, OSError) as exc:
                        st.error(str(exc))
            else:
                st.error("Cannot prepare handoff: matching PDF not found.")
        else:
            st.warning("Save the current draft and reload if the saved revision has changed.")
    else:
        st.info("Resolve validation errors and confirm warnings before handoff.")

if "notice" in st.session_state:
    st.success(st.session_state.pop("notice"))


# =====================================
# 7. Download Ground Truth
# =====================================

if (
    paper.get("status") == "reviewed"
    and paper.get("ground_truth") is not None
):

    st.download_button(
        label="Download Expert Review JSON",
        data=json.dumps(
            paper["ground_truth"],
            indent=4,
            ensure_ascii=False
        ),
        file_name=(
            f"{paper_id}_{reviewer_id}_review.json"
        ),
        mime="application/json"
    )


# =====================================
# 8. Review history
# =====================================

with st.expander("Review History"):

    history = paper.get("history", [])

    if not history:

        st.info("No review history yet.")

    else:

        for entry in reversed(history):

            st.json(
                json.loads(
                    json.dumps(entry, default=str)
                ),
                expanded=False
            )


st.divider()

with st.expander("Classification Code Reference"):

    tab1, tab2, tab3 = st.tabs([
        "Crystal Structure",
        "Deformation Mechanism",
        "Temperature Category"
    ])

    with tab1:

        st.dataframe(
            pd.DataFrame([
                {
                    "Code": str(code),
                    "Crystal Structure": name
                }
                for code, name
                in STRUCTURE_CODES.items()
            ]),
            hide_index=True
        )

    with tab2:

        st.dataframe(
            pd.DataFrame([
                {
                    "Code": (
                        "null"
                        if code is None
                        else str(code)
                    ),
                    "Mechanism": name
                }
                for code, name
                in MECHANISM_CODES.items()
            ]),
            hide_index=True
        )

    with tab3:

        st.dataframe(
            pd.DataFrame([
                {
                    "Code": str(code),
                    "Temperature Category": name
                }
                for code, name
                in TEMPERATURE_CODES.items()
            ]),
            hide_index=True
        )
