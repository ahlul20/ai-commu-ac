# components/chat.py
import streamlit as st
import json
import re

from tools.question_generator import QuestionGenerator
from tools.answer_evaluator import AnswerEvaluator

def clean_ai_response(q_res):
    """
    Fungsi pembersih super robust yang memotong properti JSON rusak di bagian ekor
    tanpa bergantung pada keberadaan tanda tanya (?).
    """
    if isinstance(q_res, dict) and "question" in q_res:
        return q_res["question"], q_res
        
    text_res = str(q_res).strip().replace("```json", "").replace("```", "").strip()
    
    if '"question"' in text_res:
        try:
            start_idx = text_res.find('"question"') + 10
            start_quote = text_res.find('"', start_idx) + 1
            end_quote = text_res.find('",', start_quote)
            if end_quote == -1:
                end_quote = text_res.find('"', start_quote)
                
            if end_quote > start_quote:
                question_text = text_res[start_quote:end_quote].strip()
                if not question_text.endswith(('?', '.', '!')):
                    words = question_text.split()
                    if len(words) > 1:
                        question_text = " ".join(words[:-1]).strip()
                    if not question_text.endswith('?'):
                        question_text += " bagaimana strategi Anda menanganinya?"
                return question_text, {"question": question_text, "tips": "Jawab dengan detail."}
        except:
            pass

    question_text = text_res.replace("{", "").replace("}", "").replace('"question":', "").strip()
    question_text = question_text.split('",')[0].strip('"')
    return question_text, {"question": question_text, "tips": "Jawab dengan jujur."}

def render_chat_interface():
    st.title("Commu-ACE AI: From Practice to Offer")
    
    if not st.session_state.interview_started:
        st.info("Halo! Silakan isi data diri dan klik 'Mulai Simulasi Interview' di Sidebar untuk memulai percakapan.")
        return

    if "generator_obj" not in st.session_state:
        st.session_state.generator_obj = QuestionGenerator()
    if "evaluator_obj" not in st.session_state:
        st.session_state.evaluator_obj = AnswerEvaluator()

    for message in st.session_state.messages:
        with st.chat_message(message["role"]):
            st.markdown(message["content"])

    if len(st.session_state.messages) == 0:
        with st.spinner("AI sedang menyiapkan pertanyaan..."):
            try:
                raw_q_res = st.session_state.generator_obj.generate_question(
                    position=st.session_state.user_profile["position"],
                    experience_level=st.session_state.user_profile["experience_level"],
                    question_number=st.session_state.question_number
                )
                question_text, clean_dict = clean_ai_response(raw_q_res)
                st.session_state.current_question_dict = clean_dict
                
                st.session_state.messages.append({"role": "assistant", "content": question_text})
                
            except Exception as e:
                st.error(f"Gagal terhubung ke API Gemini: {str(e)}")
                return
                
        st.rerun()

    if len(st.session_state.messages) > 0:
        if user_input := st.chat_input("Ketik jawaban kamu di sini..."):
            with st.chat_message("user"):
                st.markdown(user_input)
            st.session_state.messages.append({"role": "user", "content": user_input})
            
            last_question = st.session_state.messages[-2]["content"]
            
            with st.spinner("HRD sedang menganalisis jawabanmu..."):
                q_type = st.session_state.current_question_dict.get("question_type", "general")
                eval_res = st.session_state.evaluator_obj.evaluate_answer(
                    question=last_question,
                    answer=user_input,
                    position=st.session_state.user_profile["position"],
                    experience_level=st.session_state.user_profile["experience_level"],
                    question_type=q_type
                )
                st.session_state.latest_evaluation = eval_res
                
                if "qa_history_tracker" not in st.session_state:
                    st.session_state.qa_history_tracker = []
                st.session_state.qa_history_tracker.append({
                    "question": last_question,
                    "answer": user_input,
                    "score": eval_res.get("overall_score", 0)
                })

            st.session_state.question_number += 1
            with st.chat_message("assistant"):
                with st.spinner("Menyusun pertanyaan berikutnya..."):
                    raw_next_q_res = st.session_state.generator_obj.generate_question(
                        position=st.session_state.user_profile["position"],
                        experience_level=st.session_state.user_profile["experience_level"],
                        question_number=st.session_state.question_number,
                        previous_qa=st.session_state.qa_history_tracker
                    )
                    next_question_text, next_clean_dict = clean_ai_response(raw_next_q_res)
                    st.session_state.current_question_dict = next_clean_dict
                    
                    st.markdown(f"**Pertanyaan {st.session_state.question_number}:** {next_question_text}")
                        
            st.session_state.messages.append({"role": "assistant", "content": next_question_text})
            st.rerun()