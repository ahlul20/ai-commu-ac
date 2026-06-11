# app.py

import streamlit as st

# =========================
# PAGE CONFIG
# =========================

st.set_page_config(
    page_title="AI Interview Simulator",
    layout="wide"
)

# =========================
# DEBUG DATABASE
# =========================

try:
    from utils.db import DatabaseManager

    db = DatabaseManager()

    st.sidebar.success("✅ Database Connected")

except Exception as e:

    st.error(f"❌ Database Error: {e}")

# =========================
# CACHE PROFILE
# =========================

@st.cache_data(ttl=3600)
def get_cached_profile():
    return {
        "name": "",
        "position": "",
        "experience_level": "intern"
    }

# =========================
# SESSION STATE
# =========================

if "saved_profile" not in st.session_state:
    st.session_state.saved_profile = get_cached_profile()

if "messages" not in st.session_state:
    st.session_state.messages = []

if "user_profile" not in st.session_state:
    st.session_state.user_profile = (
        st.session_state.saved_profile.copy()
    )

if "interview_started" not in st.session_state:
    st.session_state.interview_started = False

if "question_number" not in st.session_state:
    st.session_state.question_number = 1

if "latest_evaluation" not in st.session_state:
    st.session_state.latest_evaluation = None

if "current_question_dict" not in st.session_state:
    st.session_state.current_question_dict = {}

if "input_name" not in st.session_state:
    st.session_state.input_name = ""

if "input_position" not in st.session_state:
    st.session_state.input_position = ""

if "input_level" not in st.session_state:
    st.session_state.input_level = "intern"

# =========================
# IMPORT COMPONENTS
# =========================

try:

    from components.sidebar import render_sidebar
    from components.chat import render_chat_interface
    from components.dashboard import show_dashboard

except Exception as e:

    st.error(f"Import Error: {e}")
    st.stop()

# =========================
# SIDEBAR
# =========================

try:

    render_sidebar()

except Exception as e:

    st.error(f"Sidebar Error: {e}")
    st.stop()

# =========================
# MAIN LAYOUT
# =========================

col_chat, col_dashboard = st.columns([5, 3])

# =========================
# CHAT AREA
# =========================

with col_chat:

    try:

        render_chat_interface()

    except Exception as e:

        st.error(f"Chat Error: {e}")

# =========================
# DASHBOARD AREA
# =========================

with col_dashboard:

    try:

        if st.session_state.latest_evaluation:

            show_dashboard(
                st.session_state.latest_evaluation
            )

            with st.expander(
                "🔍 Raw Evaluation Data"
            ):
                st.json(
                    st.session_state.latest_evaluation
                )

        else:

            st.header(
                "📊 Interview Dashboard"
            )

            st.info(
                """
                Belum ada evaluasi.

                Cara menggunakan:
                1. Isi profil di sidebar.
                2. Mulai interview.
                3. Jawab pertanyaan AI.
                4. Dashboard akan otomatis menampilkan hasil evaluasi.
                """
            )

    except Exception as e:

        st.error(f"Dashboard Error: {e}")

# =========================
# DEBUG INFO
# =========================

with st.expander("🛠 Debug Session"):

    st.write(
        "Interview Started:",
        st.session_state.interview_started
    )

    st.write(
        "Question Number:",
        st.session_state.question_number
    )

    st.write(
        "Latest Evaluation Exists:",
        st.session_state.latest_evaluation is not None
    )