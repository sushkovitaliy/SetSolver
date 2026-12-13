from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QTableWidget,
    QTableWidgetItem, QSplitter, QLabel, QMessageBox, QHeaderView
)
from PyQt6.QtCore import Qt, pyqtSignal
from db.repository import StudentRepository
from ui.add_student_dialog import AddStudentDialog


class DatabaseTab(QWidget):
    data_changed = pyqtSignal()

    def __init__(self, repo: StudentRepository):
        super().__init__()
        self.repo = repo
        self._init_ui()
        self.refresh_tables()

    def _init_ui(self):
        main_layout = QVBoxLayout(self)

        # Панель управления
        btn_layout = QHBoxLayout()
        self.btn_add = QPushButton("+ Добавить студента")
        self.btn_delete = QPushButton("Удалить выбранного")
        self.btn_refresh = QPushButton("Обновить из БД")

        self.btn_add.clicked.connect(self._on_add_student)
        self.btn_delete.clicked.connect(self._on_delete_student)
        self.btn_refresh.clicked.connect(self.refresh_tables)

        btn_layout.addWidget(self.btn_add)
        btn_layout.addWidget(self.btn_delete)
        btn_layout.addWidget(self.btn_refresh)
        btn_layout.addStretch()
        main_layout.addLayout(btn_layout)

        # Разделитель: слева прямое хранение, справа инверсное
        splitter = QSplitter(Qt.Orientation.Horizontal)

        # Левая панель: Прямое представление
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.addWidget(QLabel("<b>Прямое представление объектов O (группы H1, H2, H3):</b>"))

        self.students_table = QTableWidget()
        self.students_table.setColumnCount(11)
        self.students_table.setHorizontalHeaderLabels([
            "ID", "Зачётка (H1)", "ФИО (H1)",
            "Пол (H2)", "Курс (H2)", "Форма (H2)", "Институт (H2)", "Стипендия (H2)",
            "Возраст (H3)", "Ср. балл (H3)", "Пропуски (H3)"
        ])
        self.students_table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.students_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        left_layout.addWidget(self.students_table)

        # Правая панель: Инверсное представление
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.addWidget(QLabel("<b>Инверсное представление для H2 (таблица inverted_index):</b>"))

        self.index_table = QTableWidget()
        self.index_table.setColumnCount(3)
        self.index_table.setHorizontalHeaderLabels(["Множество", "Атрибут H2", "Идентификаторы ID"])
        self.index_table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.index_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeMode.Stretch)
        right_layout.addWidget(self.index_table)

        splitter.addWidget(left_widget)
        splitter.addWidget(right_widget)
        splitter.setSizes([750, 400])
        main_layout.addWidget(splitter)

    def refresh_tables(self):
        try:
            students = self.repo.get_all_students()
            self.students_table.setRowCount(len(students))
            for row_idx, st in enumerate(students):
                values = [
                    st["id"], st["record_book_num"], st["full_name"],
                    st["gender"], st["course"], st["study_form"],
                    st["institute"], st["has_scholarship"],
                    st["age"], st["avg_grade"], st["missed_hours"]
                ]
                for col_idx, val in enumerate(values):
                    self.students_table.setItem(row_idx, col_idx, QTableWidgetItem(str(val)))
            self.students_table.resizeColumnsToContents()

            inv_rows = self.repo.get_inverted_index_rows()
            self.index_table.setRowCount(len(inv_rows))
            for row_idx, inv in enumerate(inv_rows):
                ids_str = "{" + ", ".join(map(str, inv["student_ids"])) + "}"
                self.index_table.setItem(row_idx, 0, QTableWidgetItem(inv["set_name"]))
                self.index_table.setItem(row_idx, 1, QTableWidgetItem(inv["attribute_name"]))
                self.index_table.setItem(row_idx, 2, QTableWidgetItem(ids_str))
            self.index_table.resizeColumnToContents(0)
            self.index_table.resizeColumnToContents(1)

            self.data_changed.emit()
        except Exception as e:
            QMessageBox.critical(self, "Ошибка БД", f"Не удалось загрузить данные:\n{e}")

    def _on_add_student(self):
        dialog = AddStudentDialog(self)
        if dialog.exec():
            try:
                self.repo.add_student(dialog.get_data())
                self.refresh_tables()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка добавления", f"Не удалось добавить запись:\n{e}")

    def _on_delete_student(self):
        selected = self.students_table.selectedItems()
        if not selected:
            QMessageBox.information(self, "Внимание", "Выберите строку студента для удаления.")
            return
        row = selected[0].row()
        student_id = int(self.students_table.item(row, 0).text())
        full_name = self.students_table.item(row, 2).text()

        reply = QMessageBox.question(
            self, "Подтверждение",
            f"Удалить студента '{full_name}' (ID={student_id})?\nИнверсные множества пересчитаются автоматически."
        )
        if reply == QMessageBox.StandardButton.Yes:
            try:
                self.repo.delete_student(student_id)
                self.refresh_tables()
            except Exception as e:
                QMessageBox.critical(self, "Ошибка удаления", str(e))
