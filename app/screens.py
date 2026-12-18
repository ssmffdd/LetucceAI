"""Страницы Lettuce AI: главная, результат, история и о системе."""

from pathlib import Path
from datetime import datetime

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QLabel, QPushButton, QScrollArea,
    QSizePolicy, QVBoxLayout, QWidget,
)

from .widgets import DropZone, GoldRule, icon, make_button, make_label
from .inference_labels import CLASS_TITLES, STAGE_TITLES


class ScrollingPage(QScrollArea):
    """Страницы прокручиваются, если Windows использует крупный масштаб DPI."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('PageScroll')
        self.setWidgetResizable(True)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFrameShape(QFrame.Shape.NoFrame)

        self.background = QWidget()
        self.background.setObjectName('PageBackground')
        self.outer = QHBoxLayout(self.background)
        self.outer.setContentsMargins(25, 0, 25, 0)
        self.outer.setSpacing(0)
        self.outer.addStretch(1)

        self.canvas = QWidget()
        self.canvas.setMaximumWidth(900)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        self.canvas.setObjectName('PageCanvas')
        self.column = QVBoxLayout(self.canvas)
        self.column.setContentsMargins(0, 30, 0, 40)
        self.column.setSpacing(0)
        self.outer.addWidget(self.canvas, 8)
        self.outer.addStretch(1)
        self.setWidget(self.background)

    def add_header(self, title: str):
        heading = make_label(title, 'PageHeading')
        heading.setWordWrap(True)
        self.column.addWidget(heading)
        self.column.addSpacing(15)
        self.column.addWidget(GoldRule(82), 0, Qt.AlignmentFlag.AlignLeft)
        self.column.addSpacing(34)


class HomePage(ScrollingPage):
    choose_requested = Signal()
    photo_dropped = Signal(str)
    view_requested = Signal()
    analyze_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.add_header('Анализ растения')

        self.drop_zone = DropZone()
        self.drop_zone.file_requested.connect(self.choose_requested.emit)
        self.drop_zone.file_dropped.connect(self.photo_dropped.emit)
        self.drop_zone.view_requested.connect(self.view_requested.emit)
        self.column.addWidget(self.drop_zone, 1)
        self.column.addSpacing(22)

        actions = QHBoxLayout()
        actions.setSpacing(15)
        actions.addStretch(1)
        self.choose_btn = make_button('Выбрать фотографию', 'PrimaryButton', 'folder')
        self.choose_btn.setMinimumWidth(315)
        self.choose_btn.clicked.connect(self.choose_requested.emit)
        actions.addWidget(self.choose_btn)

        self.analyze_btn = make_button('Проанализировать', 'PrimaryButton', 'sparkle')
        self.analyze_btn.setMinimumWidth(255)
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.clicked.connect(self.analyze_requested.emit)
        actions.addWidget(self.analyze_btn)
        actions.addStretch(1)
        self.column.addLayout(actions)

        self.column.addSpacing(24)
        footer = QHBoxLayout()
        footer.addStretch(1)
        shield = QLabel()
        shield.setPixmap(icon('lock').pixmap(19, 19))
        footer.addWidget(shield)
        footer.addSpacing(6)
        footnote = make_label('Фотография останется на Вашем устройстве', 'Muted')
        footer.addWidget(footnote)
        footer.addStretch(1)
        self.column.addLayout(footer)
        self.column.addSpacing(8)

    def set_photo(self, pixmap, filename: str):
        self.drop_zone.set_image(pixmap, filename)
        self.choose_btn.setText('Выбрать другую фотографию')
        self.analyze_btn.setEnabled(True)
        self.analyze_btn.setToolTip('Распознать фотографию с помощью Lettuce AI')


    def reset(self):
        self.drop_zone.clear_image()
        self.choose_btn.setText('Выбрать фотографию')
        self.analyze_btn.setEnabled(False)
        self.analyze_btn.setText('Проанализировать')

    def set_busy(self, busy: bool):
        self.choose_btn.setEnabled(not busy)
        self.analyze_btn.setEnabled(not busy and self.drop_zone._image is not None)
        self.analyze_btn.setText('Анализируем фотографию...' if busy else 'Проанализировать')
        self.drop_zone.setEnabled(not busy)


class AboutPage(ScrollingPage):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.add_header('О системе')

        description = make_label(
            'Lettuce AI распознаёт латук по фотографии и определяет стадию его роста.'
        )
        description.setWordWrap(True)
        description.setStyleSheet('color: #506653; font-size: 17px;')
        self.column.addWidget(description)
        self.column.addSpacing(31)

        row = QHBoxLayout()
        row.setSpacing(18)
        row.addWidget(self._feature(
            'Анализ фотографии',
            'Распознавание латука и стадии роста: начальная, средняя или взрослая.',
            'image'
        ))
        row.addWidget(self._feature(
            'История анализов',
            'Сохранённые фотографии и результаты в одном месте.',
            'history'
        ))
        self.column.addLayout(row)
        self.column.addSpacing(18)
        row2 = QHBoxLayout()
        row2.setSpacing(18)
        row2.addWidget(self._feature(
            'JPG и PNG',
            'Поддерживаемые форматы изображений.',
            'folder'
        ))
        row2.addWidget(self._feature(
            'Локальная работа',
            'Обработка фотографий на Вашем компьютере.',
            'lock'
        ))
        self.column.addLayout(row2)
        self.column.addStretch(1)

    def _feature(self, title, description, glyph):
        card = QFrame()
        card.setObjectName('InfoCard')
        card.setMinimumHeight(145)
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
        content = QVBoxLayout(card)
        content.setContentsMargins(24, 21, 24, 24)
        content.setSpacing(7)
        sym = QLabel()
        sym.setPixmap(icon(glyph).pixmap(26, 26))
        content.addWidget(sym)
        content.addSpacing(5)
        heading = make_label(title, 'FeatureTitle')
        content.addWidget(heading)
        desc = make_label(description, 'CardLabel')
        desc.setWordWrap(True)
        content.addWidget(desc)
        content.addStretch(1)
        return card

class FittedPhoto(QLabel):
    """Фото вписывается целиком, не вытягивается и не обрезается."""
    clicked = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.original = None
        self.setMinimumSize(260, 310)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setStyleSheet('background: #E5E5D9; border-radius: 18px;')
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.setCursor(Qt.CursorShape.PointingHandCursor)

    def set_photo(self, photo: QPixmap):
        self.original = photo
        self._update_pixmap()

    def _update_pixmap(self):
        if self.original is not None and not self.original.isNull():
            size = QSize(max(50, self.width() - 12), max(50, self.height() - 12))
            self.setPixmap(self.original.scaled(
                size, Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._update_pixmap()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.clicked.emit()
            event.accept()
            return
        super().mousePressEvent(event)


class ResultPage(QWidget):
    """Экран результата: кнопки всегда видны, прокручивается только карточка."""
    new_photo_requested = Signal()
    back_home_requested = Signal()
    back_to_history_requested = Signal()
    zoom_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('PageBackground')
        self.from_history = False
        self._layout = QHBoxLayout(self)
        self._layout.setContentsMargins(22, 16, 22, 15)
        self._layout.addStretch(1)

        self.canvas = QWidget()
        self.canvas.setObjectName('PageCanvas')
        self.canvas.setMaximumWidth(1050)
        self.canvas.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        root = QVBoxLayout(self.canvas)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)
        root.addWidget(make_label('Результат анализа', 'PageHeadingSmall'))
        root.addSpacing(9)
        root.addWidget(GoldRule(82), 0, Qt.AlignmentFlag.AlignLeft)
        root.addSpacing(17)

        self.scroll = QScrollArea()
        self.scroll.setObjectName('PageScroll')
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.inner = QWidget()
        self.inner.setObjectName('PageCanvas')
        scroller = QVBoxLayout(self.inner)
        scroller.setContentsMargins(2, 1, 2, 8)
        scroller.setSpacing(0)

        self.content_card = QFrame()
        self.content_card.setObjectName('InfoCard')
        card_row = QHBoxLayout(self.content_card)
        card_row.setContentsMargins(19, 19, 19, 19)
        card_row.setSpacing(24)
        self.photo = FittedPhoto()
        self.photo.setMinimumSize(250, 220)
        self.photo.clicked.connect(self.zoom_requested.emit)
        card_row.addWidget(self.photo, 5)

        info = QWidget()
        info.setObjectName('PageCanvas')
        info.setMinimumWidth(250)
        right = QVBoxLayout(info)
        right.setContentsMargins(0, 8, 0, 5)
        right.setSpacing(12)
        right.addWidget(make_label('РЕЗУЛЬТАТ', 'Muted'))
        self.class_label = make_label('...', 'PageHeadingSmall')
        self.class_label.setWordWrap(True)
        right.addWidget(self.class_label)
        self.stage_label = QLabel('')
        self.stage_label.setStyleSheet(
            'background: #E2E9D4; color: #355A3F; font-size: 15px; '
            'padding: 10px 12px; border-radius: 9px; font-weight: 600;')
        self.stage_label.setWordWrap(True)
        right.addWidget(self.stage_label, 0, Qt.AlignmentFlag.AlignLeft)
        right.addSpacing(9)
        right.addWidget(make_label('Уверенность модели', 'Muted'))
        self.confidence = make_label('...', 'PageHeadingSmall')
        right.addWidget(self.confidence)
        right.addSpacing(4)
        self.more_btn = make_button('Подробнее', 'SecondaryButton', 'eye')
        self.more_btn.clicked.connect(self._toggle_details)
        right.addWidget(self.more_btn, 0, Qt.AlignmentFlag.AlignLeft)

        self.details_box = QFrame()
        self.details_box.setObjectName('InfoCard')
        detail_layout = QVBoxLayout(self.details_box)
        detail_layout.setContentsMargins(16, 13, 16, 13)
        detail_layout.setSpacing(9)
        self.prob_rows = []
        for name in ('Начальная стадия', 'Средняя стадия', 'Взрослая стадия', 'Не латук'):
            row = QHBoxLayout()
            title = make_label(name, 'CardLabel')
            value = make_label('0,0%', 'CardLabel')
            row.addWidget(title, 1)
            row.addWidget(value)
            detail_layout.addLayout(row)
            self.prob_rows.append(value)
        self.file_label = make_label('', 'CardLabel')
        self.file_label.setWordWrap(True)
        detail_layout.addWidget(self.file_label)
        self.time_label = make_label('', 'CardLabel')
        detail_layout.addWidget(self.time_label)
        self.details_box.hide()
        right.addWidget(self.details_box)
        right.addStretch(1)
        card_row.addWidget(info, 5)
        scroller.addWidget(self.content_card, 1)
        scroller.addStretch(1)
        self.scroll.setWidget(self.inner)
        root.addWidget(self.scroll, 1)

        # Фиксированный нижний блок, доступен без прокрутки даже при раскрытых подробностях.
        foot = QVBoxLayout()
        foot.setSpacing(8)
        self.saved_note = make_label('Сохранено в историю', 'Muted')
        self.saved_note.setAlignment(Qt.AlignmentFlag.AlignCenter)
        foot.addWidget(self.saved_note)
        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        self.home_btn = make_button('На главную', 'PrimaryButton', 'home')
        self.home_btn.clicked.connect(self._back)
        self.new_btn = make_button('Новая фотография', 'SecondaryButton', 'image')
        self.new_btn.clicked.connect(self.new_photo_requested.emit)
        self.history_btn = make_button('История', 'SecondaryButton', 'history')
        self.history_btn.clicked.connect(self.back_to_history_requested.emit)
        buttons.addWidget(self.home_btn, 1)
        buttons.addWidget(self.new_btn, 1)
        buttons.addWidget(self.history_btn, 1)
        foot.addLayout(buttons)
        root.addSpacing(9)
        root.addLayout(foot)
        self._layout.addWidget(self.canvas, 8)
        self._layout.addStretch(1)

    def set_result(self, photo: QPixmap, prediction, filename: str,
                   analyzed_at: datetime, from_history: bool = False, saved: bool = True):
        self.from_history = bool(from_history)
        self.photo.set_photo(photo)
        self.class_label.setText(CLASS_TITLES[prediction.class_name])
        is_lettuce = prediction.class_name != 'not_lettuce'
        self.stage_label.setVisible(is_lettuce)
        if is_lettuce:
            self.stage_label.setText(STAGE_TITLES[prediction.class_name])
        self.confidence.setText(self._percent(prediction.confidence))
        for label, probability in zip(self.prob_rows, prediction.probabilities):
            label.setText(self._percent(probability))
        self.file_label.setText('Фотография: ' + filename)
        self.time_label.setText('Дата анализа: ' + analyzed_at.strftime('%d.%m.%Y %H:%M'))
        self.details_box.hide()
        self.more_btn.setText('Подробнее')
        self.saved_note.setText('Сохранено в историю' if saved else 'Не удалось сохранить анализ в историю')
        self.saved_note.setStyleSheet('color: #48684B;' if saved else 'color: #A5483A;')
        self.home_btn.setText('Назад к истории' if from_history else 'На главную')
        self.history_btn.setVisible(not from_history)
        self.scroll.verticalScrollBar().setValue(0)

    @staticmethod
    def _percent(number: float) -> str:
        return f'{number * 100:.1f}%'.replace('.', ',')

    def _back(self):
        if self.from_history:
            self.back_to_history_requested.emit()
        else:
            self.back_home_requested.emit()

    def _toggle_details(self):
        now_visible = not self.details_box.isVisible()
        self.details_box.setVisible(now_visible)
        self.more_btn.setText('Скрыть подробности' if now_visible else 'Подробнее')
