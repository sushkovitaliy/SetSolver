from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QTableWidget, QTableWidgetItem,
    QGroupBox, QMessageBox, QGridLayout
)
from db.repository import StudentRepository
from core.level2_sets import Level2SetSolver


class Level2Tab(QWidget):
    def __init__(self, repo: StudentRepository):
        super().__init__()
        self.repo = repo
        self._init_ui()
        self.reload_context()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Панель доступных мнемонических множеств из БД
        grp_sets = QGroupBox("Доступные инверсные множества в БД (нажмите, чтобы вставить в запрос)")
        self.sets_grid = QGridLayout(grp_sets)
        layout.addWidget(grp_sets)

        # Конструктор запроса
        q_layout = QHBoxLayout()
        q_layout.addWidget(QLabel("Запрос:"))
        self.query_input = QLineEdit()
        self.query_input.setPlaceholderText("Например: (ИВТИ ∩ Очная) \\ Курс_1")
        q_layout.addWidget(self.query_input)

        for sym in ["∩", "∪", "\\", "(", ")", "Ω"]:
            btn = QPushButton(sym)
            btn.setFixedWidth(34)
            btn.clicked.connect(lambda checked, s=sym: self.query_input.insert(s))
            q_layout.addWidget(btn)

        self.btn_run = QPushButton("Выполнить поиск")
        self.btn_run.clicked.connect(self._on_execute_query)
        q_layout.addWidget(self.btn_run)
        layout.addLayout(q_layout)

        # Лог плана выполнения (Уровень 1 -> Уровень 2)
        self.plan_output = QTextEdit()
        self.plan_output.setReadOnly(True)
        self.plan_output.setMaximumHeight(115)
        layout.addWidget(self.plan_output)

        # Результирующая таблица студентов
        layout.addWidget(QLabel("<b>Найденные объекты из PostgreSQL:</b>"))
        self.result_table = QTableWidget()
        self.result_table.setColumnCount(11)
        self.result_table.setHorizontalHeaderLabels([
            "ID", "Зачётка", "ФИО", "Пол", "Курс",
            "Форма", "Институт", "Стипендия", "Возраст", "Ср. балл", "Пропуски"
        ])
        self.result_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        layout.addWidget(self.result_table)

    def reload_context(self):
        # Очищаем старые кнопки
        while self.sets_grid.count():
            item = self.sets_grid.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        try:
            universe, inv_map = self.repo.get_solver_context()
            self.solver = Level2SetSolver(universe, inv_map)

            names = sorted(inv_map.keys())
            cols = 6
            for idx, name in enumerate(names):
                cnt = len(inv_map[name])
                btn = QPushButton(f"{name} ({cnt})")
                btn.clicked.connect(lambda checked, n=name: self.query_input.insert(n))
                self.sets_grid.addWidget(btn, idx // cols, idx % cols)
        except Exception as e:
            self.plan_output.setPlainText(f"Ошибка загрузки инверсного индекса: {e}")

    def _on_execute_query(self):
        q = self.query_input.text().strip()
        if not q:
            return
        try:
            self.reload_context()
            res = self.solver.execute_query(q)
            students = self.repo.get_students_by_ids(res["result_ids"])

            plan_text = (
                f"• Исходный запрос:    {res['original_query']}\n"
                f"• Упрощённый запрос:  {res['simplified_query']}   [ФАЛ: {res['fal']}]\n"
                f"• Найденные ID:       {{{', '.join(map(str, res['result_ids']))}}} (всего: {res['count']})"
            )
            self.plan_output.setPlainText(plan_text)

            self.result_table.setRowCount(len(students))
            for row_idx, st in enumerate(students):
                values = [
                    st["id"], st["record_book_num"], st["full_name"],
                    st["gender"], st["course"], st["study_form"],
                    st["institute"], st["has_scholarship"],
                    st["age"], st["avg_grade"], st["missed_hours"]
                ]
                for col_idx, val in enumerate(values):
                    self.result_table.setItem(row_idx, col_idx, QTableWidgetItem(str(val)))
            self.result_table.resizeColumnsToContents()
        except Exception as e:
            QMessageBox.warning(self, "Ошибка выполнения запроса", str(e))
