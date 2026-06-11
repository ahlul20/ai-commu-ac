import io
import json
import logging
import os
from typing import Optional

import pdfplumber
import google.generativeai as genai

logger = logging.getLogger(__name__)


class CVParser:
    def __init__(self, api_key: Optional[str] = None):
        """Siapkan parser CV.

        Kalau bisa, berikan `api_key` langsung. Kalau tidak, parser akan
        cari key di `st.secrets` atau `GEMINI_API_KEY` di environment.
        """
        self.api_ready = False
        self.model = None

        key = api_key
        if not key:
            try:
                import streamlit as st
                key = st.secrets["GEMINI_API_KEY"]
            except Exception:
                key = os.environ.get("GEMINI_API_KEY")

        if not key:
            logger.info("No GEMINI_API_KEY provided; CV parsing with LLM disabled.")
            return

        try:
            genai.configure(api_key=key)
            self.model = genai.GenerativeModel(
                model_name="gemini-2.5-flash",
                generation_config={
                    "temperature": 0.2,
                    "top_p": 0.8,
                    "top_k": 20,
                    "max_output_tokens": 1024,
                },
            )
            self.api_ready = True
        except Exception as e:
            logger.exception("Failed to configure generative API: %s", e)
            self.api_ready = False

    def extract_text(self, pdf_file) -> str:
        """Ambil teks dari file PDF.

        `pdf_file` bisa berupa nama path, objek file, atau `bytes`.
        """
        text = ""
        try:
            if isinstance(pdf_file, (bytes, bytearray)):
                pdf_stream = io.BytesIO(pdf_file)
            else:
                pdf_stream = pdf_file

            with pdfplumber.open(pdf_stream) as pdf:
                for page in pdf.pages:
                    page_text = page.extract_text()
                    if page_text:
                        text += page_text + "\n"
            return text.strip()
        except Exception as e:
            logger.warning("[CVParser] Gagal membaca PDF: %s", e)
            logger.exception("Failed to extract text from PDF: %s", e)
            return ""

    def parse_to_dict(self, raw_text: str) -> dict:
        """Ubah teks CV mentah jadi data terstruktur.

        Kalau LLM tidak aktif atau parsing gagal, kembalikan data default.
        """
        fallback_dict = {
            "education": "Tidak diketahui",
            "skills": [],
            "experience_summary": "Tidak tersedia",
            "experience": "Tidak tersedia",
        }

        if not raw_text or not raw_text.strip():
            return fallback_dict

        if not self.api_ready:
            logger.info("LLM not configured; returning fallback for CV parse.")
            return fallback_dict

        prompt = f"""
        Tugas Anda adalah mengekstrak teks CV mentah menjadi format JSON yang rapi dan terstruktur.

        Format JSON yang WAJIB dipenuhi (gunakan double quotes, tanpa markdown, tanpa teks tambahan):
        {{
            "education": "Nama sekolah/universitas terakhir dan jurusan",
            "skills": ["daftar", "keahlian", "berupa", "list", "string"],
            "experience_summary": "Ringkasan singkat pengalaman kerja atau organisasi"
        }}

        TEKS CV MENTAH:
        {raw_text}
        """

        try:
            response = self.model.generate_content(prompt)
            text = getattr(response, "text", "") or ""
            text = text.strip()

            if "```json" in text:
                text = text.split("```json", 1)[1].split("```", 1)[0].strip()
            elif "```" in text:
                text = text.split("```", 1)[1].split("```", 1)[0].strip()

            if "{" in text and "}" in text:
                start = text.index("{")
                end = text.rindex("}") + 1
                text = text[start:end]

            parsed = json.loads(text)
            if not isinstance(parsed, dict):
                return fallback_dict

            skills = parsed.get("skills", fallback_dict["skills"])
            if isinstance(skills, str):
                skills = [s.strip() for s in skills.split(",") if s.strip()]

            parsed_result = {
                "education": parsed.get("education", fallback_dict["education"]),
                "skills": skills,
                "experience_summary": parsed.get(
                    "experience_summary",
                    parsed.get("experience", fallback_dict["experience_summary"]),
                ),
            }
            parsed_result["experience"] = parsed_result["experience_summary"]
            return parsed_result

        except Exception as e:
            logger.exception("Failed to parse CV to dict: %s", e)
            return fallback_dict