
import copy
import json
import streamlit as st

from datetime import datetime, timezone
from editor import field_id

from templates import (
    new_material,
    new_testing_record
)

def empty_template(value):
    """Create an empty template while preserving JSON structure."""

    if isinstance(value, dict):
        return {
            key: empty_template(item)
            for key, item in value.items()
        }

    if isinstance(value, list):
        return []

    if value is None:
        return None

    return "Not Reported"


def create_empty_material(template, material_name):
    """Create a material without copying experimental values."""

    material = empty_template(template)

    material["composition_processing"]["Material"] = material_name

    material["processing_route"] = {
        "Route": [],
        "Route_String": "Not Reported",
        "Issues": []
    }

    material["figure_check"] = []

    # Preserve one empty testing record as a template
    records = template.get(
        "properties", {}
    ).get("Records", [])

    if records:
        material["properties"]["Records"] = [
            empty_template(records[0])
        ]

    return material


def clear_status_prefix(statuses, prefix):
    """Remove review statuses under a given JSON path."""

    result = {}

    for key, value in statuses.items():

        path = json.loads(key)

        if path[:len(prefix)] != list(prefix):
            result[key] = value

    return result


def manage_data(collection, paper_id, review, reviewer):

    data = review["data"]
    statuses = review["field_statuses"]

    with st.sidebar.expander("Manage Data"):

        st.caption(
            "Save current field edits before managing records."
        )

        action = st.selectbox(
            "Action",
            [
                "Add Material Sample",
                "Duplicate Material",
                "Delete Material",
                "Add Testing Record",
                "Delete Testing Record"
            ]
        )

        target = st.selectbox(
            "Select Material",
            list(data.keys()),
            key=f"manage_target_{paper_id}"
        )

        new_name = None
        record_index = None

        records = data[target].get(
            "properties", {}
        ).get("Records", [])

        if action in [
            "Add Material Sample",
            "Duplicate Material"
        ]:

            new_name = st.text_input(
                "New Material Name"
            ).strip()

        if action in [
            "Add Testing Record",
            "Delete Testing Record"
        ]:

            st.write(
                f"Current testing records: {len(records)}"
            )

            if records:

                record_index = st.selectbox(
                    "Testing Record",
                    list(range(len(records))),
                    format_func=lambda x: f"Record {x + 1}"
                )

        confirmed = True

        if action.startswith("Delete"):

            st.warning(
                "This operation removes data "
                "from the working draft."
            )

            confirmed = st.checkbox(
                "Confirm deletion",
                key=f"delete_confirm_{paper_id}_{action}_{target}_{record_index}"
            )

        reason = st.text_area(
            "Reason / Notes",
            key=f"manage_reason_{paper_id}"
        )

        if not st.button(
            "Apply Change",
            disabled=not confirmed
        ):
            return

        if not reviewer.strip():
            st.error("Please enter reviewer name.")
            return

        new_data = copy.deepcopy(data)
        new_statuses = copy.deepcopy(statuses)

        history_entry = {
            "action": action,
            "reviewer": reviewer,
            "timestamp": datetime.now(timezone.utc),
            "material": target,
            "comments": reason
        }

        # -----------------------------
        # Add or duplicate material
        # -----------------------------

        if action in [
            "Add Material Sample",
            "Duplicate Material"
        ]:

            if not new_name:
                st.error("Material name is required.")
                return

            if new_name in new_data:
                st.error("Material already exists.")
                return

            if "\x00" in new_name:
                st.error("Invalid material name.")
                return

            if action == "Add Material Sample":

                new_data[new_name] = new_material(
                    new_name
                )

            else:

                new_data[new_name] = copy.deepcopy(
                    data[target]
                )

                new_data[new_name][
                    "composition_processing"
                ]["Material"] = new_name

                # Copied figure validation must be checked again
                new_data[new_name]["figure_check"] = []

            history_entry["new_material"] = new_name

        # -----------------------------
        # Delete material
        # -----------------------------

        elif action == "Delete Material":

            if len(new_data) <= 1:
                st.error(
                    "Cannot delete the last material."
                )
                return

            del new_data[target]

            new_statuses = clear_status_prefix(
                new_statuses,
                (target,)
            )

        # -----------------------------
        # Add testing record
        # -----------------------------

        elif action == "Add Testing Record":

            new_record = new_testing_record()

            new_data[target]["properties"][
                "Records"
            ].append(new_record)

            history_entry["record_index"] = len(records)

        # -----------------------------
        # Delete testing record
        # -----------------------------

        elif action == "Delete Testing Record":

            if record_index is None:
                st.error("No record available.")
                return

            del new_data[target]["properties"][
                "Records"
            ][record_index]

            # Reset record statuses because indices may shift
            new_statuses = clear_status_prefix(
                new_statuses,
                (target, "properties", "Records")
            )

            history_entry["record_index"] = record_index

        # -----------------------------
        # Save to MongoDB
        # -----------------------------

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
                    "updated_at": datetime.now(timezone.utc)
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
                "Version conflict. Reload saved data."
            )

            return

        review["data"] = new_data
        review["field_statuses"] = new_statuses
        review["revision"] += 1

        st.session_state["notice"] = (
            f"{action} completed successfully."
        )

        st.rerun()
