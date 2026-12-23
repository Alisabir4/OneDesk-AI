"""Streamlit feedback for workspace writes."""
import streamlit as st
from .storage import WorkspaceConflict, WorkspaceWriteError


def persist(workspace, state):
    try:
        workspace.save(state)
    except (WorkspaceConflict, WorkspaceWriteError) as error:
        message = ("The workspace changed elsewhere. Your changes were not saved. Review the latest records and try again."
                   if isinstance(error, WorkspaceConflict) else
                   "The workspace save could not be confirmed. Review the latest records before retrying.")
        st.session_state["workspace_notice"] = message
        st.session_state["reload_workspace_preferences"] = True
        st.rerun()
