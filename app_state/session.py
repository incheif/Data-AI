import streamlit as st
import pandas as pd

class AppSession:
    """
    Abstractions over the application session state to decouple UI components
    from direct key-value state store implementations.
    """
    @property
    def data(self) -> pd.DataFrame:
        return st.session_state.get('data')

    @data.setter
    def data(self, value: pd.DataFrame):
        st.session_state.data = value

    @property
    def summary(self) -> dict:
        return st.session_state.get('summary')

    @summary.setter
    def summary(self, value: dict):
        st.session_state.summary = value

    @property
    def profile(self) -> dict:
        return st.session_state.get('profile')

    @profile.setter
    def profile(self, value: dict):
        st.session_state.profile = value

    @property
    def eda_narrative(self) -> str:
        return st.session_state.get('eda_narrative')

    @eda_narrative.setter
    def eda_narrative(self, value: str):
        st.session_state.eda_narrative = value

    @property
    def trained_model(self):
        return st.session_state.get('trained_model')

    @trained_model.setter
    def trained_model(self, value):
        st.session_state.trained_model = value

    @property
    def ml_results(self) -> dict:
        return st.session_state.get('ml_results')

    @ml_results.setter
    def ml_results(self, value: dict):
        st.session_state.ml_results = value

    @property
    def task_type(self) -> str:
        return st.session_state.get('task_type')

    @task_type.setter
    def task_type(self, value: str):
        st.session_state.task_type = value

    @property
    def tracker(self):
        if 'tracker' not in st.session_state or st.session_state.tracker is None:
            from infrastructure.observability.tracker import ExecutionTracker
            st.session_state.tracker = ExecutionTracker()
        return st.session_state.tracker

    @property
    def dashboard(self):
        return st.session_state.get('dashboard')

    @dashboard.setter
    def dashboard(self, value):
        st.session_state.dashboard = value

    def initialize(self):
        """Ensures all session state variables exist."""
        if 'data' not in st.session_state:
            st.session_state.data = None
        if 'summary' not in st.session_state:
            st.session_state.summary = None
        if 'profile' not in st.session_state:
            st.session_state.profile = None
        if 'tracker' not in st.session_state:
            st.session_state.tracker = None
        if 'eda_narrative' not in st.session_state:
            st.session_state.eda_narrative = None
        if 'trained_model' not in st.session_state:
            st.session_state.trained_model = None
        if 'ml_results' not in st.session_state:
            st.session_state.ml_results = None
        if 'task_type' not in st.session_state:
            st.session_state.task_type = None
        if 'dashboard' not in st.session_state:
            st.session_state.dashboard = None

    def clear(self):
        """Clears current data session state."""
        st.session_state.data = None
        st.session_state.summary = None
        st.session_state.profile = None
        st.session_state.tracker = None
        st.session_state.eda_narrative = None
        st.session_state.trained_model = None
        st.session_state.ml_results = None
        st.session_state.task_type = None
        st.session_state.dashboard = None
