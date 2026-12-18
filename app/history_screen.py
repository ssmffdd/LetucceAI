"""Фотогалерея сохранённых результатов Lettuce AI."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal, QTimer, QSize, QEvent
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QGridLayout, QHBoxLayout, QLabel,
    QLineEdit, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget,
)

from .storage import Storage, AnalysisRecord
from .inference_labels import CLASS_TITLES, STAGE_TITLES
from .widgets import GoldRule, make_button, make_label, icon

FILTER_CHOICES = (
    ('Все результаты', None),
    ('Начальная стадия', 'lettuce_initial'),
    ('Средняя стадия', 'lettuce_middle'),
    ('Взрослая стадия', 'lettuce_adult'),
    ('Не латук', 'not_lettuce'),
)


class GalleryCard(QFrame):
    open_requested = Signal(int)
    selected_changed = Signal(int, bool)
    delete_requested = Signal(int)

    def __init__(self, record: AnalysisRecord, image_path: Path, parent=None):
        super().__init__(parent)
        self.record = record
        self.setObjectName('GalleryCard')
        self.setMinimumWidth(200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 13)
        layout.setSpacing(9)

        top = QHBoxLayout()
        self.checkbox = QCheckBox('Выбрать')
        self.checkbox.setObjectName('GallerySelect')
        self.checkbox.toggled.connect(lambda selected: self.selected_changed.emit(record.id, selected))
        top.addWidget(self.checkbox)
        top.addStretch(1)
        delete_btn = QPushButton('Удалить')
        delete_btn.setObjectName('SmallDeleteButton')
        delete_btn.setToolTip('Удалить фотографию и результат')
        delete_btn.clicked.connect(lambda: self.delete_requested.emit(record.id))
        top.addWidget(delete_btn)
        layout.addLayout(top)

        self.preview = QPushButton()
        self.preview.setObjectName('GalleryThumbnail')
        self.preview.setCursor(Qt.CursorShape.PointingHandCursor)
        self.preview.setFixedHeight(154)
        self.preview.clicked.connect(lambda: self.open_requested.emit(record.id))
        self._pixmap = QPixmap(str(image_path))
        if self._pixmap.isNull():
            self.preview.setText('Нет миниатюры')
        else:
            self._update_preview()
        layout.addWidget(self.preview)

        result = CLASS_TITLES.get(record.class_name, 'Неизвестный класс')
        if record.class_name in STAGE_TITLES:
            result += ' · ' + STAGE_TITLES[record.class_name]
        label = make_label(result, 'GalleryCardTitle')
        label.setWordWrap(True)
        layout.addWidget(label)
        sub = QHBoxLayout()
        confidence = f'{record.confidence * 100:.1f}%'.replace('.', ',')
        score = make_label('Уверенность ' + confidence, 'GalleryMeta')
        date = make_label(record.created_at.strftime('%d.%m.%Y %H:%M'), 'GalleryMeta')
        sub.addWidget(score)
        sub.addStretch(1)
        sub.addWidget(date)
        layout.addLayout(sub)
        open_btn = make_button('Открыть анализ', 'SecondaryButton', 'eye')
        open_btn.setMinimumHeight(36)
        open_btn.clicked.connect(lambda: self.open_requested.emit(record.id))
        layout.addWidget(open_btn)

    def _update_preview(self):
        if self._pixmap.isNull():
            return
        self.preview.setIcon(self._icon_from_pixmap())
        self.preview.setIconSize(QSize(max(1, self.preview.width() - 10), 144))

    def _icon_from_pixmap(self):
        from PySide6.QtGui import QIcon
        from PySide6.QtCore import QSize
        size = QSize(max(150, self.preview.width() - 12), 148)
        fitted = self._pixmap.scaled(size, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
        return QIcon(fitted)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_preview()


class HistoryPage(QScrollArea):
    go_home = Signal()
    open_requested = Signal(int)
    delete_requested = Signal(object)
    clear_requested = Signal()
    PAGE_SIZE = 24

    def __init__(self, storage: Storage, parent=None):
        super().__init__(parent)
        self.storage = storage
        self.setObjectName('PageScroll')
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self._cards = []
        self._records = []
        self._selected = set()
        self._limit = self.PAGE_SIZE
        self._columns = 0

        background = QWidget()
        background.setObjectName('PageBackground')
        self.outer = QHBoxLayout(background)
        self.outer.setContentsMargins(24, 0, 24, 0)
        self.outer.addStretch(1)
        self.canvas = QWidget()
        self.canvas.setObjectName('PageCanvas')
        self.canvas.setMaximumWidth(1050)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.canvas.installEventFilter(self)
        self.column = QVBoxLayout(self.canvas)
        self.column.setContentsMargins(0, 29, 0, 35)
        self.column.setSpacing(0)
        self.outer.addWidget(self.canvas, 8)
        self.outer.addStretch(1)
        self.setWidget(background)

        self.column.addWidget(make_label('История анализов', 'PageHeading'))
        self.column.addSpacing(15)
        self.column.addWidget(GoldRule(82), 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addSpacing(27)

        toolbar = QHBoxLayout()
        toolbar.setSpacing(12)
        self.search = QLineEdit()
        self.search.setObjectName('HistorySearch')
        self.search.setPlaceholderText('Поиск по названию фотографии')
        self.search.setClearButtonEnabled(True)
        self.search.setMinimumHeight(46)
        toolbar.addWidget(self.search, 3)
        self.filter = QComboBox()
        self.filter.setObjectName('HistoryFilter')
        self.filter.setMinimumHeight(46)
        for text, value in FILTER_CHOICES:
            self.filter.addItem(text, value)
        toolbar.addWidget(self.filter, 2)
        self.column.addLayout(toolbar)
        self.column.addSpacing(18)

        actions = QHBoxLayout()
        actions.setSpacing(12)
        self.counter = make_label('0 анализов', 'Muted')
        actions.addWidget(self.counter)
        actions.addStretch(1)
        self.delete_selected_btn = make_button('Удалить выбранные', 'SecondaryButton')
        self.delete_selected_btn.setMinimumHeight(42)
        self.delete_selected_btn.clicked.connect(self._delete_selected)
        actions.addWidget(self.delete_selected_btn)
        self.clear_btn = make_button('Очистить историю', 'SecondaryButton')
        self.clear_btn.setMinimumHeight(42)
        self.clear_btn.clicked.connect(self.clear_requested.emit)
        actions.addWidget(self.clear_btn)
        self.column.addLayout(actions)
        self.column.addSpacing(18)

        self.empty = QFrame()
        self.empty.setObjectName('InfoCard')
        self.empty.setMinimumHeight(300)
        empty_layout = QVBoxLayout(self.empty)
        empty_layout.setContentsMargins(24, 35, 24, 35)
        empty_layout.setSpacing(13)
        empty_layout.addStretch(1)
        symbol = QLabel()
        symbol.setPixmap(icon('history').pixmap(54, 54))
        symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(symbol)
        self.empty_title = make_label('Здесь пока нет анализов', 'FeatureTitle', Qt.AlignmentFlag.AlignCenter)
        empty_layout.addWidget(self.empty_title)
        hint = make_label('Здесь появятся Ваши загруженные фотографии и результаты после первого анализа',
                          'DropSubtitle', Qt.AlignmentFlag.AlignCenter)
        hint.setWordWrap(True)
        self.empty_hint = hint
        empty_layout.addWidget(hint)
        empty_layout.addSpacing(11)
        self.empty_action = make_button('Загрузить фотографию', 'PrimaryButton', 'image')
        self.empty_action.clicked.connect(self._empty_action_clicked)
        empty_layout.addWidget(self.empty_action, 0, Qt.AlignmentFlag.AlignHCenter)
        empty_layout.addStretch(1)
        self.column.addWidget(self.empty)

        self.gallery = QWidget()
        self.gallery.setObjectName('PageCanvas')
        self.grid = QGridLayout(self.gallery)
        self.grid.setContentsMargins(0, 0, 0, 0)
        self.grid.setHorizontalSpacing(13)
        self.grid.setVerticalSpacing(15)
        self.column.addWidget(self.gallery)
        self.more_btn = make_button('Показать ещё', 'SecondaryButton')
        self.more_btn.clicked.connect(self.show_more)
        self.column.addSpacing(20)
        self.column.addWidget(self.more_btn, 0, Qt.AlignmentFlag.AlignHCenter)
        self.column.addStretch(1)

        self._search_timer = QTimer(self)
        self._search_timer.setSingleShot(True)
        self._search_timer.setInterval(180)
        self._search_timer.timeout.connect(self._filter_changed)
        self.search.textChanged.connect(lambda _: self._search_timer.start())
        self.filter.currentIndexChanged.connect(self._filter_changed)
        self.refresh()

    def eventFilter(self, source, event):
        if source is self.canvas and event.type() == QEvent.Type.Resize:
            QTimer.singleShot(0, self._adjust_grid)
        return super().eventFilter(source, event)

    def _filter_changed(self, *_):
        self._limit = self.PAGE_SIZE
        self._selected.clear()
        self.refresh()

    def refresh(self):
        self._records = self.storage.list_records(self.search.text(), self.filter.currentData())
        self._selected &= {r.id for r in self._records}
        self._build_cards()

    def _build_cards(self):
        while self.grid.count():
            item = self.grid.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
        self._cards = []
        visible_records = self._records[:self._limit]
        for record in visible_records:
            card = GalleryCard(record, self.storage.thumbnail_path(record))
            card.checkbox.setChecked(record.id in self._selected)
            card.open_requested.connect(self.open_requested.emit)
            card.delete_requested.connect(lambda record_id: self.delete_requested.emit([record_id]))
            card.selected_changed.connect(self._selected_changed)
            self._cards.append(card)
        self._columns = 0
        self._adjust_grid()
        total = len(self._records)
        self.counter.setText(f'Найдено анализов: {total}')
        if total == 0 and self.storage.count() > 0:
            self.empty_title.setText('Ничего не найдено')
            self.empty_hint.setText('Попробуйте изменить запрос или фильтр')
            self.empty_action.setText('Сбросить фильтры')
        else:
            self.empty_title.setText('Здесь пока нет анализов')
            self.empty_hint.setText('Здесь появятся Ваши загруженные фотографии и результаты после первого анализа')
            self.empty_action.setText('Загрузить фотографию')
        self.empty.setVisible(total == 0)
        self.gallery.setVisible(total > 0)
        self.more_btn.setVisible(total > len(visible_records))
        self.clear_btn.setEnabled(self.storage.count() > 0)
        self._update_selected_button()

    def _adjust_grid(self):
        if not self._cards:
            return
        width = self.canvas.width()
        columns = 3 if width >= 820 else 2 if width >= 550 else 1
        if columns == self._columns:
            return
        self._columns = columns
        for card in self._cards:
            self.grid.removeWidget(card)
        for i, card in enumerate(self._cards):
            self.grid.addWidget(card, i // columns, i % columns)
        for i in range(3):
            self.grid.setColumnStretch(i, 1 if i < columns else 0)

    def _selected_changed(self, record_id: int, selected: bool):
        if selected:
            self._selected.add(record_id)
        else:
            self._selected.discard(record_id)
        self._update_selected_button()

    def _update_selected_button(self):
        self.delete_selected_btn.setEnabled(bool(self._selected))
        self.delete_selected_btn.setText(f'Удалить выбранные ({len(self._selected)})' if self._selected else 'Удалить выбранные')

    def _delete_selected(self):
        if self._selected:
            self.delete_requested.emit(sorted(self._selected))

    def _empty_action_clicked(self):
        if self.storage.count() > 0:
            self.search.clear()
            self.filter.setCurrentIndex(0)
            self._filter_changed()
        else:
            self.go_home.emit()

    def show_more(self):
        self._limit += self.PAGE_SIZE
        self._build_cards()

    def reset_selection(self):
        self._selected.clear()
        self.refresh()
