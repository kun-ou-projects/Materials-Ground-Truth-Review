
import json
import streamlit as st

from field_options import get_field_options


def value_to_text(value):

    if isinstance(value, str):
        return value

    return json.dumps(
        value,
        ensure_ascii=False
    )


def format_option(value, mapping):

    label = mapping[value]

    if type(value) is int:
        return f"{value} — {label}"

    if value is None:
        return "Not Reported (null)"

    return label


def render_field_widget(
    path,
    value,
    widget_key
):

    field = str(path[-1]) if path else "Value"

    options = get_field_options(path)

    # =====================================
    # 1. Classification dropdown
    # =====================================

    if options is not None:

        candidates = list(options.keys())

        selected_index = next(
            (
                i for i, item in enumerate(candidates)
                if (
                    type(item) is type(value)
                    and item == value
                )
            ),
            None
        )

        labels = [
            format_option(item, options)
            for item in candidates
        ]

        # Preserve invalid legacy values until corrected
        if selected_index is None:

            candidates.insert(0, value)

            labels.insert(
                0,
                f"Invalid existing value: {value}"
            )

            selected_index = 0

        selected = st.selectbox(
            field,
            options=list(range(len(candidates))),
            index=selected_index,
            format_func=lambda i: labels[i],
            key=widget_key,
            label_visibility="collapsed"
        )

        return value_to_text(
            candidates[selected]
        )

    # =====================================
    # 2. Source text and long descriptions
    # =====================================

    if (
        field.endswith("Source_Text")
        or field in [
            "Other_Synthesis_Details",
            "Mechanism_Activation_Sequence",
            "Other_Specimen_Dimensions",
            "Characterization_Methods"
        ]
        or (
            isinstance(value, str)
            and len(value) > 150
        )
    ):

        return st.text_area(
            field,
            value=value_to_text(value),
            height=180,
            key=widget_key,
            label_visibility="collapsed"
        )

    # =====================================
    # 3. Array and object values
    # =====================================

    if isinstance(value, (dict, list)):

        return st.text_area(
            field,
            value=json.dumps(
                value,
                indent=2,
                ensure_ascii=False
            ),
            height=100,
            key=widget_key,
            label_visibility="collapsed"
        )

    # =====================================
    # 4. General input
    # =====================================

    return st.text_input(
        field,
        value=value_to_text(value),
        key=widget_key,
        label_visibility="collapsed"
    )
