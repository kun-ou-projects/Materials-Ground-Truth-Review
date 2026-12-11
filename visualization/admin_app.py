
import streamlit as st
import pandas as pd

from database import collection as papers

from reviewer_config import REVIEWERS

from assignment_manager import (
    initialize_assignments,
    save_assignment,
    get_assignment_progress
)

from auth import require_role

current_user = require_role("admin")
st.title("Review Administration")


# =====================================
# Initialize assignments
# =====================================

initialize_assignments()

paper_list = list(
    papers.find(
        {},
        {
            "paper_id": 1,
            "assigned_reviewers": 1
        }
    ).sort("paper_id", 1)
)

if not paper_list:

    st.warning("No papers available.")

    st.stop()


# =====================================
# Overall statistics
# =====================================

progress_map = {
    p["paper_id"]: get_assignment_progress(
        p["paper_id"]
    )
    for p in paper_list
}

total = len(paper_list)

finalized = sum(
    p["status"] == "Finalized"
    for p in progress_map.values()
)

ready = sum(
    p["status"] == "Ready for Finalization"
    for p in progress_map.values()
)

assigned_tasks = sum(
    p["required"]
    for p in progress_map.values()
)

completed_tasks = sum(
    len(p["completed"])
    for p in progress_map.values()
)


c1, c2, c3, c4 = st.columns(4)

c1.metric("Total Papers", total)

c2.metric(
    "Completed Reviews",
    f"{completed_tasks}/{assigned_tasks}"
)

c3.metric("Ready for Finalization", ready)

c4.metric("Final Ground Truth", finalized)


st.progress(
    completed_tasks / assigned_tasks
    if assigned_tasks else 0.0
)


# =====================================
# Assignment table
# =====================================

st.subheader("Paper Assignment")

rows = []

for paper in paper_list:

    paper_id = paper["paper_id"]

    assigned = paper.get(
        "assigned_reviewers", []
    )

    row = {
        "Paper ID": paper_id
    }

    for reviewer_id in REVIEWERS:

        row[reviewer_id] = (
            reviewer_id in assigned
        )

    row["Required"] = len(assigned)

    row["Completed"] = len(
        progress_map[paper_id]["completed"]
    )

    row["Status"] = progress_map[
        paper_id
    ]["status"]

    rows.append(row)


table = pd.DataFrame(rows)

column_config = {
    reviewer_id: st.column_config.CheckboxColumn(
        reviewer_name
    )
    for reviewer_id, reviewer_name
    in REVIEWERS.items()
}


with st.form("assignment_form"):

    edited = st.data_editor(
        table,
        column_config=column_config,
        disabled=[
            "Paper ID",
            "Required",
            "Completed",
            "Status"
        ],
        hide_index=True,
        num_rows="fixed"
    )

    save = st.form_submit_button(
        "Save Assignments",
        type="primary"
    )


if save:

    changed_count = 0
    failures = []

    for _, row in edited.iterrows():

        paper_id = row["Paper ID"]

        reviewer_ids = [
            reviewer_id
            for reviewer_id in REVIEWERS
            if bool(row[reviewer_id])
        ]

        previous = progress_map[
            paper_id
        ]["assigned"]

        if set(previous) == set(reviewer_ids):
            continue

        try:

            save_assignment(
                paper_id,
                reviewer_ids
            )

            changed_count += 1

        except ValueError as error:

            failures.append(
                f"{paper_id}: {error}"
            )

    if failures:

        st.warning(
            f"Saved {changed_count} changes."
        )

        for failure in failures:
            st.error(failure)

    else:

        st.session_state["assignment_notice"] = (
            f"Updated {changed_count} papers."
        )

        st.rerun()


if "assignment_notice" in st.session_state:

    st.success(
        st.session_state.pop(
            "assignment_notice"
        )
    )


# =====================================
# Reviewer workload
# =====================================

st.divider()

st.subheader("Reviewer Workload")

workload = []

for reviewer_id, name in REVIEWERS.items():

    assigned = sum(
        reviewer_id in p["assigned"]
        for p in progress_map.values()
    )

    completed = sum(
        reviewer_id in p["completed"]
        for p in progress_map.values()
    )

    workload.append({
        "Reviewer": name,
        "Assigned": assigned,
        "Completed": completed,
        "Remaining": assigned - completed,
        "Progress": (
            completed / assigned
            if assigned else 0.0
        )
    })


st.dataframe(
    pd.DataFrame(workload),
    column_config={
        "Progress": st.column_config.ProgressColumn(
            "Progress",
            min_value=0,
            max_value=1,
            format="%.0f%%"
        )
    },
    hide_index=True
)
