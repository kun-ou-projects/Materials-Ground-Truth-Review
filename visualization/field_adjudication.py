
import copy
import json
import hashlib

import streamlit as st

from alignment import (
    fingerprint,
    suggest_material,
    suggest_record,
    record_label,
    unique_name,
    restore_paper
)

from reviewer_config import REVIEWERS


def short_hash(value):

    return hashlib.sha256(
        fingerprint(value).encode("utf-8")
    ).hexdigest()[:24]


def align_reviews(
    review_data,
    baseline_id,
    snapshot_key
):

    material_catalog = {}

    record_catalog = {}

    aligned = {}

    alignment_log = {}

    ordered_reviewers = [
        baseline_id
    ] + [
        reviewer_id
        for reviewer_id in review_data
        if reviewer_id != baseline_id
    ]

    for reviewer_id in ordered_reviewers:

        data = review_data[reviewer_id]

        reviewer_name = REVIEWERS.get(
            reviewer_id,
            reviewer_id
        )

        aligned[reviewer_id] = {}

        alignment_log[reviewer_id] = []

        used_materials = set()

        is_baseline = (
            reviewer_id == baseline_id
        )

        with st.expander(
            f"Alignment — {reviewer_name}",
            expanded=not is_baseline
        ):

            if is_baseline:

                st.caption(
                    "Baseline materials define the "
                    "initial alignment structure."
                )

            for material_name, material in data.items():

                st.markdown(
                    f"**{material_name}**"
                )

                available = {
                    name: value
                    for name, value
                    in material_catalog.items()
                    if name not in used_materials
                }

                # -----------------------------
                # Material alignment
                # -----------------------------

                if is_baseline:

                    canonical_name = material_name

                else:

                    suggested = suggest_material(
                        material_name,
                        material,
                        available
                    )

                    options = [
                        None,
                        *available.keys()
                    ]

                    index = (
                        options.index(suggested)
                        if suggested in available
                        else 0
                    )

                    widget_key = short_hash([
                        snapshot_key,
                        baseline_id,
                        reviewer_id,
                        material_name,
                        options,
                        available
                    ])

                    selected = st.selectbox(
                        "Align material with",
                        options=options,
                        index=index,
                        format_func=lambda x: (
                            "Keep as separate material"
                            if x is None else x
                        ),
                        key=f"material_{widget_key}"
                    )

                    if selected is None:

                        canonical_name = unique_name(
                            material_name,
                            material_catalog
                        )

                    else:

                        canonical_name = selected

                used_materials.add(
                    canonical_name
                )

                material_catalog.setdefault(
                    canonical_name,
                    material
                )

                record_catalog.setdefault(
                    canonical_name,
                    {}
                )

                normalized = copy.deepcopy(
                    material
                )

                records = material[
                    "properties"
                ]["Records"]

                normalized["properties"][
                    "Records"
                ] = {}

                used_records = set()

                material_log = {
                    "original_material": material_name,
                    "aligned_material": canonical_name,
                    "records": []
                }

                # -----------------------------
                # Testing Record alignment
                # -----------------------------

                for index, record in enumerate(records):

                    available_records = {
                        key: value

                        for key, value
                        in record_catalog[
                            canonical_name
                        ].items()

                        if key not in used_records
                    }

                    if is_baseline:

                        selected_record = None

                    else:

                        st.caption(
                            f"Record {index + 1}: "
                            + record_label(record)
                        )

                        suggested_record = suggest_record(
                            record,
                            available_records
                        )

                        record_options = [
                            None,
                            *available_records.keys()
                        ]

                        default_index = (
                            record_options.index(
                                suggested_record
                            )
                            if suggested_record
                            in available_records
                            else 0
                        )

                        record_widget_key = short_hash([
                            snapshot_key,
                            baseline_id,
                            reviewer_id,
                            material_name,
                            canonical_name,
                            index,
                            record_options,
                            available_records
                        ])

                        selected_record = st.selectbox(
                            "Align testing record with",
                            options=record_options,
                            index=default_index,
                            format_func=lambda x: (
                                "Keep as separate record"
                                if x is None else
                                f"{x}: "
                                + record_label(
                                    available_records[x]
                                )
                            ),
                            key=(
                                f"record_{record_widget_key}"
                            )
                        )

                    if selected_record is None:

                        record_id = (
                            f"R{len(record_catalog[canonical_name]) + 1}"
                        )

                    else:

                        record_id = selected_record

                    used_records.add(record_id)

                    record_catalog[
                        canonical_name
                    ].setdefault(
                        record_id,
                        record
                    )

                    normalized["properties"][
                        "Records"
                    ][record_id] = copy.deepcopy(
                        record
                    )

                    material_log["records"].append({
                        "original_index": index,
                        "aligned_record": record_id
                    })

                aligned[reviewer_id][
                    canonical_name
                ] = normalized

                alignment_log[
                    reviewer_id
                ].append(material_log)

                st.divider()

    return aligned, alignment_log


# =====================================
# Identify field-level disagreements
# =====================================

MISSING = object()


def values_equal(a, b):

    if a is MISSING or b is MISSING:

        return a is b

    return fingerprint(a) == fingerprint(b)


def display_review_value(value):

    if value is MISSING:

        return "[Missing Field or Record]"

    if isinstance(value, str):

        return value

    return json.dumps(
        value,
        indent=2,
        ensure_ascii=False
    )


def find_disagreements(aligned_data):

    conflicts = []

    def walk(values, path=()):

        all_values = list(
            values.values()
        )

        first = all_values[0]

        # All reviewers agree
        if all(
            values_equal(first, value)
            for value in all_values
        ):

            return

        # Recursively compare nested objects
        if all(
            isinstance(value, dict)
            for value in all_values
        ):

            keys = sorted(
                set().union(*[
                    set(value.keys())
                    for value in all_values
                ])
            )

            for key in keys:

                child_values = {
                    reviewer_id: value.get(
                        key, MISSING
                    )
                    for reviewer_id, value
                    in values.items()
                }

                walk(
                    child_values,
                    path + (key,)
                )

        else:

            conflicts.append({
                "path": path,
                "values": values
            })

    walk(aligned_data)

    return conflicts


# =====================================
# Merge expert reviews
# =====================================

def merge_reviews(
    aligned_data,
    decisions
):

    def walk(values, path=()):

        if path in decisions:

            selected = decisions[path]

            if selected is MISSING:
                return MISSING

            return copy.deepcopy(selected)

        all_values = list(
            values.values()
        )

        first = all_values[0]

        if all(
            values_equal(first, value)
            for value in all_values
        ):

            if first is MISSING:
                return MISSING

            return copy.deepcopy(first)

        if all(
            isinstance(value, dict)
            for value in all_values
        ):

            result = {}

            keys = dict.fromkeys(
                key
                for value in all_values
                for key in value
            )

            for key in keys:

                child_values = {
                    reviewer_id: value.get(
                        key, MISSING
                    )
                    for reviewer_id, value
                    in values.items()
                }

                merged = walk(
                    child_values,
                    path + (key,)
                )

                if merged is not MISSING:

                    result[key] = merged

            return result

        raise ValueError(
            "Unresolved disagreement: "
            + " / ".join(map(str, path))
        )

    merged = walk(aligned_data)

    return restore_paper(merged)


def reject_constant(value):

    raise ValueError(
        f"Invalid JSON constant: {value}"
    )


def parse_custom_value(text):

    if not text.strip():

        raise ValueError(
            "Enter a valid JSON value."
        )

    return json.loads(
        text,
        parse_constant=reject_constant
    )


# =====================================
# Field-level adjudication interface
# =====================================

def resolve_disagreements(
    aligned_data,
    alignment_log,
    snapshot_key
):

    conflicts = find_disagreements(
        aligned_data
    )

    decisions = {}

    decision_log = []

    alignment_key = short_hash([
        snapshot_key,
        alignment_log,
        aligned_data
    ])

    st.subheader(
        "Field-level Adjudication"
    )

    st.metric(
        "Total Disagreements",
        len(conflicts)
    )

    if not conflicts:

        st.success(
            "All aligned expert reviews agree."
        )

    for index, conflict in enumerate(conflicts):

        path = conflict["path"]

        values = conflict["values"]

        field_name = " / ".join(
            map(str, path)
        )

        widget_key = short_hash([
            alignment_key,
            path
        ])

        with st.expander(
            f"{index + 1}. {field_name}",
            expanded=False
        ):

            structural = any(
                isinstance(value, (dict, list))
                or value is MISSING
                for value in values.values()
            )

            if structural:

                st.warning(
                    "Structural disagreement. "
                    "Review the complete object "
                    "or missing record."
                )

            # -----------------------------
            # Display all expert values
            # -----------------------------

            for reviewer_id, value in values.items():

                st.markdown(
                    f"**{REVIEWERS.get(reviewer_id, reviewer_id)}**"
                )

                if isinstance(value, (dict, list)):

                    st.json(
                        value,
                        expanded=False
                    )

                else:

                    st.text(
                        display_review_value(value)
                    )

            # -----------------------------
            # Choose final value
            # -----------------------------

            options = [
                "pending",
                *[
                    f"reviewer:{reviewer_id}"
                    for reviewer_id in values
                ]
            ]

            if not structural:

                options.append("custom")

            def format_choice(option):

                if option == "pending":

                    return "Unresolved"

                if option == "custom":

                    return "Enter Custom Value"

                reviewer_id = option.split(
                    ":", 1
                )[1]

                name = REVIEWERS.get(
                    reviewer_id,
                    reviewer_id
                )

                if values[reviewer_id] is MISSING:

                    return (
                        f"Use {name}: "
                        "Remove / omit this item"
                    )

                return f"Use {name}"

            choice = st.selectbox(
                "Final Decision",
                options=options,
                format_func=format_choice,
                key=f"decision_{widget_key}"
            )

            if choice == "pending":

                continue

            if choice == "custom":

                custom_text = st.text_area(
                    "Custom JSON Value",
                    key=f"custom_{widget_key}",
                    height=80
                )

                try:

                    selected = parse_custom_value(
                        custom_text
                    )

                except ValueError as error:

                    st.warning(str(error))

                    continue

            else:

                reviewer_id = choice.split(
                    ":", 1
                )[1]

                selected = values[reviewer_id]

            # -----------------------------
            # Record decision rationale
            # -----------------------------

            reason = st.text_area(
                "Reason / Source Evidence",
                key=f"reason_{widget_key}",
                height=80
            )

            if (
                structural or choice == "custom"
            ) and not reason.strip():

                st.info(
                    "A reason is required for "
                    "structural or custom decisions."
                )

                continue

            decisions[path] = selected

            decision_log.append({
                "path": list(path),
                "decision": choice,
                "field_removed": selected is MISSING,
                "final_value": (
                    None
                    if selected is MISSING
                    else selected
                ),
                "reason": reason
            })

            st.success(
                "Decision recorded."
            )

    # -----------------------------
    # Resolution progress
    # -----------------------------

    total = len(conflicts)

    resolved = len(decisions)

    st.progress(
        resolved / total
        if total else 1.0
    )

    st.caption(
        f"{resolved} / {total} "
        "disagreements resolved."
    )

    if resolved != total:

        st.warning(
            "Resolve every disagreement "
            "before finalization."
        )

        return None, decision_log

    try:

        candidate = merge_reviews(
            aligned_data,
            decisions
        )

    except (ValueError, KeyError, TypeError) as error:

        st.error(
            f"Unable to merge reviews: {error}"
        )

        return None, decision_log

    return candidate, decision_log
