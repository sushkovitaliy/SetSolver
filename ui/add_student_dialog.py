from PyQt6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QComboBox,
    QSpinBox, QDoubleSpinBox, QDialogButtonBox, QMessageBox
)


class AddStudentDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Добавление студента (объект множества O)")
        self.setMinimumWidth(400)

        layout = QFormLayout(self)

        # Группа H1
        self.record_book_input = QLineEdit()
        self.record_book_input.setPlaceholderText("Например: 25-099")
        self.full_name_input = QLineEdit()
        self.full_name_input.setPlaceholderText("Иванов Иван Иванович")

        # Группа H2
        self.gender_combo = QComboBox()
        self.gender_combo.addItems(["М", "Ж"])

        self.course_combo = QComboBox()
        self.course_combo.addItems(["Курс_1", "Курс_2", "Курс_3", "Курс_4"])

        self.form_combo = QComboBox()
        self.form_combo.addItems(["Очная", "Заочная"])

        self.institute_combo = QComboBox()
        self.institute_combo.addItems(["ИВТИ", "ИЭЭ", "ИТАЭ", "ИНЭИ"])

        self.scholarship_combo = QComboBox()
        self.scholarship_combo.addItems(["Стипендия_Да", "Стипендия_Нет"])

        # Группа H3
        self.age_spin = QSpinBox()
        self.age_spin.setRange(16, 70)
        self.age_spin.setValue(19)

        self.grade_spin = QDoubleSpinBox()
        self.grade_spin.setRange(2.00, 5.00)
        self.grade_spin.setSingleStep(0.05)
        self.grade_spin.setValue(4.50)

        self.missed_spin = QSpinBox()
        self.missed_spin.setRange(0, 500)
        self.missed_spin.setValue(0)

        layout.addRow("Номер зачётной книжки (H1):", self.record_book_input)
        layout.addRow("ФИО студента (H1):", self.full_name_input)
        layout.addRow("Пол (H2):", self.gender_combo)
        layout.addRow("Курс (H2):", self.course_combo)
        layout.addRow("Форма обучения (H2):", self.form_combo)
        layout.addRow("Институт (H2):", self.institute_combo)
        layout.addRow("Стипендия (H2):", self.scholarship_combo)
        layout.addRow("Возраст (H3):", self.age_spin)
        layout.addRow("Средний балл (H3):", self.grade_spin)
        layout.addRow("Пропуски часов (H3):", self.missed_spin)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._validate_and_accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def _validate_and_accept(self):
        if not self.record_book_input.text().strip() or not self.full_name_input.text().strip():
            QMessageBox.warning(self, "Ошибка ввода", "Заполните номер зачётки и ФИО студента.")
            return
        self.accept()

    def get_data(self) -> dict:
        return {
            "record_book_num": self.record_book_input.text().strip(),
            "full_name": self.full_name_input.text().strip(),
            "gender": self.gender_combo.currentText(),
            "course": self.course_combo.currentText(),
            "study_form": self.form_combo.currentText(),
            "institute": self.institute_combo.currentText(),
            "has_scholarship": self.scholarship_combo.currentText(),
            "age": self.age_spin.value(),
            "avg_grade": round(self.grade_spin.value(), 2),
            "missed_hours": self.missed_spin.value(),
        }
