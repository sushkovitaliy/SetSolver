from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QTextEdit, QGroupBox, QComboBox, QMessageBox
)
from core.level1_symbolic import Level1SymbolicSolver


class Level1Tab(QWidget):
    def __init__(self):
        super().__init__()
        self.solver = Level1SymbolicSolver()
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)

        # Блок 1: Упрощение выражений
        grp_simp = QGroupBox("1. Упрощение теоретико-множественного выражения (перевод в ФАЛ и минимизация)")
        simp_layout = QVBoxLayout(grp_simp)

        # Панель быстрых символов
        sym_bar = QHBoxLayout()
        sym_bar.addWidget(QLabel("Вставить символ:"))
        for sym in ["∩", "∪", "\\", "∅", "Ω", "(", ")", "⊂"]:
            btn = QPushButton(sym)
            btn.setFixedWidth(36)
            btn.clicked.connect(lambda checked, s=sym: self._insert_symbol(s))
            sym_bar.addWidget(btn)
        sym_bar.addStretch()

        btn_ex1 = QPushButton("Пример 1 (из статьи)")
        btn_ex2 = QPushButton("Пример 2 (при X ⊂ Z)")
        btn_ex1.clicked.connect(self._load_example1)
        btn_ex2.clicked.connect(self._load_example2)
        sym_bar.addWidget(btn_ex1)
        sym_bar.addWidget(btn_ex2)
        simp_layout.addLayout(sym_bar)

        row1 = QHBoxLayout()
        row1.addWidget(QLabel("Выражение F:"))
        self.expr_input = QLineEdit()
        self.expr_input.setPlaceholderText("Например: (X1 ∩ X2) ∪ (X2 ∩ X3) \\ (X4 ∪ X1)")
        row1.addWidget(self.expr_input)
        simp_layout.addLayout(row1)

        row2 = QHBoxLayout()
        row2.addWidget(QLabel("Доп. условия:"))
        self.cond_input = QLineEdit()
        self.cond_input.setPlaceholderText("Через запятую, например: X ⊂ Z, W = Ω, Y = ∅")
        row2.addWidget(self.cond_input)

        self.btn_simplify = QPushButton("Упростить выражение")
        self.btn_simplify.clicked.connect(self._on_simplify)
        row2.addWidget(self.btn_simplify)
        simp_layout.addLayout(row2)

        self.simp_output = QTextEdit()
        self.simp_output.setReadOnly(True)
        self.simp_output.setMaximumHeight(140)
        simp_layout.addWidget(self.simp_output)

        layout.addWidget(grp_simp)

        # Блок 2: Проверка отношений и принадлежности
        grp_rel = QGroupBox("2. Проверка отношений между выражениями (F1 и F2) и принадлежности элемента")
        rel_layout = QVBoxLayout(grp_rel)

        r_row1 = QHBoxLayout()
        r_row1.addWidget(QLabel("Выражение F1:"))
        self.f1_input = QLineEdit()
        self.f1_input.setPlaceholderText("Например: X ∩ Y")
        r_row1.addWidget(self.f1_input)

        r_row1.addWidget(QLabel("Выражение F2:"))
        self.f2_input = QLineEdit()
        self.f2_input.setPlaceholderText("Например: X ∪ Y")
        r_row1.addWidget(self.f2_input)
        rel_layout.addLayout(r_row1)

        r_row2 = QHBoxLayout()
        self.btn_check_rel = QPushButton("Определить отношение (F1 ? F2)")
        self.btn_check_rel.clicked.connect(self._on_check_relation)

        self.member_combo = QComboBox()
        self.member_combo.addItems(["Если x ∈ F1, то x ∈ F2 ?", "Если x ∉ F1, то x ∈ F2 ?"])
        self.btn_check_mem = QPushButton("Проверить принадлежность")
        self.btn_check_mem.clicked.connect(self._on_check_membership)

        r_row2.addWidget(self.btn_check_rel)
        r_row2.addWidget(self.member_combo)
        r_row2.addWidget(self.btn_check_mem)
        rel_layout.addLayout(r_row2)

        self.rel_output = QTextEdit()
        self.rel_output.setReadOnly(True)
        self.rel_output.setMaximumHeight(110)
        rel_layout.addWidget(self.rel_output)

        layout.addWidget(grp_rel)
        layout.addStretch()

    def _insert_symbol(self, sym: str):
        focused = self.focusWidget()
        if isinstance(focused, QLineEdit):
            focused.insert(sym)
        else:
            self.expr_input.insert(sym)

    def _load_example1(self):
        self.expr_input.setText("(X1 ∩ X2) ∪ (X2 ∩ X3) \\ (X4 ∪ X1)")
        self.cond_input.clear()
        self._on_simplify()

    def _load_example2(self):
        self.expr_input.setText("(X ∪ W) ∩ (X ∪ Y ∪ Z)")
        self.cond_input.setText("X ⊂ Z")
        self._on_simplify()

    def _on_simplify(self):
        expr = self.expr_input.text().strip()
        cond = self.cond_input.text().strip()
        if not expr:
            return
        try:
            res = self.solver.simplify(expr, cond)
            hard_note = (
                "Да (выполнена замена дополнения через универсальное множество Ω)"
                if res.is_hard_to_interpret else "Нет"
            )
            text = (
                f"1. Исходное выражение:  {res.original_expr}\n"
                f"2. Исходная ФАЛ:         {res.initial_fal}\n"
                f"3. Минимизированная ФАЛ: {res.minimized_fal}\n"
                f"4. Результат упрощения:  {res.simplified_set_expr}\n"
                f"5. Трудноинтерпретируемая ФАЛ: {hard_note}"
            )
            self.simp_output.setPlainText(text)
        except Exception as e:
            QMessageBox.warning(self, "Ошибка разбора", str(e))

    def _on_check_relation(self):
        f1 = self.f1_input.text().strip()
        f2 = self.f2_input.text().strip()
        if not f1 or not f2:
            return
        try:
            ans = self.solver.check_relation(f1, f2)
            self.rel_output.setPlainText(f"Анализ пары ({f1}) и ({f2}):\n→ {ans}")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))

    def _on_check_membership(self):
        f1 = self.f1_input.text().strip()
        f2 = self.f2_input.text().strip()
        if not f1 or not f2:
            return
        is_mem = self.member_combo.currentIndex() == 0
        try:
            ans = self.solver.check_membership(f1, is_mem, f2)
            cond_str = f"x ∈ ({f1})" if is_mem else f"x ∉ ({f1})"
            self.rel_output.setPlainText(f"Условие: {cond_str} | Целевое множество: {f2}\n→ {ans}")
        except Exception as e:
            QMessageBox.warning(self, "Ошибка", str(e))
