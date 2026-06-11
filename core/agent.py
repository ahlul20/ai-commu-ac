import logging
import time
from typing import Any, Dict, List, Optional

from tools.answer_evaluator import AnswerEvaluator
from tools.cv_parser import CVParser
from tools.question_generator import QuestionGenerator
from utils.db import DatabaseManager

logger = logging.getLogger(__name__)


class InterviewAgent:
    """Pengelola utama untuk sesi interview."""

    def __init__(self, db_path: Optional[str] = None):
        self.question_generator = QuestionGenerator()
        self.answer_evaluator = AnswerEvaluator()
        self.cv_parser = CVParser()
        self.db_manager = DatabaseManager(db_path)

    def parse_cv(self, pdf_file: Any) -> Dict[str, Any]:
        """Baca CV dan ubah jadi data yang siap dipakai."""
        try:
            raw_text = self.cv_parser.extract_text(pdf_file)
            parsed = self.cv_parser.parse_to_dict(raw_text)
            return self._normalize_cv_data(parsed)
        except Exception as exc:
            logger.warning("Gagal parse CV, pakai data kosong: %s", exc)
            logger.exception("Traceback parsing CV")
            return self._normalize_cv_data({})

    def _normalize_cv_data(self, parsed: Dict[str, Any]) -> Dict[str, Any]:
        """Isi nilai default agar struktur data tetap lengkap."""
        return {
            "education": parsed.get("education", "Tidak diketahui"),
            "skills": parsed.get("skills", []) if isinstance(parsed.get("skills"), list) else [],
            "experience_summary": parsed.get("experience_summary", parsed.get("experience", "Tidak tersedia")),
            "experience": parsed.get("experience", parsed.get("experience_summary", "Tidak tersedia"))
        }

    def get_job_details(self, position_name: str) -> Dict[str, Any]:
        """Dapatkan informasi pekerjaan dari database berdasarkan posisi."""
        if not position_name:
            return {}

        try:
            return self.db_manager.get_job_details(position_name)
        except FileNotFoundError as exc:
            logger.warning("Database tidak ditemukan: %s", exc)
            return {}
        except Exception as exc:
            logger.exception("Error mengambil job details: %s", exc)
            return {}

    def generate_question(
        self,
        position: str,
        experience_level: str,
        question_number: int = 1,
        previous_qa: Optional[List[Dict[str, Any]]] = None,
        cv_data: Optional[Dict[str, Any]] = None,
        mode: str = "practice"
    ) -> Dict[str, Any]:
        """Buat pertanyaan interview sesuai posisi dan pengalaman."""
        return self.question_generator.generate_question(
            position=position,
            experience_level=experience_level,
            question_number=question_number,
            previous_qa=previous_qa,
            cv_data=cv_data,
            mode=mode
        )

    def evaluate_answer(
        self,
        question: str,
        answer: str,
        position: str,
        experience_level: str,
        question_type: str = "general",
        cv_data: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Nilai jawaban kandidat dengan evaluator."""
        return self.answer_evaluator.evaluate_answer(
            question=question,
            answer=answer,
            position=position,
            experience_level=experience_level,
            question_type=question_type,
            cv_data=cv_data
        )

    def build_session_context(
        self,
        position_name: str,
        cv_file: Optional[Any] = None
    ) -> Dict[str, Any]:
        """Siapkan konteks interview dengan detail posisi dan data CV."""
        pos = position_name or ""
        job_details = self.get_job_details(pos)
        cv_data = self.parse_cv(cv_file) if cv_file else self._normalize_cv_data({})
        return {
            "job_details": job_details,
            "cv_data": cv_data,
            "position": position_name,
            "timestamp": time.strftime("%Y-%m-%d %H:%M:%S")
        }
