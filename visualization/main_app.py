
import streamlit as st

from auth import (
    require_login,
    show_account
)


st.set_page_config(
    page_title="Materials Ground Truth Review",
    page_icon="🔬",
    layout="wide",
    initial_sidebar_state="expanded"
)


user = require_login()


review_page = st.Page(
    "app.py",
    title="Expert Review",
    icon=":material/edit_document:",
    url_path="review"
)

second_pass_page = st.Page(
    "second_pass_app.py",
    title="Second-pass Review",
    icon=":material/fact_check:",
    url_path="second-pass"
)

admin_page = st.Page(
    "admin_app.py",
    title="Review Administration",
    icon=":material/settings:",
    url_path="administration"
)

evaluation_page = st.Page(
    "evaluation_app.py",
    title="Paper Evaluation",
    icon=":material/analytics:",
    url_path="evaluation"
)

dataset_evaluation_page = st.Page(
    "dataset_evaluation_app.py",
    title="Dataset Evaluation",
    icon=":material/monitoring:",
    url_path="dataset-evaluation"
)

exchange_page = st.Page(

    "exchange_app.py",

    title="Review Exchange",

    icon=":material/swap_horiz:",

    url_path="exchange"
)



if user["role"] == "admin":

    pages = {

        "Management": [
            admin_page
        ],

        "Annotation": [
            review_page,
            second_pass_page
        ],

        "Data Exchange": [
            exchange_page
        ],

        "Evaluation": [
            evaluation_page,
            dataset_evaluation_page
        ]
    }

else:

    pages = {

        "Annotation": [
            review_page,
            second_pass_page
        ],

        "Data Exchange": [
            exchange_page
        ],
        "Evaluation": [evaluation_page]
    }


navigation = st.navigation(pages)

show_account(user)

navigation.run()

