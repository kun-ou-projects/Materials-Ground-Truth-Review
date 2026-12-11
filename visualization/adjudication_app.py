
import copy
import json
import hashlib

import streamlit as st
import pandas as pd

from auth import require_role

from datetime import datetime, timezone

from database import (
    collection as papers,
    expert_reviews,
    final_ground_truth
)

from reviewer_config import REVIEWERS

from assignment_manager import (
    initialize_assignments,
    get_assignment_progress
)

from compare_reviews import (
    compare_reviews,
    agreement_summary
)

from validator import validate_paper

from field_adjudication import (
    align_reviews,
    resolve_disagreements,
    short_hash
)

current_user = require_role("admin")

st.title("Ground Truth Adjudication")

initialize_assignments()


# =====================================
# 1. Select paper
# =====================================

paper_list = list(
    papers.find(
        {},
        {"paper_id": 1}
    ).sort("paper_id", 1)
)

if not paper_list:

    st.warning("No papers available.")
    st.stop()


paper_id = st.sidebar.selectbox(
    "Select Paper",
    [p["paper_id"] for p in paper_list]
)


# =====================================
# 2. Check assignment and progress
# =====================================

progress = get_assignment_progress(
    paper_id
)

assigned = progress["assigned"]

required = progress["required"]

completed = progress["completed"]


c1, c2, c3 = st.columns(3)

c1.metric(
    "Required Reviews",
    required
)

c2.metric(
    "Completed Reviews",
    len(completed)
)

c3.metric(
    "Status",
    progress["status"]
)


if required == 0:

    st.warning(
        "No reviewers have been assigned."
    )

    st.stop()


st.progress(
    len(completed) / required
)


# =====================================
# 3. Check existing Final Ground Truth
# =====================================

existing = final_ground_truth.find_one({
    "paper_id": paper_id
})

if existing is not None:

    st.success(
        "Final Ground Truth already exists."
    )

    st.json(
        existing["ground_truth"],
        expanded=False
    )

    st.download_button(
        "Download Final Ground Truth",
        data=json.dumps(
            existing["ground_truth"],
            indent=4,
            ensure_ascii=False
        ),
        file_name=(
            f"{paper_id}_ground_truth.json"
        ),
        mime="application/json"
    )

    st.stop()


# =====================================
# 4. Wait for assigned reviews
# =====================================

if len(completed) < required:

    remaining = [
        REVIEWERS.get(r, r)
        for r in assigned
        if r not in completed
    ]

    st.info(
        "Waiting for: "
        + ", ".join(remaining)
    )

    st.stop()


reviews = list(
    expert_reviews.find({
        "paper_id": paper_id,

        "reviewer_id": {
            "$in": assigned
        },

        "status": "reviewed",

        "ground_truth": {
            "$ne": None
        }
    })
)

review_map = {
    r["reviewer_id"]: r
    for r in reviews
}

if set(review_map) != set(assigned):

    st.warning(
        "Review status changed. Please reload."
    )

    st.stop()


snapshot_key = hashlib.sha256(
    json.dumps([
        paper_id,
        [
            [r, review_map[r]["revision"]]
            for r in sorted(review_map)
        ]
    ]).encode()
).hexdigest()[:16]



# =====================================
# 5. Prepare expert review data
# =====================================

summary = None

alignment_log = {}

decision_log = []

valid_json = True

review_data = {
    reviewer_id: review_map[
        reviewer_id
    ]["ground_truth"]

    for reviewer_id in assigned
}


# =====================================
# 6. Single or multiple expert mode
# =====================================

if required == 1:

    review_mode = "single_expert"

    selected_reviewer = assigned[0]

    st.subheader(
        "Single Expert Review"
    )

    st.success(
        "The assigned expert has completed "
        "the review."
    )

    candidate = copy.deepcopy(
        review_data[selected_reviewer]
    )

    edit_candidate = st.checkbox(
        "Manually edit final candidate",
        key=f"single_edit_{snapshot_key}"
    )

    if edit_candidate:

        candidate_text = st.text_area(
            "Final JSON",
            value=json.dumps(
                candidate,
                indent=4,
                ensure_ascii=False
            ),
            height=600,
            key=f"single_json_{snapshot_key}"
        )

        try:

            candidate = json.loads(
                candidate_text
            )

        except ValueError as error:

            st.error(str(error))

            valid_json = False


else:

    review_mode = "multiple_experts"

    st.subheader(
        "Multiple Expert Reviews"
    )

    selected_reviewer = st.selectbox(
        "Select baseline reviewer",
        assigned,
        format_func=lambda r: REVIEWERS.get(r, r),
        key=f"baseline_{snapshot_key}"
    )

    # -----------------------------
    # Material and Record alignment
    # -----------------------------

    st.subheader(
        "Material and Testing Record Alignment"
    )

    st.info(
        "Suggested matches are not final decisions. "
        "Confirm material identity and experimental "
        "conditions before proceeding."
    )

    aligned_data, alignment_log = align_reviews(
        review_data,
        selected_reviewer,
        snapshot_key
    )

    alignment_key = short_hash([
        snapshot_key,
        selected_reviewer,
        alignment_log
    ])

    alignment_confirmed = st.checkbox(
        "I have checked and confirmed all "
        "material and testing record alignments.",
        key=f"alignment_confirm_{alignment_key}"
    )

    if not alignment_confirmed:

        st.info(
            "Confirm alignment before "
            "resolving field disagreements."
        )

        st.stop()

    st.divider()

    # -----------------------------
    # Field-level adjudication
    # -----------------------------

    candidate, decision_log = resolve_disagreements(
        aligned_data,
        alignment_log,
        snapshot_key
    )

    if candidate is None:

        st.stop()

    # Invalidate final confirmation when
    # alignment or decisions change.

    snapshot_key = short_hash([
        snapshot_key,
        alignment_log,
        decision_log
    ])


# =====================================
# 7. Display final candidate
# =====================================

st.divider()

st.subheader(
    "Final Ground Truth Candidate"
)

if valid_json:

    st.json(
        candidate,
        expanded=False
    )

    st.download_button(
        "Download Candidate JSON",
        data=json.dumps(
            candidate,
            indent=4,
            ensure_ascii=False
        ),
        file_name=(
            f"{paper_id}_candidate.json"
        ),
        mime="application/json"
    )


# =====================================
# 8. Validate final candidate
# =====================================

issues = []

if valid_json:

    issues = validate_paper(
        candidate
    )

errors = [
    issue for issue in issues
    if issue["Level"] == "Error"
]

warnings = [
    issue for issue in issues
    if issue["Level"] == "Warning"
]

if issues:

    st.dataframe(
        pd.DataFrame(issues),
        hide_index=True
    )

if errors:

    st.error(
        "Resolve all validation errors "
        "before finalization."
    )

elif valid_json and not warnings:

    st.success(
        "Validation passed."
    )


candidate_key = ""

if valid_json:

    candidate_key = hashlib.sha256(
        json.dumps(
            candidate,
            sort_keys=True,
            ensure_ascii=False
        ).encode()
    ).hexdigest()[:16]


# =====================================
# 9. Final confirmation
# =====================================

st.divider()

st.subheader("Confirm Final Ground Truth")

adjudicator = current_user["email"]

st.text_input(
    "Confirmed By",
    value=adjudicator,
    disabled=True
)

notes = st.text_area(
    "Finalization Notes"
)

confirmed = st.checkbox(
    "I confirm that the candidate represents "
    "the final reviewed data and that all "
    "validation warnings and relevant expert "
    "disagreements have been resolved.",
    key=f"confirm_{snapshot_key}_{candidate_key}"
)


# =====================================
# 10. Save Final Ground Truth
# =====================================

if st.button(
    "Save Final Ground Truth",
    type="primary",
    disabled=(
        not confirmed
        or not valid_json
        or bool(errors)
        or not adjudicator.strip()
        or not notes.strip()
    )
):

    # Recheck assignments before saving

    current_progress = get_assignment_progress(
        paper_id
    )

    if (
        set(current_progress["assigned"])
        != set(assigned)
        or set(current_progress["completed"])
        != set(assigned)
    ):

        st.error(
            "Assignments or review status changed. "
            "Please reload before saving."
        )

        st.stop()


    # Recheck expert review revisions

    for reviewer_id in assigned:

        current = expert_reviews.find_one({
            "paper_id": paper_id,
            "reviewer_id": reviewer_id
        })

        if (
            current is None
            or current.get("status") != "reviewed"
            or current.get("revision")
            != review_map[reviewer_id]["revision"]
        ):

            st.error(
                "An expert review changed. "
                "Please reload before saving."
            )

            st.stop()


    # Store final result and provenance

    document = {
        "paper_id": paper_id,

        "ground_truth": candidate,

        "review_mode": review_mode,

        "alignment_log": alignment_log,

        "decision_log": decision_log,

        "adjudication_summary": {
            "resolved_disagreements": len(decision_log),
            "baseline_reviewer": selected_reviewer
        },

        "required_reviews": required,

        "adjudicator": adjudicator.strip(),

        "selected_reviewer": selected_reviewer,

        "source_reviews": [
            {
                "reviewer_id": reviewer_id,
                "revision": review_map[
                    reviewer_id
                ]["revision"]
            }
            for reviewer_id in assigned
        ],

        "pairwise_agreement": None,

        "adjudication_notes": notes,

        "reviewed_at": datetime.now(
            timezone.utc
        )
    }

    result = final_ground_truth.update_one(
        {"paper_id": paper_id},
        {"$setOnInsert": document},
        upsert=True
    )

    if result.upserted_id is not None:

        st.rerun()

    else:

        st.warning(
            "Final Ground Truth already exists."
        )
