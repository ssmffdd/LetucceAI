"""Переиспользуемые компоненты первого этапа GUI."""

from pathlib import Path

from PySide6.QtCore import Qt, Signal, QSize
from PySide6.QtGui import QIcon, QImageReader, QPixmap, QPainter, QColor, QPen, QLinearGradient, QImage
from PySide6.QtWidgets import (
    QDialog, QFileDialog, QFrame, QHBoxLayout, QLabel, QPushButton,
    QSizePolicy, QVBoxLayout, QWidget,
)

ASSETS = Path(__file__).resolve().parent.parent / 'assets'
ICON_DIR = ASSETS / 'icons'
ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png'}


def icon(name: str, variant: str = 'green') -> QIcon:
    return QIcon(str(ICON_DIR / f'{name}_{variant}.svg'))


def make_label(text: str, obj_name: str | None = None, align=None) -> QLabel:
    label = QLabel(text)
    if obj_name:
        label.setObjectName(obj_name)
    if align is not None:
        label.setAlignment(align)
    return label


def make_button(text: str, role='SecondaryButton', icon_name=None) -> QPushButton:
    button = QPushButton(text)
    button.setObjectName(role)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setMinimumHeight(49)
    if icon_name:
        icon_size = QSize(20, 20)
        variant = 'gold' if role == 'PrimaryButton' else 'green'
        source_icon = icon(icon_name, variant)
        if role == 'PrimaryButton':
            # Keep the gold icon visible even while the button is disabled.
            gold_pixmap = source_icon.pixmap(icon_size, QIcon.Mode.Normal)
            stable_icon = QIcon()
            stable_icon.addPixmap(gold_pixmap, QIcon.Mode.Normal)
            stable_icon.addPixmap(gold_pixmap, QIcon.Mode.Disabled)
            button.setIcon(stable_icon)
        else:
            button.setIcon(source_icon)
        button.setIconSize(icon_size)
    return button


class GoldRule(QFrame):
    def __init__(self, width=76, parent=None):
        super().__init__(parent)
        self.setFixedSize(width, 3)
        self.setStyleSheet('background: #C5A572; border-radius: 1px;')


class Sidebar(QWidget):
    """Декоративный латук в прежней пропорции без квадратной рамки."""
    navigate = Signal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('Sidebar')
        self.setFixedWidth(250)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(17, 30, 17, 0)
        layout.setSpacing(0)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(8)
        emblem = QLabel()
        emblem.setPixmap(icon('leaf', 'gold').pixmap(QSize(32, 32)))
        emblem.setFixedSize(38, 40)
        brand_row.addWidget(emblem, 0, Qt.AlignmentFlag.AlignVCenter)
        brand = make_label('Lettuce AI', 'BrandTitle')
        brand_row.addWidget(brand)
        brand_row.addStretch(1)
        layout.addLayout(brand_row)
        layout.addSpacing(15)

        separator = QFrame()
        separator.setFixedHeight(1)
        separator.setStyleSheet('background: #4B624C; border: 0;')
        layout.addWidget(separator)
        layout.addSpacing(28)

        self.buttons = {}
        for key, label, icon_name in (
            ('home', 'Главная', 'home'),
            ('history', 'История', 'history'),
            ('about', 'О системе', 'info'),
        ):
            btn = QPushButton(label)
            btn.setObjectName('NavButton')
            btn.setProperty('active', 'false')
            btn.setIcon(icon(icon_name, 'gold'))
            btn.setIconSize(QSize(21, 21))
            btn.setMinimumHeight(51)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.clicked.connect(lambda _checked=False, target=key: self.navigate.emit(target))
            layout.addWidget(btn)
            layout.addSpacing(7)
            self.buttons[key] = btn

        layout.addStretch(1)
        picture = QLabel()
        picture.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignHCenter)
        picture.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        picture.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        picture.setFixedHeight(252)
        photo = QPixmap(str(ASSETS / 'lettuce_cutout.png'))
        if not photo.isNull():
            picture.setPixmap(photo.scaled(
                QSize(248, 249),
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation
            ))
        layout.addWidget(picture, 0, Qt.AlignmentFlag.AlignHCenter)
        self.set_current('home')

    def set_current(self, key):
        for name, button in self.buttons.items():
            button.setProperty('active', 'true' if name == key else 'false')
            button.style().unpolish(button)
            button.style().polish(button)
            button.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        gradient = QLinearGradient(0, 0, self.width(), self.height())
        gradient.setColorAt(0, QColor('#11281D'))
        gradient.setColorAt(0.52, QColor('#1A3625'))
        gradient.setColorAt(1, QColor('#0F251A'))
        painter.fillRect(self.rect(), gradient)

        pen = QPen(QColor(196, 169, 111, 32), 1.2)
        painter.setPen(pen)
        painter.drawEllipse(-160, self.height() - 320, 420, 400)
        painter.drawEllipse(-120, self.height() - 275, 360, 330)
        painter.end()
        super().paintEvent(event)


class PhotoCanvas(QWidget):
    """Paint a real QImage directly; avoids the blank/gray QLabel modal issue."""
    def __init__(self, photo: QPixmap, parent=None):
        super().__init__(parent)
        self._image = photo.toImage().copy()
        self.setMinimumSize(320, 230)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def paintEvent(self, event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        painter.fillRect(self.rect(), QColor('#13291F'))
        if not self._image.isNull():
            from PySide6.QtCore import QRect
            space = self.size() - QSize(24, 24)
            if space.width() > 0 and space.height() > 0:
                fitted = self._image.size().scaled(space, Qt.AspectRatioMode.KeepAspectRatio)
                x = (self.width() - fitted.width()) // 2
                y = (self.height() - fitted.height()) // 2
                painter.drawImage(QRect(x, y, fitted.width(), fitted.height()), self._image)
        painter.end()


class PhotoViewer(QDialog):
    """Enlarged image with the native window X and Escape, no redundant button."""
    def __init__(self, photo: QPixmap, parent=None):
        super().__init__(parent)
        self.setWindowTitle('Просмотр фотографии')
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.setStyleSheet('QDialog {background: #13291F;}')
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(0)
        self.canvas = PhotoCanvas(photo, self)
        layout.addWidget(self.canvas)

        screen = parent.screen() if parent is not None else self.screen()
        if screen is None:
            from PySide6.QtWidgets import QApplication
            screen = QApplication.primaryScreen()
        available = screen.availableGeometry() if screen else None
        max_w = max(420, available.width() - 100) if available else 1060
        max_h = max(320, available.height() - 110) if available else 760
        self.resize(min(1080, max_w), min(790, max_h))
        self.setMinimumSize(380, 280)

    def keyPressEvent(self, event):
        if event.key() == Qt.Key.Key_Escape:
            self.reject()
            event.accept()
            return
        super().keyPressEvent(event)


class NoticeDialog(QDialog):
    """Стилизованное сообщение, вместо стандартного серого окна Windows."""
    def __init__(self, title: str, message: str, parent=None):
        super().__init__(parent)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setWindowFlag(Qt.WindowType.WindowContextHelpButtonHint, False)
        self.setFixedWidth(440)
        content = QVBoxLayout(self)
        content.setContentsMargins(31, 29, 31, 27)
        content.setSpacing(15)
        heading = make_label(title, 'FeatureTitle')
        content.addWidget(heading)
        text = make_label(message)
        text.setWordWrap(True)
        text.setStyleSheet('color: #4F6555; font-size: 15px; line-height: 1.5;')
        content.addWidget(text)
        content.addSpacing(10)
        confirm = make_button('Понятно', 'PrimaryButton')
        confirm.clicked.connect(self.accept)
        content.addWidget(confirm, 0, Qt.AlignmentFlag.AlignRight)
        self.setStyleSheet(
            'QDialog {background: #FBF7EF;}'
            'QPushButton#PrimaryButton { background: #234431; border: 1px solid #C5A572; '
            'color: #FFFFFF; padding: 9px 22px; border-radius: 10px;}'
        )


class DropZone(QFrame):
    """Загрузка JPEG/PNG перетаскиванием или нажатием, без предсказаний."""
    file_requested = Signal()
    file_dropped = Signal(str)
    view_requested = Signal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('DropZone')
        self.setProperty('dragging', 'false')
        self.setAcceptDrops(True)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(290)
        self._image: QPixmap | None = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 28, 24, 27)
        layout.setSpacing(10)

        self.placeholder = QWidget()
        self.placeholder.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        placeholder_layout = QVBoxLayout(self.placeholder)
        placeholder_layout.setContentsMargins(0, 0, 0, 0)
        placeholder_layout.setSpacing(10)
        placeholder_layout.addStretch()
        upload_symbol = QLabel()
        upload_symbol.setPixmap(icon('upload').pixmap(QSize(66, 66)))
        upload_symbol.setAlignment(Qt.AlignmentFlag.AlignCenter)
        placeholder_layout.addWidget(upload_symbol)
        placeholder_layout.addSpacing(7)
        title = make_label('Загрузите фотографию', 'DropTitle', Qt.AlignmentFlag.AlignCenter)
        placeholder_layout.addWidget(title)
        detail = make_label(
            'Перетащите фотографию сюда или нажмите "Выбрать фотографию"',
            'DropSubtitle', Qt.AlignmentFlag.AlignCenter
        )
        detail.setWordWrap(True)
        placeholder_layout.addWidget(detail)
        placeholder_layout.addSpacing(12)
        formats = make_label('Допустимые форматы: JPG и PNG', 'Muted', Qt.AlignmentFlag.AlignCenter)
        placeholder_layout.addWidget(formats)
        placeholder_layout.addStretch()

        self.photo_panel = QWidget()
        self.photo_panel.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        photo_layout = QVBoxLayout(self.photo_panel)
        photo_layout.setContentsMargins(0, 0, 0, 0)
        photo_layout.setSpacing(11)
        self.preview = QLabel()
        self.preview.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview.setMinimumHeight(220)
        self.preview.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        photo_layout.addWidget(self.preview, 1)
        tip = make_label('Нажмите на фотографию, чтобы увеличить', 'Muted', Qt.AlignmentFlag.AlignCenter)
        photo_layout.addWidget(tip)

        from PySide6.QtWidgets import QStackedWidget
        self.stack = QStackedWidget()
        self.stack.addWidget(self.placeholder)
        self.stack.addWidget(self.photo_panel)
        self.stack.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.stack, 1)

    def clear_image(self):
        self._image = None
        self.preview.clear()
        self.stack.setCurrentIndex(0)

    def set_image(self, image: QPixmap, filename: str):
        self._image = image
        self.stack.setCurrentIndex(1)
        self._scale_preview()

    def _scale_preview(self):
        if self._image is None or self._image.isNull():
            return
        avail = QSize(max(100, self.preview.width() - 10), max(100, self.preview.height() - 4))
        scaled = self._image.scaled(
            avail, Qt.AspectRatioMode.KeepAspectRatio,
            Qt.TransformationMode.SmoothTransformation
        )
        self.preview.setPixmap(scaled)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._scale_preview()

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            if self._image is None:
                self.file_requested.emit()
            else:
                self.view_requested.emit()
            event.accept()
            return
        super().mousePressEvent(event)

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if len(urls) == 1 and urls[0].isLocalFile() and \
           Path(urls[0].toLocalFile()).suffix.lower() in ALLOWED_EXTENSIONS:
            event.acceptProposedAction()
            self.setProperty('dragging', 'true')
            self.style().unpolish(self)
            self.style().polish(self)
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self._finish_drag()
        super().dragLeaveEvent(event)

    def dropEvent(self, event):
        self._finish_drag()
        urls = event.mimeData().urls() if event.mimeData().hasUrls() else []
        if len(urls) == 1 and urls[0].isLocalFile():
            self.file_dropped.emit(urls[0].toLocalFile())
            event.acceptProposedAction()
        else:
            event.ignore()

    def _finish_drag(self):
        self.setProperty('dragging', 'false')
        self.style().unpolish(self)
        self.style().polish(self)


def open_image_file(parent) -> str:
    path, _ = QFileDialog.getOpenFileName(
        parent, 'Выбрать фотографию', '',
        'Изображения JPG и PNG (*.jpg *.jpeg *.png)'
    )
    return path


def read_image(path: str) -> QPixmap:
    """Читает реальный файл, а не определяет формат по одному расширению."""
    file_path = Path(path)
    if file_path.suffix.lower() not in ALLOWED_EXTENSIONS:
        raise ValueError('Выберите изображение в формате JPG или PNG.')
    if not file_path.is_file():
        raise ValueError('Не удалось найти выбранную фотографию.')
    reader = QImageReader(str(file_path))
    reader.setAutoTransform(True)
    image = reader.read()
    if image.isNull():
        raise ValueError('Не удалось открыть изображение. Возможно, файл повреждён.')
    return QPixmap.fromImage(image)
