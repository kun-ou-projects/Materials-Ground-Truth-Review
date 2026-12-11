
import streamlit as st

from reviewer_config import REVIEWERS

import os


def get_local_user():

    role = os.getenv(
        "LOCAL_ROLE",
        "expert"
    ).strip()

    reviewer_id = os.getenv(
        "LOCAL_REVIEWER_ID",
        ""
    ).strip()

    name = os.getenv(
        "LOCAL_USER_NAME",
        reviewer_id
    ).strip()

    if role not in ("admin", "expert"):

        st.error("Invalid local role.")

        st.stop()

    if reviewer_id not in REVIEWERS:

        st.error(
            "Invalid local reviewer ID."
        )

        st.stop()

    return {
        "account_id": reviewer_id,
        "email": f"local:{reviewer_id}",
        "name": name,
        "role": role,
        "reviewer_id": reviewer_id,
        "auth_mode": "local"
    }



def require_login():

    auth_mode = os.getenv(
        "AUTH_MODE",
        "google"
    ).strip().lower()

    if auth_mode == "local":

        return get_local_user()

    if auth_mode != "google":

        st.error("Invalid authentication mode.")

        st.stop()

    if not st.user.is_logged_in:

        st.title("Materials Ground Truth Review")

        st.caption(
            "Expert Annotation and Validation Platform"
        )

        st.info(
            "Please sign in with your authorized "
            "Google account."
        )

        if st.button(
            "Sign in with Google",
            type="primary"
        ):

            st.login()

        st.stop()

    email = str(
        st.user.get("email", "")
    ).strip().casefold()

    verified = st.user.get(
        "email_verified", False
    )

    if not email or verified is not True:

        st.error(
            "A verified email address is required."
        )

        if st.button("Sign out"):
            st.logout()

        st.stop()

    matches = []

    for account_id, account in st.secrets[
        "access"
    ].items():

        if str(
            account.get("email", "")
        ).strip().casefold() == email:

            matches.append((account_id, account))

    if len(matches) != 1:

        st.error(
            "Your account is not authorized "
            "to access this platform."
        )

        if st.button("Sign out"):
            st.logout()

        st.stop()

    account_id, account = matches[0]

    role = account.get("role")

    reviewer_id = account.get(
        "reviewer_id", ""
    )

    if role not in ("admin", "expert"):

        st.error("Invalid account role.")
        st.stop()

    if (
        role == "expert"
        and reviewer_id not in REVIEWERS
    ):

        st.error(
            "Reviewer configuration is invalid."
        )

        st.stop()

    return {
        "account_id": account_id,
        "email": email,
        "name": account.get("name", email),
        "role": role,
        "reviewer_id": reviewer_id
    }


def require_role(*allowed_roles):

    user = require_login()

    if user["role"] not in allowed_roles:

        st.error(
            "You do not have permission "
            "to access this page."
        )

        st.stop()

    return user



def show_account(user):

    with st.sidebar:

        st.divider()

        st.markdown(
            f"**{user['name']}**"
        )

        st.caption(
            f"Role: {user['role'].title()}"
        )

        if user.get("auth_mode") == "local":

            st.caption("Local Mode")

            st.caption(
                f"Reviewer ID: "
                f"{user['reviewer_id']}"
            )

            st.info(
                "Reviews are stored "
                "on this computer."
            )

        else:

            st.caption(user["email"])

            if st.button(
                "Sign Out",
                key="global_logout"
            ):

                st.session_state.clear()

                st.logout()
