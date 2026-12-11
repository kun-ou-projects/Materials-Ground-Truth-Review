
import json
import hashlib

import streamlit as st
import pandas as pd

from auth import require_role

from database import (
    collection as papers,
    final_ground_truth,
    evaluation_results
)

from evaluation import (
    calculate_metrics,
    calculate_category_metrics,
    calculate_numeric_field_metrics
)

from evaluation_config import EVALUATION_VERSION


current_user = require_role("admin")

st.title("Dataset Evaluation Dashboard")


def digest(value):

    return hashlib.sha256(
        json.dumps(
            value,
            sort_keys=True,
            ensure_ascii=False,
            allow_nan=False
        ).encode("utf-8")
    ).hexdigest()


def format_metric(value):

    return (
        f"{value:.2%}"
        if value is not None
        else "N/A"
    )


def average(values):

    valid = [
        value for value in values
        if value is not None
    ]

    return (
        sum(valid) / len(valid)
        if valid else None
    )


# =====================================
# 1. Evaluation protocol selection
# =====================================

relative_percent = st.sidebar.number_input(
    "Relative Numerical Tolerance (%)",
    min_value=0.0,
    max_value=100.0,
    value=0.0,
    step=0.5
)

relative_tolerance = relative_percent / 100.0


documents = list(
    evaluation_results.find({

        "evaluation_version": EVALUATION_VERSION,

        "settings.relative_tolerance":
            relative_tolerance,

        "settings.absolute_tolerance": 0.0

    }).sort("evaluated_at", -1)
)


# =====================================
# 2. Select latest valid evaluation
#    for each paper
# =====================================

selected = {}

for document in documents:

    paper_id = document["paper_id"]

    if paper_id in selected:
        continue

    original = papers.find_one({
        "paper_id": paper_id
    })

    final = final_ground_truth.find_one({
        "paper_id": paper_id
    })

    if final is not None and final.get("original_data") is not None:
        original = {"original_data": final["original_data"]}

    if original is None or final is None:
        continue

    if document["original_hash"] != digest(
        original["original_data"]
    ):
        continue

    if document["ground_truth_hash"] != digest(
        final["ground_truth"]
    ):
        continue

    selected[paper_id] = document


if not selected:

    st.info(
        "No valid saved evaluations "
        "for the selected protocol."
    )

    st.stop()


# =====================================
# 3. Aggregate field results
# =====================================

all_rows = []

paper_metrics = []

manifest = []


for paper_id, document in selected.items():

    rows = document["field_results"]

    for row in rows:

        all_rows.append({
            "Paper ID": paper_id,
            **row
        })

    metrics = calculate_metrics(rows)

    metrics.pop("MAE", None)
    metrics.pop("RMSE", None)

    paper_metrics.append({
        "Paper ID": paper_id,
        **metrics
    })

    manifest.append({
        "Paper ID": paper_id,

        "Evaluation Key":
            document["evaluation_key"],

        "Original Hash":
            document["original_hash"],

        "Ground Truth Hash":
            document["ground_truth_hash"],

        "Alignment Hash":
            document["alignment_hash"]
    })


# =====================================
# 4. Micro and macro metrics
# =====================================

micro = calculate_metrics(all_rows)

macro = {
    metric: average([
        row[metric]
        for row in paper_metrics
    ])

    for metric in [
        "Precision",
        "Recall",
        "F1",
        "Accuracy"
    ]
}


total_finalized = final_ground_truth.count_documents(
    {}
)


st.metric(
    "Evaluated Papers",
    f"{len(selected)} / {total_finalized}"
)


st.progress(
    len(selected) / total_finalized
    if total_finalized else 0.0
)


st.subheader("Micro-average Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Precision",
    format_metric(micro["Precision"])
)

c2.metric(
    "Recall",
    format_metric(micro["Recall"])
)

c3.metric(
    "F1",
    format_metric(micro["F1"])
)

c4.metric(
    "Accuracy",
    format_metric(micro["Accuracy"])
)


st.subheader("Macro-average Performance")

c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Precision",
    format_metric(macro["Precision"])
)

c2.metric(
    "Recall",
    format_metric(macro["Recall"])
)

c3.metric(
    "F1",
    format_metric(macro["F1"])
)

c4.metric(
    "Accuracy",
    format_metric(macro["Accuracy"])
)


# =====================================
# 5. Paper-level metrics
# =====================================

st.subheader("Performance by Paper")

paper_df = pd.DataFrame(paper_metrics)

st.dataframe(
    paper_df,
    hide_index=True
)


# =====================================
# 6. Category-level metrics
# =====================================

st.subheader("Performance by Category")

category_df = pd.DataFrame(
    calculate_category_metrics(all_rows)
)

if not category_df.empty:

    st.bar_chart(
        category_df.set_index(
            "Category"
        )[
            ["Precision", "Recall", "F1"]
        ]
    )

    st.dataframe(
        category_df,
        hide_index=True
    )


# =====================================
# 7. Numeric field metrics
# =====================================

st.subheader("Numeric Error by Field")

numeric_df = pd.DataFrame(
    calculate_numeric_field_metrics(
        all_rows
    )
)

st.dataframe(
    numeric_df,
    hide_index=True
)


# =====================================
# 8. Export research results
# =====================================

st.divider()

st.subheader("Export Evaluation Reports")


summary_df = pd.DataFrame([
    {
        "Average": "Micro",
        **{
            metric: micro[metric]
            for metric in [
                "Precision",
                "Recall",
                "F1",
                "Accuracy"
            ]
        }
    },
    {
        "Average": "Macro",
        **macro
    }
])


reports = {

    "evaluation_summary.csv":
        summary_df,

    "paper_level_metrics.csv":
        paper_df,

    "category_level_metrics.csv":
        category_df,

    "numeric_field_metrics.csv":
        numeric_df,

    "all_field_results.csv":
        pd.DataFrame(all_rows),

    "evaluation_manifest.csv":
        pd.DataFrame(manifest)
}


for filename, dataframe in reports.items():

    st.download_button(
        f"Download {filename}",

        data=dataframe.to_csv(
            index=False
        ).encode("utf-8-sig"),

        file_name=filename,

        mime="text/csv",

        key=f"download_{filename}"
    )
