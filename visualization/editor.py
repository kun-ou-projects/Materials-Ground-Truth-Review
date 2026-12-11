
import json
import copy
import html
import pandas as pd
import streamlit as st
from smart_widgets import render_field_widget
from review_scope import scoped_rows

REVIEW_STATUSES = [
    "Pending",
    "Verified",
    "Corrected",
    "Uncertain"
]


def field_id(path):
    """Generate a unique key for a JSON field."""

    return json.dumps(
        list(path),
        ensure_ascii=False,
        separators=(",", ":")
    )


def get_groups(data, prefix):
    """Group fields by nested JSON structure."""

    groups = {}

    for row in scoped_rows(data, prefix):

        path = row["path"]

        if not path:
            group = "General"
        elif len(path) == 1:
            group = "General"
        else:
            group = " / ".join(
                map(str, path[:-1])
            )

        groups.setdefault(group, []).append(row)

    return groups


# A field can be inspected without being scientifically resolved.
COMPLETED_STATUSES = {"Verified", "Corrected", "Uncertain"}
RESOLVED_STATUSES = {"Verified", "Corrected"}

STATUS_COLORS = {
    "Uncertain": ("#fff3cd", "#754900", "#e5a000"),
    "Verified": ("#dcfce7", "#14532d", "#22a06b"),
    "Corrected": ("#dbeafe", "#1e40af", "#3b82f6"),
    "Pending": ("#f1f5f9", "#334155", "#94a3b8"),
}


def show_status_highlight(field_name, status):
    background, foreground, border = STATUS_COLORS.get(status, STATUS_COLORS["Pending"])
    st.markdown(
        f'<div style="padding:8px;border-radius:5px;border-left:4px solid {border};'
        f'background:{background};color:{foreground};overflow-wrap:anywhere;">'
        f'<strong>{html.escape(str(field_name))}</strong><br>'
        f'<small>{html.escape(str(status))}</small></div>',
        unsafe_allow_html=True
    )


def incomplete_fields(data, statuses, prefix=(), group=None, accepted_statuses=COMPLETED_STATUSES):
    rows = scoped_rows(data, prefix) if group is None else get_groups(data, prefix).get(group, [])
    return [
        {"Field": " / ".join(map(str, prefix + row["path"])),
         "Status": statuses.get(field_id(prefix + row["path"]), "Pending"),
         "Value": display_value(row["value"])}
        for row in rows
        if statuses.get(field_id(prefix + row["path"]), "Pending") not in accepted_statuses
    ]


def category_progress(data, statuses, prefix, group):
    rows = get_groups(data, prefix).get(group, [])
    return len(rows) - len(incomplete_fields(data, statuses, prefix, group)), len(rows)


def review_progress(data, statuses, prefix=()):

    rows = scoped_rows(data, prefix)

    total = len(rows)

    completed = sum(
        statuses.get(
            field_id(prefix + row["path"]),
            "Pending"
        ) in COMPLETED_STATUSES
        for row in rows
    )

    return completed, total



def flatten_json(data, path=()):
    """Recursively extract editable JSON fields."""

    rows = []

    if isinstance(data, dict) and data:
        for key, value in data.items():
            rows.extend(
                flatten_json(value, path + (key,))
            )

    elif isinstance(data, list) and data:
        for index, value in enumerate(data):
            rows.extend(
                flatten_json(value, path + (index,))
            )

    else:
        rows.append({
            "path": path,
            "field": " / ".join(map(str, path)),
            "value": data
        })

    return rows


def set_nested_value(data, path, value):
    """Update a nested JSON field."""

    if not path:
        return value

    current = data

    for key in path[:-1]:
        current = current[key]

    current[path[-1]] = value

    return data


def get_nested_value(data, path):
    """Read a nested JSON field."""

    try:
        for key in path:
            data = data[key]

        return data

    except (KeyError, IndexError, TypeError):
        return None


def display_value(value):
    if isinstance(value, str):
        return value

    return json.dumps(
        value,
        ensure_ascii=False
    )


def parse_value(value, previous):
    """Convert edited text to a JSON-compatible value."""

    if value == display_value(previous):
        return previous

    value = value.strip()

    if value == "":
        raise ValueError(
            "Use Not Reported, null, or an explicit value."
        )

    try:
        result = json.loads(value)

        # Reject NaN and Infinity
        json.dumps(result, allow_nan=False)

        return result

    except json.JSONDecodeError:
        return value




def edit_section(
    data,
    original,
    editor_key,
    hide_missing,
    statuses,
    prefix,
    group
):

    groups = get_groups(data, prefix)

    rows = groups.get(group, [])

    if hide_missing:

        rows = [
            row for row in rows
            if row["value"] != "Not Reported"
        ]

    if not rows:

        st.info("No fields to display.")

        return data, [], statuses

    updated = copy.deepcopy(data)
    updated_statuses = copy.deepcopy(statuses)

    changes = []

    # =====================================
    # 1. Table header
    # =====================================

    h1, h2, h3, h4 = st.columns(
        [2, 2, 3, 2]
    )

    h1.markdown("**Field**")
    h2.markdown("**Original**")
    h3.markdown("**Corrected**")
    h4.markdown("**Review Status**")

    st.divider()

    # =====================================
    # 2. Generate individual field widgets
    # =====================================

    for index, row in enumerate(rows):

        path = row["path"]

        full_path = prefix + path

        key = field_id(full_path)

        old_value = row["value"]

        original_value = get_nested_value(
            original,
            path
        )

        old_status = statuses.get(
            key,
            "Pending"
        )

        field_name = (
            str(path[-1])
            if path else "Value"
        )

        c1, c2, c3, c4 = st.columns(
            [2, 2, 3, 2]
        )

        # -----------------------------
        # Field name
        # -----------------------------

        with c1:

            show_status_highlight(field_name, old_status)

        # -----------------------------
        # Original LLM value
        # -----------------------------

        with c2:

            original_text = display_value(
                original_value
            )

            st.text(original_text)

        # -----------------------------
        # Smart editable widget
        # -----------------------------

        with c3:

            new_text = render_field_widget(
                path=full_path,
                value=old_value,
                widget_key=(
                    f"{editor_key}_value_{index}"
                )
            )

        # -----------------------------
        # Review status
        # -----------------------------

        with c4:

            status_index = (
                REVIEW_STATUSES.index(old_status)
                if old_status in REVIEW_STATUSES
                else 0
            )

            new_status = st.selectbox(
                "Review Status",
                REVIEW_STATUSES,
                index=status_index,
                key=(
                    f"{editor_key}_status_{index}"
                ),
                label_visibility="collapsed"
            )

        # =================================
        # 3. Parse and compare values
        # =================================

        new_value = parse_value(
            new_text,
            old_value
        )

        value_changed = (
            new_value != old_value
            or type(new_value) is not type(old_value)
        )

        # A previously approved value must be
        # reviewed again after modification.
        if (
            value_changed
            and new_status == old_status
        ):

            new_status = "Pending"

        if value_changed:

            updated = set_nested_value(
                updated,
                path,
                new_value
            )

        updated_statuses[key] = new_status

        if (
            value_changed
            or new_status != old_status
        ):

            changes.append({
                "path": list(full_path),
                "old_value": old_value,
                "new_value": new_value,
                "old_status": old_status,
                "new_status": new_status
            })

        st.divider()

    return (
        updated,
        changes,
        updated_statuses
    )



def bulk_review_category(
    data,
    original,
    statuses,
    prefix,
    group,
    hide_missing=False,
    reset=False,
    visible_data=None
):

    groups = get_groups(
        visible_data
        if visible_data is not None
        else data, prefix
    )

    rows = groups.get(group, [])

    updated_statuses = copy.deepcopy(statuses)

    changes = []

    for row in rows:

        path = row["path"]

        if (
            hide_missing
            and row["value"] == "Not Reported"
        ):
            continue

        value = get_nested_value(data, path)

        # Structural changes require a new review
        if isinstance(value, (dict, list)) and value:
            continue

        key = field_id(prefix + path)

        old_status = updated_statuses.get(
            key,
            "Pending"
        )

        original_value = get_nested_value(
            original,
            path
        )

        if reset:

            new_status = "Pending"

        elif old_status in COMPLETED_STATUSES:
            # A bulk confirmation must not erase an explicit Uncertain decision.
            continue

        elif (
            value != original_value
            or type(value) is not type(original_value)
        ):

            new_status = "Corrected"

        else:

            new_status = "Verified"

        updated_statuses[key] = new_status

        if new_status != old_status:

            changes.append({
                "path": list(prefix + path),
                "old_value": value,
                "new_value": value,
                "old_status": old_status,
                "new_status": new_status
            })

    return updated_statuses, changes

