# utils/db.py

import logging
import sqlite3
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)

class DatabaseManager:
    """
    Manajer koneksi ke database SQLite recruitment_system.db.
    Bertugas mengambil konteks lowongan pekerjaan untuk prompt AI.
    """

    def __init__(self, db_path: Optional[str] = None):
        project_root = Path(__file__).resolve().parent.parent
        self.db_path = Path(db_path) if db_path else project_root / "data" / "recruitment_system.db"

    def _get_connection(self) -> sqlite3.Connection:
        """Membuka koneksi aman ke database."""
        if not self.db_path.exists():
            raise FileNotFoundError(f"Database tidak ditemukan di {self.db_path}")

        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        return conn

    def get_job_details(self, position_name: str) -> Dict[str, Any]:
        """
        Mengambil detail lowongan berdasarkan nama posisi (job_title).

        Parameters:
            position_name (str): Nama posisi yang diinput user (ex: "Data Scientist")

        Returns:
            Dict: Dictionary berisi baris data dari database, atau dict kosong jika gagal/tidak ada.
        """
        if not position_name or not position_name.strip():
            return {}

        query = """
            SELECT * FROM job_description
            WHERE LOWER(job_title) LIKE LOWER(?)
            LIMIT 1
        """

        try:
            conn = self._get_connection()
        except FileNotFoundError as e:
            logger.warning("Database file missing when getting job details: %s", e)
            return {}

        try:
            with conn:
                cursor = conn.execute(query, (f"%{position_name.strip()}%",))
                row = cursor.fetchone()
                return dict(row) if row else {}

        except Exception as e:
            logger.exception("Error querying job details: %s", e)
            return {}

    def search_job_titles(self, search_text: str, limit: int = 10) -> List[Dict[str, Any]]:
        """
        Mencari daftar lowongan berdasarkan fragmen teks pada job_title.

        Parameters:
            search_text (str): Kata kunci pencarian untuk job_title.
            limit (int): Batas jumlah hasil yang dikembalikan.

        Returns:
            List[Dict[str, Any]]: List hasil pencarian.
        """
        if not search_text or not search_text.strip():
            return []

        limit = max(1, min(int(limit), 100))

        query = """
            SELECT job_title, job_field, required_skills
            FROM job_description
            WHERE LOWER(job_title) LIKE LOWER(?)
            ORDER BY job_title ASC
            LIMIT ?
        """

        try:
            conn = self._get_connection()
        except FileNotFoundError as e:
            logger.warning("Database file missing when searching job titles: %s", e)
            return []

        try:
            with conn:
                cursor = conn.execute(query, (f"%{search_text.strip()}%", limit))
                rows = cursor.fetchall()
                return [dict(row) for row in rows]

        except Exception as e:
            logger.exception("Error searching job titles: %s", e)
            return []

    def list_job_titles(self, limit: int = 50) -> List[str]:
        """
        Mengambil daftar judul pekerjaan yang tersedia di database.

        Parameters:
            limit (int): Jumlah maksimal judul yang dikembalikan.

        Returns:
            List[str]: List judul pekerjaan.
        """
        limit = max(1, min(int(limit), 500))

        query = """
            SELECT job_title
            FROM job_description
            ORDER BY job_title ASC
            LIMIT ?
        """

        try:
            conn = self._get_connection()
        except FileNotFoundError as e:
            logger.warning("Database file missing when listing job titles: %s", e)
            return []

        try:
            with conn:
                cursor = conn.execute(query, (limit,))
                rows = cursor.fetchall()
                return [row["job_title"] for row in rows if row["job_title"]]

        except Exception as e:
            logger.exception("Error listing job titles: %s", e)
            return []
        
