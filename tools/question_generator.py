# tools/question_generator.py

import google.generativeai as genai
import streamlit as st
import json
import time
from typing import Dict, List, Optional, Tuple

class QuestionGenerator:
    """
    Tool 1: AI Question Generator untuk simulasi interview.
    Menghasilkan pertanyaan berdasarkan posisi, level, dan konten CV pengguna.
    """
    
    def __init__(self):
        """Initialize Gemini Flash 2.5 dengan konfigurasi optimal"""
        self._setup_api()
        self._init_model()
        self._init_state()
    
    def _setup_api(self):
        """Setup API key dari Streamlit secrets"""
        try:
            genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
            self.api_ready = True
        except Exception as e:
            self.api_ready = False
            self.api_error = str(e)
    
    def _init_model(self):
        """Inisialisasi model Gemini"""
        if not self.api_ready:
            return
        
        self.model = genai.GenerativeModel(
            model_name="gemini-2.5-flash",
            generation_config={
                "temperature": 0.8,
                "top_p": 0.95,
                "top_k": 40,
                "max_output_tokens": 1024,
            }
        )
        
        self.max_context_tokens = 4000
        self.estimated_tokens_per_char = 0.25
    
    def _init_state(self):
        """Inisialisasi state variables"""
        self.conversation_history = []
        self.total_tokens_used = 0
        
        self.technical_positions = [
            "software engineer", "developer", "programmer", "data scientist",
            "data analyst", "data engineer", "machine learning", "ai engineer",
            "devops", "backend", "frontend", "fullstack", "web developer",
            "mobile developer", "system administrator", "network engineer",
            "security engineer", "cloud engineer", "database administrator",
            "qa engineer", "test engineer", "it support", "technical support",
            "cybersecurity", "blockchain", "embedded", "firmware", "game developer"
        ]
    
    def test_connection(self) -> Tuple[bool, str]:
        """
        Test koneksi ke Gemini API.
        Dipanggil saat startup aplikasi untuk memastikan API siap.
        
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
    
    def generate_question(
        self,
        position: str,
        experience_level: str,
        question_number: int = 1,
        previous_qa: Optional[List[Dict]] = None,
        cv_data: Optional[Dict] = None,
        mode: str = "practice"
    ) -> Dict:
        """
        Menghasilkan pertanyaan interview berdasarkan konteks.
        
        Parameters:
            position (str): Posisi yang dilamar (contoh: "Data Scientist")
            experience_level (str): Level pengalaman (intern/entry-level/mid-level/senior)
            question_number (int): Nomor urut pertanyaan
            previous_qa (List[Dict], optional): List QA sebelumnya
                Format: [{"question": "...", "answer": "...", "score": 75}, ...]
            cv_data (Dict, optional): Data CV terstruktur
                Format: {"education": "...", "skills": [...], "experience": "..."}
            mode (str): Mode interview ("practice" atau "mock")
        
        Returns:
            Dict: Format standar untuk integrasi dengan tools lain
                {
                    "question": str,
                    "question_type": str,
                    "difficulty": str,
                    "expected_topics": list,
                    "tips": str,
                    "metadata": {
                        "position": str,
                        "level": str,
                        "question_number": int,
                        "question_type": str,
                        "mode": str,
                        "timestamp": str,
                        "tokens_used": int
                    }
                }
        """
        
        if not self.api_ready:
            return self._get_error_response(position, question_number)
        
        question_type = self._detect_question_type(position)
        system_prompt = self._build_system_prompt(
            position, experience_level, question_type, mode, cv_data
        )
        context_prompt = self._build_context_prompt(previous_qa, question_number)
        
        full_prompt = system_prompt + context_prompt
        if not self._check_token_budget(full_prompt):
            self._trim_conversation_history()
            context_prompt = self._build_context_prompt(
                previous_qa[-2:] if previous_qa else None, 
                question_number
            )
        
        generation_prompt = self._create_generation_prompt(
            system_prompt, context_prompt, position, experience_level, 
            question_type, question_number, cv_data
        )
        
        try:
            response = self.model.generate_content(generation_prompt)
            self._update_token_count(generation_prompt, response.text)
            result = self._parse_response(response.text)
            
            result["metadata"] = {
                "position": position,
                "level": experience_level,
                "question_number": question_number,
                "question_type": question_type,
                "mode": mode,
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "tokens_used": self.total_tokens_used
            }
            
            self._add_to_history(result["question"], question_type)
            return result
            
        except Exception as e:
            return self._get_fallback_response(position, question_type, question_number)
    
    def reset_conversation(self):
        """Reset history percakapan untuk sesi baru"""
        self.conversation_history = []
        self.total_tokens_used = 0
    
    def _detect_question_type(self, position: str) -> str:
        """Deteksi otomatis tipe pertanyaan berdasarkan posisi"""
        position_lower = position.lower()
        
        for tech_pos in self.technical_positions:
            if tech_pos in position_lower:
                return "technical"
        
        return "behavioral"
    
    def _build_system_prompt(
        self,
        position: str,
        level: str,
        question_type: str,
        mode: str,
        cv_data: Optional[Dict]
    ) -> str:
        """Bangun system prompt dengan persona HRD profesional"""
        
        level_desc = {
            "intern": "masih kuliah atau fresh graduate tanpa pengalaman kerja",
            "entry-level": "fresh graduate atau pengalaman kerja 0-2 tahun",
            "mid-level": "pengalaman kerja 3-5 tahun di bidang terkait",
            "senior": "pengalaman kerja 5+ tahun dengan keahlian mendalam"
        }
        
        prompt = f"""
ANDA ADALAH HRD PROFESIONAL DAN INTERVIEWER SENIOR.

Anda sedang melakukan interview untuk posisi:
- Jabatan: {position}
- Level: {level} ({level_desc.get(level, 'pengalaman standar')})
- Mode: {"Latihan (Practice Mode)" if mode == "practice" else "Simulasi Interview Resmi (Mock Mode)"}

Karakter Anda sebagai interviewer:
- Profesional, objektif, dan komunikatif
- Menggali kompetensi kandidat secara mendalam
- Mengajukan pertanyaan yang relevan, menantang, dan berbobot
- Menyesuaikan tingkat kesulitan dengan level pengalaman kandidat
"""
        
        if question_type == "technical":
            prompt += """
FOKUS PERTANYAAN TEKNIS:
1. Hard skills dan technical knowledge sesuai posisi
2. Problem-solving dan analytical thinking
3. Pengalaman praktis dengan tools, frameworks, dan teknologi
4. Best practices, coding standards, dan metodologi
5. Case study atau skenario teknis dunia nyata

Contoh area pertanyaan:
- Technical implementation dan architecture decisions
- Debugging dan troubleshooting experience
- Performance optimization dan scalability
- Code review dan quality assurance
- System design dan trade-offs
"""
        else:
            prompt += """
FOKUS PERTANYAAN BEHAVIORAL DAN SITUASIONAL:
1. Soft skills: komunikasi, teamwork, leadership
2. Penanganan konflik dan resolusi masalah
3. Motivasi karir dan professional development
4. Adaptabilitas dan continuous learning
5. Pengalaman bekerja dalam tim dan kolaborasi

Gunakan framework STAR (Situation, Task, Action, Result)

Contoh area pertanyaan:
- Pengalaman memimpin tim atau proyek
- Menghadapi deadline ketat atau prioritas berubah
- Menangani feedback negatif atau kritik
- Berkolaborasi dengan tim yang beragam
- Mengambil inisiatif dan inovasi
"""
        
        if cv_data:
            skills_text = ', '.join(cv_data.get('skills', []))[:200] if cv_data.get('skills') else 'Tidak tersedia'
            experience_text = cv_data.get('experience_summary', cv_data.get('experience', 'Tidak tersedia'))[:300]
            
            prompt += f"""
KONTEKS CV KANDIDAT:
- Pendidikan: {cv_data.get('education', 'Tidak tersedia')}
- Skills: {skills_text}
- Pengalaman: {experience_text}

Gunakan informasi CV untuk membuat pertanyaan yang PERSONAL dan RELEVAN dengan background kandidat.
"""
        
        return prompt
    
    def _build_context_prompt(
        self,
        previous_qa: Optional[List[Dict]],
        question_number: int
    ) -> str:
        """Bangun konteks dari pertanyaan dan jawaban sebelumnya"""
        if not previous_qa or question_number == 1:
            return "\nIni adalah pertanyaan PERTAMA dalam sesi interview. Fokus pada pembukaan dan membangun rapport dengan kandidat."
        
        recent_qa = previous_qa[-3:]
        
        context = "\nKONTEKS DARI PERTANYAAN SEBELUMNYA:\n"
        for i, qa in enumerate(recent_qa, 1):
            context += f"""
Pertanyaan sebelumnya: {qa.get('question', '')[:150]}
Jawaban singkat kandidat: {qa.get('answer', '')[:100]}...
Skor sebelumnya: {qa.get('score', 'N/A')}/100
"""
        
        scores = [qa.get('score', 0) for qa in recent_qa if qa.get('score') is not None]
        if scores:
            avg_score = sum(scores) / len(scores)
            
            if avg_score >= 75:
                context += f"\nKandidat berperforma BAIK (rata-rata skor: {avg_score:.0f}). Tingkatkan sedikit kesulitan pertanyaan ke-{question_number}."
            elif avg_score >= 50:
                context += f"\nKandidat berperforma CUKUP (rata-rata skor: {avg_score:.0f}). Pertahankan level kesulitan untuk pertanyaan ke-{question_number}."
            else:
                context += f"\nKandidat perlu BIMBINGAN (rata-rata skor: {avg_score:.0f}). Berikan pertanyaan yang membangun kepercayaan diri untuk pertanyaan ke-{question_number}."
        
        return context
    
    def _create_generation_prompt(
        self,
        system_prompt: str,
        context_prompt: str,
        position: str,
        level: str,
        question_type: str,
        question_number: int,
        cv_data: Optional[Dict]
    ) -> str:
        """Gabungkan semua prompt untuk dikirim ke Gemini"""
        
        prompt = f"""
{system_prompt}

{context_prompt}

===========================
INSTRUKSI GENERASI PERTANYAAN:
===========================

Buatlah 1 (SATU) pertanyaan interview untuk kandidat posisi {position} level {level}.

KETENTUAN PERTANYAAN:
- Nomor pertanyaan: {question_number}
- Tipe: {question_type}
- Spesifik untuk posisi {position}
- Sesuai untuk level {level}
- {"Bersifat TEKNIS: menguji hard skills, problem-solving, dan technical knowledge" if question_type == "technical" else "Bersifat BEHAVIORAL/SITUASIONAL: menggali soft skills, pengalaman, dan sikap kerja"}
- Open-ended (tidak bisa dijawab dengan ya/tidak)
- Menantang tapi realistis
- {"Personalisasi berdasarkan CV kandidat" if cv_data else "Gunakan skenario umum yang relevan dengan posisi"}
- Pertanyaan harus jelas, ringkas (1-3 kalimat), dan langsung ke inti

FORMAT OUTPUT (WAJIB JSON, TANPA TEKS LAIN, TANPA MARKDOWN):
{{
    "question": "Teks pertanyaan lengkap (1-3 kalimat)",
    "question_type": "{question_type}",
    "difficulty": "easy/medium/hard",
    "expected_topics": ["topik yang diharapkan muncul dalam jawaban 1", "topik 2"],
    "tips": "1 tips singkat untuk membantu kandidat menjawab (1 kalimat)"
}}

PENTING:
- HANYA berikan JSON di atas, tidak boleh ada teks tambahan
- Pastikan JSON valid (gunakan double quotes)
- Tidak boleh ada trailing comma
- question_type HARUS "{question_type}"
"""
        
        return prompt
    
    def _check_token_budget(self, prompt: str) -> bool:
        """Cek apakah prompt masih dalam budget token"""
        estimated_tokens = int(len(prompt) * self.estimated_tokens_per_char)
        return (self.total_tokens_used + estimated_tokens) < self.max_context_tokens
    
    def _update_token_count(self, prompt: str, response: str):
        """Update counter token yang sudah terpakai"""
        prompt_tokens = int(len(prompt) * self.estimated_tokens_per_char)
        response_tokens = int(len(response) * self.estimated_tokens_per_char)
        self.total_tokens_used += (prompt_tokens + response_tokens)
    
    def _trim_conversation_history(self):
        """Potong history jika terlalu panjang"""
        while self.total_tokens_used > self.max_context_tokens and len(self.conversation_history) > 2:
            removed = self.conversation_history.pop(1)
            self.total_tokens_used -= int(len(str(removed)) * self.estimated_tokens_per_char)
    
    def _add_to_history(self, question: str, question_type: str):
        """Tambahkan pertanyaan ke conversation history"""
        self.conversation_history.append({
            "role": "assistant",
            "content": question,
            "type": question_type,
            "timestamp": time.time()
        })
    
    def _parse_response(self, response_text: str) -> Dict:
        """Parse response Gemini ke dictionary dengan multiple fallback"""
        try:
            text = response_text.strip()
            
            if "```json" in text:
                text = text.split("```json")[1].split("```")[0].strip()
            elif "```" in text:
                text = text.split("```")[1].split("```")[0].strip()
            
            result = json.loads(text)
            
            required = {
                "question": "Pertanyaan tidak dapat digenerate.",
                "question_type": "general",
                "difficulty": "medium",
                "expected_topics": ["general knowledge"],
                "tips": "Jawab dengan jujur dan terstruktur"
            }
            
            for key in required:
                if key not in result:
                    result[key] = required[key]
            
            return result
            
        except (json.JSONDecodeError, IndexError):
            return {
                "question": response_text[:500] if response_text else "Pertanyaan tidak tersedia",
                "question_type": "general",
                "difficulty": "medium",
                "expected_topics": ["general"],
                "tips": "Jawab dengan percaya diri dan berikan contoh konkret"
            }
    
    def _get_fallback_response(
        self,
        position: str,
        question_type: str,
        question_number: int
    ) -> Dict:
        """Fallback questions jika API error"""
        
        fallback_questions = {
            "technical": [
                {
                    "question": f"Ceritakan tentang proyek teknis paling menantang yang pernah Anda kerjakan. Apa peran Anda, teknologi yang digunakan, dan hasil yang dicapai?",
                    "question_type": "technical",
                    "difficulty": "medium",
                    "expected_topics": ["project experience", "technical skills", "problem-solving"],
                    "tips": "Gunakan metode STAR dan sebutkan metrics keberhasilan spesifik"
                },
                {
                    "question": "Bagaimana Anda memastikan kualitas kode atau pekerjaan teknis Anda? Tools atau praktik apa yang Anda gunakan?",
                    "question_type": "technical",
                    "difficulty": "medium",
                    "expected_topics": ["code quality", "best practices", "testing"],
                    "tips": "Sebutkan tools spesifik dan berikan contoh implementasi"
                },
                {
                    "question": "Jelaskan bagaimana Anda belajar teknologi atau skill teknis baru. Berikan contoh terbaru dan bagaimana Anda mengaplikasikannya.",
                    "question_type": "technical",
                    "difficulty": "easy",
                    "expected_topics": ["learning ability", "adaptability", "self-improvement"],
                    "tips": "Ceritakan learning journey Anda secara konkret"
                },
                {
                    "question": f"Bagaimana Anda menangani situasi ketika requirements proyek berubah di tengah jalan? Berikan contoh nyata.",
                    "question_type": "technical",
                    "difficulty": "hard",
                    "expected_topics": ["adaptability", "project management", "communication"],
                    "tips": "Tekankan pada proses adaptasi dan hasil akhir"
                }
            ],
            "behavioral": [
                {
                    "question": "Ceritakan tentang diri Anda secara profesional dan mengapa Anda tertarik dengan posisi ini.",
                    "question_type": "behavioral",
                    "difficulty": "easy",
                    "expected_topics": ["self-introduction", "motivation", "career goals"],
                    "tips": "Fokus pada skills dan pengalaman yang relevan dengan posisi"
                },
                {
                    "question": "Deskripsikan situasi di mana Anda harus bekerja dengan rekan yang sulit. Bagaimana Anda menanganinya?",
                    "question_type": "behavioral",
                    "difficulty": "medium",
                    "expected_topics": ["conflict resolution", "teamwork", "communication"],
                    "tips": "Tekankan pada resolusi dan hasil positif dari situasi tersebut"
                },
                {
                    "question": "Bagaimana Anda mengelola waktu ketika menghadapi banyak deadline sekaligus?",
                    "question_type": "behavioral",
                    "difficulty": "medium",
                    "expected_topics": ["time management", "prioritization", "organizational skills"],
                    "tips": "Berikan contoh konkret dengan hasil yang terukur"
                },
                {
                    "question": "Apa kelemahan terbesar Anda dan bagaimana Anda mengatasinya?",
                    "question_type": "behavioral",
                    "difficulty": "medium",
                    "expected_topics": ["self-awareness", "self-improvement", "honesty"],
                    "tips": "Jujur tapi tunjukkan langkah konkret yang sudah dilakukan untuk memperbaiki"
                }
            ]
        }
        
        questions = fallback_questions.get(question_type, fallback_questions["behavioral"])
        selected = questions[(question_number - 1) % len(questions)].copy()
        
        selected["metadata"] = {
            "position": position,
            "level": "unknown",
            "question_number": question_number,
            "question_type": question_type,
            "mode": "fallback",
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
            "tokens_used": 0,
            "note": "Fallback question - API unavailable"
        }
        
        return selected
    
    def _get_error_response(self, position: str, question_number: int) -> Dict:
        """Response ketika API tidak siap"""
        return {
            "question": f"Ceritakan tentang pengalaman Anda yang paling relevan dengan posisi {position}.",
            "question_type": "general",
            "difficulty": "medium",
            "expected_topics": ["experience", "skills", "achievements"],
            "tips": "Fokus pada pengalaman yang paling relevan dengan posisi yang dilamar",
            "metadata": {
                "position": position,
                "level": "unknown",
                "question_number": question_number,
                "question_type": "general",
                "mode": "error",
                "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
                "tokens_used": 0,
                "error": "API not configured"
            }
        }