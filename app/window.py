"""Главное окно Lettuce AI, управление CNN и локальным архивом."""

from datetime import datetime
from pathlib import Path
from types import SimpleNamespace

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QApplication, QDialog, QHBoxLayout, QLabel, QMainWindow,
    QStackedWidget, QVBoxLayout, QWidget,
)

from .screens import HomePage, AboutPage, ResultPage
from .history_screen import HistoryPage
from .storage import Storage
from .theme import STYLE
from .analysis_worker import AnalysisWorker
from .widgets import Sidebar, NoticeDialog, PhotoViewer, open_image_file, read_image, make_button, make_label

ASSETS = Path(__file__).resolve().parent.parent / 'assets'


class ConfirmDialog(QDialog):
    """Подтверждение удаления: по умолчанию безопасная отмена."""

    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.setMinimumWidth(440)
        self.setStyleSheet('QDialog {background: #FBF7EF;}')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(30, 27, 30, 24)
        layout.setSpacing(17)
        layout.addWidget(make_label(title, 'FeatureTitle'))
        body = make_label(message, 'CardLabel')
        body.setWordWrap(True)
        layout.addWidget(body)
        layout.addSpacing(8)
        row = QHBoxLayout()
        row.addStretch(1)
        cancel = make_button('Отмена', 'SecondaryButton')
        cancel.clicked.connect(self.reject)
        row.addWidget(cancel)
        delete = make_button('Удалить', 'PrimaryButton')
        delete.clicked.connect(self.accept)
        row.addWidget(delete)
        layout.addLayout(row)
        cancel.setDefault(True)


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle('Lettuce AI')
        self.setWindowIcon(QIcon(str(ASSETS / 'app_icon.png')))
        self.setMinimumSize(980, 620)
        self.setStyleSheet(STYLE)
        self.current_pixmap = None
        self.current_file = None
        self._result_pixmap = None
        self._predictor = None
        self._worker = None
        self._history_scroll_position = 0
        self.storage = Storage()

        root = QWidget()
        root.setObjectName('RootShell')
        self.setCentralWidget(root)
        hbox = QHBoxLayout(root)
        hbox.setContentsMargins(0, 0, 0, 0)
        hbox.setSpacing(0)

        self.sidebar = Sidebar()
        self.sidebar.navigate.connect(self.navigate)
        hbox.addWidget(self.sidebar)
        self.surface = QWidget()
        self.surface.setObjectName('ContentSurface')
        surface_layout = QHBoxLayout(self.surface)
        surface_layout.setContentsMargins(0, 0, 0, 0)
        self.stack = QStackedWidget()
        surface_layout.addWidget(self.stack)
        hbox.addWidget(self.surface, 1)

        self.home = HomePage()
        self.history = HistoryPage(self.storage)
        self.about = AboutPage()
        self.result = ResultPage()
        self.pages = {'home': self.home, 'history': self.history, 'about': self.about, 'result': self.result}
        for page in self.pages.values():
            self.stack.addWidget(page)

        self.home.choose_requested.connect(self.choose_file)
        self.home.photo_dropped.connect(self.load_file)
        self.home.view_requested.connect(self.show_home_photo)
        self.home.analyze_requested.connect(self.start_analysis)
        self.result.zoom_requested.connect(self.show_result_photo)
        self.result.new_photo_requested.connect(self.choose_new_photo)
        self.result.back_home_requested.connect(self.go_home_clean)
        self.result.back_to_history_requested.connect(self.back_to_history)
        self.history.go_home.connect(self.go_home_clean)
        self.history.open_requested.connect(self.open_archived_result)
        self.history.delete_requested.connect(self.delete_history_records)
        self.history.clear_requested.connect(self.clear_history)
        self.show_page('home')
        self._position_window()

    def _position_window(self):
        screen = self.screen() or QApplication.primaryScreen()
        available = screen.availableGeometry()
        width = min(1360, max(980, available.width() - 70), available.width())
        height = min(820, max(620, available.height() - 65), available.height())
        self.resize(width, height)
        self.move(available.x() + max(0, (available.width() - width) // 2),
                  available.y() + max(0, (available.height() - height) // 2))

    def navigate(self, name):
        if name == 'home' and self.stack.currentWidget() is self.result:
            self.go_home_clean()
        else:
            self.show_page(name)

    def show_page(self, name):
        page = self.pages.get(name)
        if page is None:
            return
        if name == 'history':
            self.history.refresh()
        self.stack.setCurrentWidget(page)
        self.sidebar.set_current('home' if name == 'result' else name)

    def go_home_clean(self):
        self.current_file = None
        self.current_pixmap = None
        self._result_pixmap = None
        self.home.reset()
        self.show_page('home')

    def choose_file(self):
        if self._worker is not None:
            return
        chosen = open_image_file(self)
        if chosen:
            self.load_file(chosen)

    def load_file(self, path: str):
        if self._worker is not None:
            return
        try:
            image = read_image(path)
        except (ValueError, OSError) as exc:
            NoticeDialog('Не удалось открыть фотографию', str(exc), self).exec()
            return
        self.current_file = Path(path)
        self.current_pixmap = image
        self.home.set_photo(image, self.current_file.name)
        self.show_page('home')

    def show_home_photo(self):
        if self.current_pixmap is not None:
            PhotoViewer(self.current_pixmap, self).exec()

    def show_result_photo(self):
        if self._result_pixmap is not None:
            PhotoViewer(self._result_pixmap, self).exec()

    def choose_new_photo(self):
        # Отмена выбора оставляет открытый результат без изменений.
        self.choose_file()

    def start_analysis(self):
        if self.current_file is None or self._worker is not None:
            return
        self.home.set_busy(True)
        self._worker = AnalysisWorker(self.current_file, self._predictor, parent=self)
        self._worker.success.connect(self._analysis_success)
        self._worker.failure.connect(self._analysis_failure)
        self._worker.finished.connect(self._analysis_finished)
        self._worker.start()

    def _analysis_success(self, predictor, prediction):
        self._predictor = predictor
        if self.current_pixmap is None or self.current_file is None:
            return
        timestamp = datetime.now()
        saved = False
        error = None
        try:
            self.storage.save(self.current_file, prediction, timestamp)
            saved = True
        except Exception as exc:
            error = str(exc)
        self._result_pixmap = self.current_pixmap
        self._history_scroll_position = 0
        self.result.set_result(
            self._result_pixmap, prediction, self.current_file.name, timestamp,
            from_history=False, saved=saved,
        )
        self.show_page('result')
        if error is not None:
            NoticeDialog('Не удалось сохранить анализ',
                         'Результат получен, но сохранить фотографию и ответ в историю не удалось. '
                         'Проверьте доступность папки данных приложения.\n\n' + error, self).exec()

    def _analysis_failure(self, error_text: str):
        NoticeDialog('Анализ не выполнен',
                     error_text or 'Не удалось обработать фотографию', self).exec()

    def _analysis_finished(self):
        self.home.set_busy(False)
        worker = self._worker
        self._worker = None
        if worker is not None:
            worker.deleteLater()

    def open_archived_result(self, record_id: int):
        record = self.storage.get(record_id)
        if record is None:
            self.history.refresh()
            NoticeDialog('Запись не найдена', 'Этот анализ уже удалён из истории.', self).exec()
            return
        try:
            photo = read_image(str(self.storage.image_path(record)))
        except (OSError, ValueError) as exc:
            NoticeDialog('Фотография недоступна',
                         'Не удалось открыть сохранённую фотографию.\n' + str(exc), self).exec()
            return
        self._history_scroll_position = self.history.verticalScrollBar().value()
        self._result_pixmap = photo
        prediction = SimpleNamespace(class_name=record.class_name,
                                     confidence=record.confidence,
                                     probabilities=record.probabilities)
        self.result.set_result(photo, prediction, record.original_name,
                               record.created_at, from_history=True, saved=True)
        self.show_page('result')

    def back_to_history(self):
        self.show_page('history')
        QTimer.singleShot(0, lambda: self.history.verticalScrollBar().setValue(self._history_scroll_position))

    def delete_history_records(self, ids):
        ids = list(ids)
        if not ids:
            return
        count = len(ids)
        message = (f'Удалить выбранных анализов: {count}?\n\n'
                   'Сохранённые фотографии и результаты будут удалены без возможности восстановления. '
                   'Исходные файлы на Вашем компьютере не затрагиваются.')
        if ConfirmDialog('Удаление анализов', message, self).exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.storage.delete_ids(ids)
        except Exception as exc:
            NoticeDialog('Не удалось удалить записи', str(exc), self).exec()
        self.history.reset_selection()

    def clear_history(self):
        count = self.storage.count()
        if count == 0:
            return
        message = (f'Вы действительно хотите очистить всю историю ({count} анализов)?\n\n'
                   'Все сохранённые фотографии и результаты будут удалены без возможности восстановления. '
                   'Исходные файлы на Вашем компьютере останутся на месте.')
        if ConfirmDialog('Очистить историю?', message, self).exec() != QDialog.DialogCode.Accepted:
            return
        try:
            self.storage.clear()
        except Exception as exc:
            NoticeDialog('Не удалось очистить историю', str(exc), self).exec()
        self.history.reset_selection()

    def closeEvent(self, event):
        if self._worker is not None and self._worker.isRunning():
            event.ignore()
            NoticeDialog('Анализ выполняется',
                         'Дождитесь окончания анализа фотографии перед закрытием приложения.',
                         self).exec()
            return
        super().closeEvent(event)
