from typing import Dict, List, Set, Tuple
import psycopg
from psycopg.rows import dict_row
from config import DB_CONFIG


class StudentRepository:
    def __init__(self):
        self.conn_params = DB_CONFIG

    def _get_connection(self):
        return psycopg.connect(**self.conn_params, row_factory=dict_row)

    def test_connection(self) -> Tuple[bool, str]:
        try:
            with self._get_connection() as conn:
                with conn.cursor() as cur:
                    cur.execute("SELECT COUNT(*) AS cnt FROM students;")
                    cnt = cur.fetchone()["cnt"]
            return True, f"Подключено к PostgreSQL (записей в БД: {cnt})"
        except Exception as e:
            return False, f"Ошибка подключения к БД: {e}"

    def get_all_students(self) -> List[dict]:
        query = """
            SELECT id, record_book_num, full_name,
                   gender, course, study_form, institute, has_scholarship,
                   age, avg_grade, missed_hours
            FROM students
            ORDER BY id ASC;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()

    def get_students_by_ids(self, ids: List[int]) -> List[dict]:
        if not ids:
            return []
        query = """
            SELECT id, record_book_num, full_name,
                   gender, course, study_form, institute, has_scholarship,
                   age, avg_grade, missed_hours
            FROM students
            WHERE id = ANY(%s)
            ORDER BY id ASC;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, (ids,))
                return cur.fetchall()

    def get_inverted_index_rows(self) -> List[dict]:
        query = """
            SELECT set_name, attribute_name, student_ids
            FROM inverted_index
            ORDER BY attribute_name, set_name;
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query)
                return cur.fetchall()

    def get_solver_context(self) -> Tuple[Set[int], Dict[str, Set[int]]]:
        """
        Возвращает (универсальное_множество_ID, словарь_инверсных_множеств)
        для передачи в Level2SetSolver.
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("SELECT id FROM students;")
                universe = {row["id"] for row in cur.fetchall()}

                cur.execute("SELECT set_name, student_ids FROM inverted_index;")
                inv_map = {
                    row["set_name"]: set(row["student_ids"])
                    for row in cur.fetchall()
                }
        return universe, inv_map

    def add_student(self, data: dict) -> None:
        query = """
            INSERT INTO students (
                record_book_num, full_name,
                gender, course, study_form, institute, has_scholarship,
                age, avg_grade, missed_hours
            ) VALUES (
                %(record_book_num)s, %(full_name)s,
                %(gender)s, %(course)s, %(study_form)s, %(institute)s, %(has_scholarship)s,
                %(age)s, %(avg_grade)s, %(missed_hours)s
            );
        """
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute(query, data)
            conn.commit()

    def delete_student(self, student_id: int) -> None:
        with self._get_connection() as conn:
            with conn.cursor() as cur:
                cur.execute("DELETE FROM students WHERE id = %s;", (student_id,))
            conn.commit()
