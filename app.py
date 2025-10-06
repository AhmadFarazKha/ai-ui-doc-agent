import streamlit as st
from src.core.automation_agent import run_and_document_workflow
from src.utils.file_handler import create_directories_if_not_exist
from dotenv import load_dotenv
import time
import io
import requests
# No changes to app.py needed, the problem is dependency installation.

load_dotenv()

# --- Initial State Setup ---
if 'url_input' not in st.session_state:
    st.session_state.url_input = ""
if 'action_steps' not in st.session_state:
    # Default actions to demonstrate the flow on a conceptual page
    st.session_state.action_steps = [
        ('TYPE', '#username', 'testuser'), 
        ('TYPE', '#password', 'testpass'), 
        ('CLICK', '#login-button', ''),
        ('GOTO', 'https://example.com', '')
    ]
if 'is_processing' not in st.session_state:
    st.session_state.is_processing = False
if 'final_doc_bytes' not in st.session_state:
    st.session_state.final_doc_bytes = None

# --- Custom Action Handler (for dynamic input in the future) ---
def add_action():
    st.session_state.action_steps.append(('CLICK', '', ''))

# --- Page Configuration ---
st.set_page_config(
    page_title="Intelligent UI Doc Agent",
    page_icon="🤖📝",
    layout="centered",
    initial_sidebar_state="collapsed"
)

# --- Custom CSS (Minimal and Robust) ---
st.markdown(
    """
    <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700&display=swap" rel="stylesheet">
    <style>
    body { font-family: 'Montserrat', sans-serif; }
    .main { background-color: var(--background-color); color: var(--text-color); }
    h1 { color: var(--primary-color); text-align: center; font-weight: 700; margin-bottom: 0.5rem; font-size: 2.5rem; }
    h3 { color: var(--primary-color); font-weight: 600; margin-top: 2rem; padding-bottom: 0.5rem; border-bottom: 1px solid rgba(var(--primary-color-rgb), 0.3); }
    .stButton>button { background-color: var(--primary-color); color: white; border-radius: 8px; border: none; padding: 10px 20px; font-size: 1rem; font-weight: 600; cursor: pointer; margin-top: 1rem; }
    .stDownloadButton>button { margin-top: 1rem; padding: 10px 20px; }
    .stSpinner > div > div > div { color: var(--primary-color) !important; }

    /* Custom Input Styles */
    div[data-testid="stTextInput"], div[data-testid="stSelectbox"] {
        margin-bottom: 10px;
    }
    </style>
    """,
    unsafe_allow_html=True
)

# --- Main Logic and UI ---

st.title("🤖📝 Intelligent UI Test & Doc Agent")
st.markdown("<p style='text-align: center; color: var(--text-color); font-size: 1.1rem; margin-bottom: 2rem;'>Automates website actions, captures key steps, and generates AI-annotated MS Word documentation.</p>", unsafe_allow_html=True)

st.warning("⚠️ **LOCAL RUN WARNING:** This app uses browser automation (Playwright). It requires the Microsoft Visual C++ Build Tools installed on your system to install its core dependencies.", icon="🚨")

col_main_l, col_main_center, col_main_r = st.columns([1, 4, 1])

with col_main_center:
    with st.container(border=True):
        st.markdown("### 1. Configure Test Scenario")
        
        # URL Input
        st.text_input(
            "Starting Website URL:",
            value=st.session_state.url_input,
            placeholder="e.g., https://example.com",
            key="url_input"
        )
        
        st.markdown("---")
        st.markdown("#### Define Action Sequence (Action, Selector, Input Value)")
        st.markdown("_Example: Click a button: `CLICK`, `#btn-submit`, `` (empty value)_")
        
        # Editable List of Actions (simplified for demo)
        for i, action in enumerate(st.session_state.action_steps):
            cols = st.columns([2, 3, 4, 1])
            with cols[0]:
                action_type = st.selectbox(
                    "Type", ['CLICK', 'TYPE', 'GOTO'], action[0], key=f"type_{i}"
                )
            with cols[1]:
                target = st.text_input(
                    "Selector", action[1], placeholder="e.g., #username-input", key=f"target_{i}"
                )
            with cols[2]:
                value = st.text_input(
                    "Value/URL", action[2], placeholder="e.g., user@email.com / https://...", key=f"value_{i}"
                )
            
            # Update step logic
            st.session_state.action_steps[i] = (action_type, target, value)

    st.markdown("---")

    col_btn_run, col_btn_add = st.columns(2)
    with col_btn_run:
        if st.button("Run & Generate Word Report 🧪", use_container_width=True, key="btn_run_test"):
            if not st.session_state.url_input.startswith(('http://', 'https://')):
                st.error("Please enter a valid URL starting with http:// or https://.")
                st.stop()
            
            with st.spinner("Agent is automating browser actions and calling AI... (This will be slow!)"):
                try:
                    doc_bytes = run_and_document_workflow(
                        st.session_state.url_input,
                        st.session_state.action_steps,
                        'ui_documentation_report.docx'
                    )
                    st.session_state.final_doc_bytes = doc_bytes
                    st.success("Report generation complete! Document is ready.")

                except Exception as e:
                    st.error(f"FATAL ERROR during automation. Check your terminal for the detailed traceback. Issue: {e}")
            
    with col_btn_add:
        st.button("Add New Action Step +", on_click=add_action, use_container_width=True)

    if st.session_state.final_doc_bytes:
        st.markdown("---")
        st.download_button(
            label="Download MS Word Report (.docx) ⬇️",
            data=st.session_state.final_doc_bytes,
            file_name="UI_Documentation_Report.docx",
            mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            use_container_width=True,
            key="btn_download_doc"
        )


st.markdown("---")
st.info("Powered by Playwright, Google Gemini AI, and Python-docx.")
st.markdown("<p class='footer-text'>Developed with ❤️ in Mianwali, Punjab, Pakistan</p>", unsafe_allow_html=True)