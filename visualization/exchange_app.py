
import io
import json
import zipfile

import streamlit as st

from auth import require_role

from reviewer_config import REVIEWERS

from review_exchange import (
    export_tasks,
    import_tasks,
    json_bytes
)


current_user = require_role(
    "admin",
    "expert"
)

st.title("Review Exchange")


def make_task_zip(package):

    buffer = io.BytesIO()

    with zipfile.ZipFile(
        buffer,
        mode="w",
        compression=zipfile.ZIP_DEFLATED
    ) as archive:

        archive.writestr(
            "tasks.json",
            json_bytes(package)
        )

    return buffer.getvalue()


def read_task_zip(uploaded):

    with zipfile.ZipFile(uploaded) as archive:

        info = archive.getinfo(
            "tasks.json"
        )

        if info.file_size > 500 * 1024 * 1024:

            raise ValueError(
                "Task package is too large."
            )

        return json.loads(
            archive.read("tasks.json")
        )


# =====================================
# Administrator: Export tasks
# =====================================

if current_user["role"] == "admin":

    st.header("Export Review Tasks")

    reviewer_id = st.selectbox(

        "Assigned Reviewer",

        list(REVIEWERS.keys()),

        format_func=lambda x: REVIEWERS[x],

        key="export_task_reviewer"
    )

    if st.button("Prepare Task Package"):

        try:

            package = export_tasks(
                reviewer_id
            )

            st.session_state[
                "task_package"
            ] = make_task_zip(package)

            st.session_state[
                "task_package_reviewer"
            ] = reviewer_id

            st.success(
                f"{len(package['papers'])} "
                f"papers prepared."
            )

        except Exception as error:

            st.session_state.pop(
                "task_package", None
            )

            st.error(str(error))


    if (
        "task_package" in st.session_state

        and st.session_state.get(
            "task_package_reviewer"
        ) == reviewer_id
    ):

        st.download_button(

            "Download Task Package",

            data=st.session_state[
                "task_package"
            ],

            file_name=(
                f"{reviewer_id}_tasks.zip"
            ),

            mime="application/zip"
        )


# =====================================
# Local users: Import tasks
# =====================================

if current_user.get("auth_mode") == "local":

    st.divider()

    st.header("Import Review Tasks")

    uploaded_tasks = st.file_uploader(

        "Select task package",

        type=["zip"],

        key="import_tasks_file"
    )

    if st.button(
        "Import Tasks",
        disabled=uploaded_tasks is None
    ):

        try:

            package = read_task_zip(
                uploaded_tasks
            )

            result = import_tasks(package)

            st.success(
                f"Imported: "
                f"{len(result['imported'])} papers"
            )

            st.json(result)

        except Exception as error:

            st.error(str(error))


# Sequential review transport: the second reviewer exports final results from
# Second-pass Review or Paper Evaluation. The administrator imports without adjudication.
if current_user["role"] == "admin":
    from final_exchange import import_final_package
    st.divider()
    st.header("Import Final Ground Truth / Evaluation")
    st.caption("Import the second reviewer's finalized package. This does not create an adjudication task.")
    uploaded_final = st.file_uploader("Final Ground Truth package", type=["json"], key="final_import")
    trusted = st.checkbox("I confirm that the package came from the authorized second reviewer.", key="final_trusted")
    if st.button("Import Final Results", disabled=uploaded_final is None or not trusted, type="primary"):
        try:
            outcome = import_final_package(uploaded_final.getvalue(), current_user)
            st.success(outcome)
        except Exception as exc:
            st.error(str(exc))
else:
    st.info("Export the first-pass handoff from Expert Review, and final Ground Truth from Second-pass Review. Export the package with evaluation from Paper Evaluation.")
