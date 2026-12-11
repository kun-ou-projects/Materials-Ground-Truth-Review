
import json
import hashlib

import pandas as pd
import streamlit as st

from datetime import datetime, timezone

from auth import require_role

from database import (
    collection as papers,
    final_ground_truth,
    evaluation_results
)

from field_adjudication import align_reviews

from evaluation import (
    evaluate_paper,
    calculate_metrics,
    calculate_category_metrics,
    calculate_numeric_field_metrics
)

from evaluation_config import EVALUATION_VERSION


current_user = require_role("admin", "expert")

st.title("LLM Extraction Evaluation")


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

    if value is None:
        return "N/A"

    return f"{value:.2%}"


final_query = {} if current_user["role"] == "admin" else {"second_reviewer_id": current_user["reviewer_id"], "second_reviewer": current_user["email"]}

finalized_papers = list(
    final_ground_truth.find(
        final_query,
        {"paper_id": 1}
    ).sort("paper_id", 1)
)


if not finalized_papers:

    st.info(
        "No finalized Ground Truth available."
    )

    st.stop()


paper_options = [p["paper_id"] for p in finalized_papers]
selection_key = f"evaluation_paper_{current_user['email']}"
requested = st.session_state.pop("evaluation_target_paper", None)
if requested in paper_options:
    st.session_state[selection_key] = requested
elif st.session_state.get(selection_key) not in paper_options:
    st.session_state[selection_key] = paper_options[0]
paper_id = st.sidebar.selectbox("Evaluation Paper", paper_options, key=selection_key)


original = papers.find_one({
    "paper_id": paper_id
})

final = final_ground_truth.find_one({**final_query, "paper_id": paper_id})


if final is not None and final.get("original_data") is not None:
    original = {"original_data": final["original_data"]}

if original is None or final is None:

    st.error("Evaluation data not found.")

    st.stop()


predicted_data = original["original_data"]

ground_truth = final["ground_truth"]
if final.get("review_mode") == "sequential_two_pass":
    st.success("Final Ground Truth saved by the second reviewer. No adjudication required.")


original_hash = digest(predicted_data)

ground_truth_hash = digest(ground_truth)


snapshot_key = digest([
    paper_id,
    original_hash,
    ground_truth_hash,
    EVALUATION_VERSION
])



st.subheader(
    "Material and Testing Record Alignment"
)

st.info(
    "Ground Truth is the reference. "
    "Confirm all suggested matches before evaluation."
)


review_data = {
    "Ground Truth": ground_truth,
    "LLM": predicted_data
}


aligned_data, alignment_log = align_reviews(
    review_data=review_data,
    baseline_id="Ground Truth",
    snapshot_key=snapshot_key
)


alignment_hash = digest(alignment_log)


alignment_confirmed = st.checkbox(
    "I confirm the material and "
    "testing record alignments.",
    key=f"eval_align_{snapshot_key}_{alignment_hash}"
)


if not alignment_confirmed:

    st.stop()


st.divider()

st.subheader("Evaluation Settings")


relative_percent = st.number_input(
    "Relative Numerical Tolerance (%)",
    min_value=0.0,
    max_value=100.0,
    value=0.0,
    step=0.5
)

relative_tolerance = relative_percent / 100.0


absolute_tolerance = 0.0


settings = {
    "relative_tolerance": relative_tolerance,
    "absolute_tolerance": absolute_tolerance,
    "evaluation_version": EVALUATION_VERSION
}


evaluation_key = digest([
    snapshot_key,
    alignment_hash,
    settings
])


rows = evaluate_paper(

    predicted_data=aligned_data["LLM"],

    ground_truth=aligned_data["Ground Truth"],

    relative_tolerance=relative_tolerance,

    absolute_tolerance=absolute_tolerance
)


metrics = calculate_metrics(rows)

category_metrics = calculate_category_metrics(
    rows
)

numeric_metrics = calculate_numeric_field_metrics(
    rows
)


st.divider()

st.subheader("Overall Extraction Performance")


c1, c2, c3, c4 = st.columns(4)

c1.metric(
    "Precision",
    format_metric(metrics["Precision"])
)

c2.metric(
    "Recall",
    format_metric(metrics["Recall"])
)

c3.metric(
    "F1 Score",
    format_metric(metrics["F1"])
)

c4.metric(
    "Accuracy",
    format_metric(metrics["Accuracy"])
)


st.caption(
    "Accuracy excluding jointly absent fields: "
    + format_metric(
        metrics["Accuracy Excluding TN"]
    )
)


m1, m2, m3, m4 = st.columns(4)

m1.metric("TP", metrics["TP"])
m2.metric("FP", metrics["FP"])
m3.metric("FN", metrics["FN"])
m4.metric("TN", metrics["TN"])


st.caption(
    f"Evaluated fields: "
    f"{metrics['Evaluated Fields']} | "
    f"Excluded fields: "
    f"{metrics['Excluded Fields']}"
)


st.subheader("Performance by Category")

category_df = pd.DataFrame(
    category_metrics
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


st.subheader("Numerical Error by Field")

numeric_df = pd.DataFrame(
    numeric_metrics
)

if not numeric_df.empty:

    st.dataframe(
        numeric_df,
        hide_index=True
    )

else:

    st.info(
        "No comparable numeric pairs."
    )


st.divider()

st.subheader("Field-level Evaluation Details")


details_df = pd.DataFrame(rows)


result_filter = st.multiselect(
    "Filter Evaluation Results",

    [
        "TP",
        "FP",
        "FN",
        "TN",
        "Wrong Value",
        "Excluded: Unknown GT"
    ],

    default=[
        "FP",
        "FN",
        "Wrong Value"
    ]
)


if not details_df.empty:

    filtered_df = details_df[
        details_df["Result"].isin(
            result_filter
        )
    ]

    st.dataframe(
        filtered_df,
        hide_index=True
    )

    st.download_button(
        "Download Field-level Evaluation CSV",

        data=details_df.to_csv(
            index=False
        ).encode("utf-8-sig"),

        file_name=(
            f"{paper_id}_evaluation_details.csv"
        ),

        mime="text/csv"
    )


st.download_button(
    "Download Category Metrics CSV",

    data=category_df.to_csv(
        index=False
    ).encode("utf-8-sig"),

    file_name=(
        f"{paper_id}_category_metrics.csv"
    ),

    mime="text/csv"
)


st.divider()

existing_result = evaluation_results.find_one({
    "paper_id": paper_id,
    "evaluation_key": evaluation_key
})


if existing_result is not None:

    st.success(
        "This evaluation has already been saved."
    )


if existing_result is None:

    overall_metrics = {
        key: value
        for key, value in metrics.items()
        if key not in ("MAE", "RMSE")
    }

    document = {
        "paper_id": paper_id,

        "evaluation_key": evaluation_key,

        "evaluation_version": EVALUATION_VERSION,

        "original_hash": original_hash,

        "ground_truth_hash": ground_truth_hash,

        "alignment_hash": alignment_hash,

        "alignment_log": alignment_log,

        "settings": settings,

        "overall_metrics": overall_metrics,

        "category_metrics": category_metrics,

        "numeric_metrics": numeric_metrics,

        "field_results": rows,

        "evaluated_by": current_user["email"],

        "evaluated_at": datetime.now(
            timezone.utc
        )
    }

    result = evaluation_results.update_one(
        {
            "paper_id": paper_id,
            "evaluation_key": evaluation_key
        },
        {
            "$setOnInsert": document
        },
        upsert=True
    )

    if result.upserted_id is not None:

        st.rerun()

    else:

        st.info(
            "Evaluation already exists."
        )


if final.get("review_mode") == "sequential_two_pass":
    from final_exchange import make_final_package
    st.download_button("Download Final Ground Truth + Evaluation Package", make_final_package(final, {"alignment_log":alignment_log,"settings":settings,"evaluation_key":evaluation_key}), file_name="final_ground_truth_with_evaluation.json", mime="application/json")
