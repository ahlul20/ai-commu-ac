# tools/answer_evaluator.py

import google.generativeai as genai
import streamlit as st
import json
import time
import re
from typing import Dict, Optional, List, Tuple

class AnswerEvaluator:
    """
    Tool 2: AI Answer Evaluator untuk menilai jawaban interview.
    Mengevaluasi kualitas jawaban berdasarkan relevansi, struktur, dan kejelasan.
    Menghasilkan skor dan feedback yang mendetail.
    """
    
    def __init__(self):
        """Initialize Gemini Flash 2.5 dengan konfigurasi untuk evaluasi"""
        self._setup_api()
        self._init_model()
        self._init_config()
    
    def _setup_api(self):
        """Setup API key dari Streamlit secrets"""
        try:
            genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
            self.api_ready = True
        except Exception as e:
            self.api_ready = False
            self.api_error = str(e)
    
    def _init_model(self):
        """Inisialisasi model Gemini untuk evaluasi"""
        if not self.api_ready:
            return
        
        self.model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            generation_config={
                "temperature": 0.2,
                "top_p": 0.8,
                "top_k": 20,
                "max_output_tokens": 1536,
            }
        )
    
    def _init_config(self):
        """Inisialisasi konfigurasi retry dan validasi"""
        self.max_retries = 2
        self.retry_delay = 1.5
        
        self.criteria_weights = {
            "relevance": 0.30,
            "structure": 0.25,
            "depth": 0.25,
            "professionalism": 0.20
        }
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        Test koneksi ke Gemini API.
        
        Returns:
            Tuple[bool, str]: (status_koneksi, pesan)
        """
        if not self.api_ready:
            return False, f"API Key tidak ditemukan: {self.api_error}"
        
        try:
            response = self.model.generate_content("Test connection. Reply 'OK'.")
            if response.text:
                return True, "Gemini API connected successfully"
            return False, "Empty response from API"
        except Exception as e:
            return False, f"Connection failed: {str(e)}"
    
    def evaluate_answer(
        self,
        question: str,
        answer: str,
        position: str,
        experience_level: str,
        question_type: str = "general",
        cv_data: Optional[Dict] = None
    ) -> Dict:
        """
        Mengevaluasi jawaban interview kandidat.
        
        Parameters:
            question (str): Teks pertanyaan yang diajukan
            answer (str): Jawaban kandidat
            position (str): Posisi yang dilamar
            experience_level (str): Level pengalaman (intern/entry-level/mid-level/senior)
            question_type (str): Tipe pertanyaan ("technical" atau "behavioral")
            cv_data (Dict, optional): Data CV kandidat
        
        Returns:
            Dict: Format standar untuk integrasi dengan tools lain
                {
                    "overall_score": int (0-100),
                    "criteria_scores": {
                        "relevance": int,
                        "structure": int,
                        "depth": int,
                        "professionalism": int
                    },
                    "strengths": list,
                    "weaknesses": list,
                    "improvement_suggestions": list,
                    "sample_answer": str,
                    "feedback_summary": str,
                    "key_missing_points": list,
                    "metadata": {
                        "position": str,
                        "level": str,
                        "question_type": str,
                        "answer_length": int,
                        "evaluation_timestamp": str
                    }
                }
        """
        
        if not answer or len(answer.strip()) < 15:
            return self._get_empty_answer_feedback(question)
        
        evaluation_prompt = self._build_evaluation_prompt(
            question, answer, position, experience_level, question_type, cv_data
        )
        
        for attempt in range(self.max_retries):
            try:
                response = self.model.generate_content(evaluation_prompt)
                result = self._parse_evaluation_response(response.text)
                
                if self._is_valid_result(result):
                    result = self._normalize_result(result)
                    result["question"] = question
                    result["answer"] = answer
                    result["metadata"] = {
                        "position": position,
                        "level": experience_level,
                        "question_type": question_type,
                        "answer_length": len(answer.split()),
                        "evaluation_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                        "evaluation_method": "gemini_api"
                    }
                    return result
                
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay)
                    continue
                    
            except Exception as e:
                if attempt < self.max_retries - 1:
                    time.sleep(self.retry_delay * (attempt + 1))
                    continue
        
        return self._get_fallback_evaluation(question, answer, position, experience_level)
    
    def _build_evaluation_prompt(
        self,
        question: str,
        answer: str,
        position: str,
        level: str,
        question_type: str,
        cv_data: Optional[Dict]
    ) -> str:
        """Bangun prompt untuk evaluasi yang detail dan tegas"""
        
        level_desc = {
            "intern": "intern/magang (masih kuliah atau fresh graduate)",
            "entry-level": "entry-level (0-2 tahun pengalaman)",
            "mid-level": "mid-level (3-5 tahun pengalaman)",
            "senior": "senior (5+ tahun pengalaman)"
        }
        
        prompt = f"""
ANDA ADALAH HRD SENIOR YANG SEDANG MENILAI JAWABAN INTERVIEW.

Bersikap TEGAS, OBJEKTIF, dan KRITIS seperti HRD profesional sungguhan.
Jangan terlalu lunak. Tunjukkan standar penilaian yang tinggi dan profesional.

KONTEKS INTERVIEW:
- Posisi yang dilamar: {position}
- Level pengalaman: {level_desc.get(level, level)}
- Tipe Pertanyaan: {"Teknis (Technical)" if question_type == "technical" else "Behavioral/Situasional"}

PERTANYAAN YANG DIAJUKAN:
"{question}"

JAWABAN KANDIDAT:
"{answer}"

TUGAS EVALUASI:
Evaluasi jawaban di atas dengan KETAT menggunakan 4 kriteria berikut:

1. RELEVANSI (Bobot 30%):
   - Apakah jawaban sesuai dengan pertanyaan yang diajukan?
   - Apakah kandidat menjawab inti pertanyaan?
   - Apakah ada hubungan jelas dengan posisi yang dilamar?

2. STRUKTUR DAN KEJELASAN (Bobot 25%):
   - Apakah jawaban terstruktur dengan baik (pembuka, isi, penutup)?
   - Apakah mudah dipahami dan mengalir dengan logis?
   - Apakah penggunaan bahasa profesional dan jelas?

3. KEDALAMAN (Bobot 25%):
   - Seberapa detail dan mendalam jawaban yang diberikan?
   - Apakah ada contoh konkret atau data spesifik?
   - Apakah menunjukkan pemahaman yang mendalam tentang topik?

4. PROFESIONALISME (Bobot 20%):
   - Apakah tone dan gaya penyampaian profesional?
   - Apakah menunjukkan kepercayaan diri yang tepat?
   - Apakah sesuai dengan ekspektasi level {level}?

{"KRITERIA TAMBAHAN UNTUK PERTANYAAN TEKNIS:" if question_type == "technical" else "KRITERIA TAMBAHAN UNTUK PERTANYAAN BEHAVIORAL:"}
{"- Akurasi teknis dan ketepatan konsep" if question_type == "technical" else "- Kemampuan komunikasi dan interpersonal"}
{"- Problem-solving approach dan methodology" if question_type == "technical" else "- Emotional intelligence dan self-awareness"}
{"- Pengetahuan tools, frameworks, dan best practices" if question_type == "technical" else "- Leadership potential dan initiative"}
{"- Kemampuan menjelaskan konsep teknis dengan jelas" if question_type == "technical" else "- Cultural fit dan nilai-nilai profesional"}

FORMAT OUTPUT (WAJIB JSON, TANPA TEKS TAMBAHAN, TANPA MARKDOWN):
{{
    "overall_score": 75,
    "criteria_scores": {{
        "relevance": 80,
        "structure": 70,
        "depth": 75,
        "professionalism": 75
    }},
    "strengths": [
        "Kelebihan spesifik 1 (sertakan contoh atau kutipan dari jawaban)",
        "Kelebihan spesifik 2",
        "Kelebihan spesifik 3"
    ],
    "weaknesses": [
        "Kelemahan kritis 1 (tunjukkan bagian mana yang kurang)",
        "Kelemahan kritis 2",
        "Kelemahan kritis 3"
    ],
    "improvement_suggestions": [
        "Saran perbaikan 1 yang actionable dan spesifik",
        "Saran perbaikan 2 yang actionable dan spesifik",
        "Saran perbaikan 3 yang actionable dan spesifik"
    ],
    "sample_answer": "Contoh jawaban yang JAUH LEBIH BAIK (minimal 100 kata, gunakan framework STAR untuk behavioral, atau jelaskan langkah teknis dengan detail untuk technical)",
    "feedback_summary": "Ringkasan feedback yang TEGAS, BLUNT, dan TO THE POINT (2-3 kalimat, seperti HRD profesional sungguhan)",
    "key_missing_points": [
        "Poin penting yang tidak disebutkan kandidat 1",
        "Poin penting yang tidak disebutkan kandidat 2"
    ]
}}

ATURAN PENTING:
- overall_score HARUS logis dan merupakan rata-rata terbobot dari criteria_scores
- Skor 0-100, dengan standar:
  * 85-100: Sangat Baik (jawaban exceptional)
  * 70-84: Baik (jawaban solid dengan minor improvements)
  * 55-69: Cukup (jawaban acceptable tapi perlu banyak perbaikan)
  * 40-54: Kurang (jawaban di bawah standar)
  * 0-39: Sangat Kurang (jawaban tidak memadai)
- Feedback HARUS tegas, langsung, dan menunjukkan standar tinggi
- sample_answer HARUS benar-benar contoh jawaban superior yang realistis
- JANGAN ada teks tambahan selain JSON di atas
- PASTIKAN JSON valid (tidak ada trailing comma, gunakan double quotes)
"""
        
        return prompt
    
    def _parse_evaluation_response(self, response_text: str) -> Dict:
        """Parse response Gemini ke dictionary dengan robust error handling"""
        try:
            text = response_text.strip()
            
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            json_match = re.search(r'\{.*\}', text, re.DOTALL)
            if json_match:
                text = json_match.group(0)
            
            result = json.loads(text)
            return result
            
        except (json.JSONDecodeError, AttributeError, IndexError):
            return self._manual_extract(response_text)
    
    def _normalize_result(self, result: Dict) -> Dict:
        """Normalisasi dan lengkapi field yang mungkin hilang atau tidak valid"""
        
        default = {
            "overall_score": 50,
            "criteria_scores": {
                "relevance": 50,
                "structure": 50,
                "depth": 50,
                "professionalism": 50
            },
            "strengths": ["Mencoba menjawab pertanyaan yang diajukan"],
            "weaknesses": ["Jawaban perlu pengembangan lebih lanjut"],
            "improvement_suggestions": [
                "Berikan jawaban yang lebih detail dan terstruktur",
                "Gunakan contoh konkret dari pengalaman nyata",
                "Pastikan jawaban relevan dengan pertanyaan"
            ],
            "sample_answer": "Contoh jawaban tidak tersedia. Silakan evaluasi ulang.",
            "feedback_summary": "Jawaban perlu banyak perbaikan untuk memenuhi standar.",
            "key_missing_points": ["Detail spesifik dan contoh konkret"]
        }
        
        for key in default:
            if key in result:
                if isinstance(default[key], dict):
                    for sub_key in default[key]:
                        if sub_key in result[key]:
                            try:
                                default[key][sub_key] = int(result[key][sub_key])
                            except (ValueError, TypeError):
                                pass
                elif isinstance(default[key], list):
                    if result[key] and len(result[key]) > 0:
                        default[key] = result[key]
                else:
                    if key == "overall_score":
                        try:
                            default[key] = int(result[key])
                        except (ValueError, TypeError):
                            pass
                    elif result[key]:
                        default[key] = result[key]
        
        for criteria in default["criteria_scores"]:
            default["criteria_scores"][criteria] = max(0, min(100, default["criteria_scores"][criteria]))
        
        default["overall_score"] = max(0, min(100, default["overall_score"]))
        
        scores = default["criteria_scores"]
        calculated_score = (
            scores["relevance"] * self.criteria_weights["relevance"] +
            scores["structure"] * self.criteria_weights["structure"] +
            scores["depth"] * self.criteria_weights["depth"] +
            scores["professionalism"] * self.criteria_weights["professionalism"]
        )
        
        if abs(default["overall_score"] - calculated_score) > 20:
            default["overall_score"] = int(calculated_score)
        
        return default
    
    def _manual_extract(self, text: str) -> Dict:
        """Extract informasi evaluasi dari teks biasa (fallback terakhir)"""
        
        score_patterns = [
            r'(?:skor|score|nilai)[:\s]*(\d+)',
            r'(\d+)/100',
            r'overall_score[\":\s]*(\d+)'
        ]
        
        score = 50
        for pattern in score_patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                try:
                    score = int(match.group(1))
                    score = max(0, min(100, score))
                    break
                except ValueError:
                    pass
        
        strengths = []
        weaknesses = []
        sentences = re.split(r'[.!?]+', text)
        
        positive_keywords = ['baik', 'bagus', 'kuat', 'tepat', 'benar', 'good', 'strength', 'kelebihan']
        negative_keywords = ['kurang', 'lemah', 'perlu', 'harus', 'sebaiknya', 'weak', 'improve', 'kekurangan']
        
        for sentence in sentences:
            sentence_clean = sentence.strip()
            if len(sentence_clean) < 10:
                continue
            if any(kw in sentence_clean.lower() for kw in positive_keywords):
                strengths.append(sentence_clean[:200])
            elif any(kw in sentence_clean.lower() for kw in negative_keywords):
                weaknesses.append(sentence_clean[:200])
        
        return {
            "overall_score": score,
            "criteria_scores": {
                "relevance": score,
                "structure": score,
                "depth": score,
                "professionalism": score
            },
            "strengths": strengths[:3] if strengths else ["Ada usaha menjawab pertanyaan"],
            "weaknesses": weaknesses[:3] if weaknesses else ["Jawaban perlu diperbaiki"],
            "improvement_suggestions": [
                "Berikan jawaban yang lebih terstruktur",
                "Tambahkan detail dan contoh spesifik",
                "Pastikan jawaban relevan dengan pertanyaan"
            ],
            "sample_answer": "Contoh jawaban yang baik untuk pertanyaan ini adalah dengan memberikan jawaban terstruktur, menyebutkan pengalaman konkret, dan menjelaskan hasil yang dicapai secara spesifik.",
            "feedback_summary": text[:200] if text else "Evaluasi tidak dapat diproses sempurna.",
            "key_missing_points": ["Detail spesifik", "Contoh nyata"]
        }
    
    def _is_valid_result(self, result: Dict) -> bool:
        """Cek apakah hasil evaluasi memiliki field yang diperlukan"""
        required_keys = ["overall_score", "strengths", "weaknesses", "improvement_suggestions"]
        
        if not all(key in result for key in required_keys):
            return False
        
        if not isinstance(result["overall_score"], (int, float)):
            return False
        
        if not 0 <= result["overall_score"] <= 100:
            return False
        
        for key in ["strengths", "weaknesses", "improvement_suggestions"]:
            if not result.get(key) or len(result[key]) == 0:
                return False
        
        return True
    
    def _get_empty_answer_feedback(self, question: str) -> Dict:
        """Feedback untuk jawaban kosong atau terlalu pendek"""
        return {
            "overall_score": 0,
            "criteria_scores": {
                "relevance": 0,
                "structure": 0,
                "depth": 0,
                "professionalism": 0
            },
            "strengths": [],
            "weaknesses": ["Jawaban terlalu singkat atau kosong, tidak dapat dinilai"],
            "improvement_suggestions": [
                "Berikan jawaban minimal 3-4 kalimat yang lengkap",
                "Gunakan struktur yang jelas: pembuka, isi, penutup",
                "Sertakan contoh konkret dari pengalaman Anda"
            ],
            "sample_answer": "Silakan berikan jawaban terlebih dahulu untuk mendapatkan contoh jawaban yang baik.",
            "feedback_summary": "TIDAK DAPAT DINILAI: Jawaban kosong atau terlalu singkat. Berikan jawaban yang lengkap dan substansial untuk mendapatkan evaluasi yang bermakna.",
            "key_missing_points": ["Semua poin penting - jawaban tidak memadai"],
            "question": question,
            "answer": "",
            "metadata": {
                "position": "unknown",
                "level": "unknown",
                "question_type": "unknown",
                "answer_length": 0,
                "evaluation_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "evaluation_method": "empty_answer_handler"
            }
        }
    
    def _get_fallback_evaluation(
        self,
        question: str,
        answer: str,
        position: str,
        level: str
    ) -> Dict:
        """Evaluasi fallback sederhana jika API bermasalah"""
        
        word_count = len(answer.split())
        
        if word_count < 20:
            score = 30
            feedback = "Jawaban terlalu singkat dan kurang substansi. Kembangkan dengan detail dan contoh yang relevan."
        elif word_count < 50:
            score = 55
            feedback = "Jawaban cukup singkat. Perlu pengembangan lebih lanjut dengan contoh konkret dan penjelasan yang lebih mendalam."
        elif word_count < 100:
            score = 70
            feedback = "Jawaban lumayan lengkap. Pertahankan dan tambahkan contoh spesifik serta data pendukung."
        else:
            score = 80
            feedback = "Jawaban cukup lengkap dan detail. Pastikan tetap fokus, relevan, dan terstruktur dengan baik."
        
        return {
            "overall_score": score,
            "criteria_scores": {
                "relevance": score,
                "structure": score - 5,
                "depth": score,
                "professionalism": score - 5
            },
            "strengths": ["Memberikan jawaban untuk pertanyaan yang diajukan"],
            "weaknesses": ["Gunakan metode STAR untuk struktur yang lebih baik"],
            "improvement_suggestions": [
                "Struktur jawaban dengan framework: Situasi, Tugas, Aksi, Hasil",
                "Berikan angka atau data spesifik untuk mendukung jawaban",
                "Hubungkan jawaban dengan requirement posisi yang dilamar"
            ],
            "sample_answer": f"Untuk posisi {position} level {level}, jawaban yang baik mencakup pengalaman relevan, skills yang digunakan, tantangan yang dihadapi, dan hasil yang dicapai. Gunakan framework STAR untuk struktur yang jelas dan profesional.",
            "feedback_summary": feedback,
            "key_missing_points": ["Struktur STAR", "Data atau metrics spesifik", "Relevansi dengan posisi"],
            "question": question,
            "answer": answer,
            "metadata": {
                "position": position,
                "level": level,
                "question_type": "unknown",
                "answer_length": word_count,
                "evaluation_timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "evaluation_method": "fallback_heuristic"
            }
        }