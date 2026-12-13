from PyQt6.QtWidgets import QMainWindow, QTabWidget, QStatusBar
from db.repository import StudentRepository
from ui.tab_database import DatabaseTab
from ui.tab_level1 import Level1Tab
from ui.tab_level2 import Level2Tab


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Теоретико-множественный решатель и модель БД (НИР)")
        self.resize(1200, 740)

        self.repo = StudentRepository()

        self.tabs = QTabWidget()
        self.tab_db = DatabaseTab(self.repo)
        self.tab_l1 = Level1Tab()
        self.tab_l2 = Level2Tab(self.repo)

        # При изменении студентов в БД автоматически обновляем кнопки множеств на вкладке поиска
        self.tab_db.data_changed.connect(self.tab_l2.reload_context)

        self.tabs.addTab(self.tab_db, "1. База данных и инверсные индексы")
        self.tabs.addTab(self.tab_l1, "2. Символьный анализ (Уровень 1)")
        self.tabs.addTab(self.tab_l2, "3. Поисковые запросы к БД (Уровень 2)")

        self.setCentralWidget(self.tabs)

        self.status_bar = QStatusBar()
        self.setStatusBar(self.status_bar)
        ok, msg = self.repo.test_connection()
        self.status_bar.showMessage(msg)
