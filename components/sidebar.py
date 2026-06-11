# components/sidebar.py
import streamlit as st

def render_sidebar():
    with st.sidebar:
        st.title("Commu-ACE AI")
        st.subheader("Pengaturan Profil")
    
        saved_name = st.session_state.user_profile.get("name", "")
        saved_position = st.session_state.user_profile.get("position", "")
        saved_level = st.session_state.user_profile.get("experience_level", "intern")
        
        name_input = st.text_input(
            "Nama Lengkap",
            value=saved_name,
            placeholder="Masukkan nama kamu..."
        )
        
        position_input = st.text_input(
            "Posisi yang Dilamar", 
            value=saved_position,
            placeholder="e.g., Data Scientist, Backend Engineer"
        )
        
        level_options = ["intern", "entry-level", "mid-level", "senior"]
        default_index = level_options.index(saved_level) if saved_level in level_options else 0
        
        level_input = st.selectbox(
            "Level Pengalaman",
            level_options,
            index=default_index,
            format_func=lambda x: x.upper()
        )
        
        st.file_uploader("Upload CV kamu (PDF)", type=["pdf"], key="input_cv")
        
        # Start Button
        if st.button("Mulai Simulasi Interview", type="primary"):
            if not position_input.strip():
                st.error("Mohon isi posisi yang dilamar terlebih dahulu!")
            else:
                st.session_state.user_profile["name"] = name_input
                st.session_state.user_profile["position"] = position_input
                st.session_state.user_profile["experience_level"] = level_input
                
                st.session_state.interview_started = True
                st.session_state.question_number = 1
                
                st.success("Sistem siap! AI sedang menyiapkan pertanyaan untukmu.")
                st.rerun()