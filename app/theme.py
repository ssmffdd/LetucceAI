"""Цвета и стили Lettuce AI. Всё оформление выполнено средствами Qt."""

EMERALD = '#142B20'
EMERALD_2 = '#244431'
EMERALD_3 = '#36563A'
CREAM = '#F7F1E7'
CREAM_LIGHT = '#FCF8F1'
GOLD = '#C5A572'
TEXT = '#1D3427'
MUTED = '#718073'

STYLE = r'''
QWidget {
    font-family: "Segoe UI", "Arial";
    font-size: 13px;
    color: #1D3427;
}
QMainWindow, QWidget#RootShell { background: #142B20; }
QWidget#ContentSurface {
    background: qlineargradient(x1:0, y1:0, x2:1, y2:1,
        stop:0 #FBF7EF, stop:0.65 #F6EFE3, stop:1 #EEE5D6);
}
QScrollArea#PageScroll { border: none; background: transparent; }
QWidget#PageBackground, QWidget#PageCanvas { background: transparent; }
QLabel#PageHeading {
    font-family: "Georgia", "Times New Roman";
    font-size: 43px;
    font-weight: normal;
    color: #183527;
}
QLabel#PageHeadingSmall {
    font-family: "Georgia", "Times New Roman";
    font-size: 37px;
    font-weight: normal;
    color: #183527;
}
QLabel#BrandTitle {
    font-family: "Georgia", "Times New Roman";
    font-size: 25px;
    font-weight: normal;
    color: #EAD3A7;
}
QLabel#BrandTiny {
    color: #BAA77A;
    font-size: 9px;
    font-weight: 600;
    letter-spacing: 1px;
}
QPushButton#NavButton {
    text-align: left;
    padding: 11px 16px;
    border: 1px solid transparent;
    border-radius: 12px;
    background: transparent;
    color: #E6E9DF;
    font-size: 14px;
}
QPushButton#NavButton:hover {
    background: #2C4A37;
}
QPushButton#NavButton[active="true"] {
    background: #37583E;
    border: 1px solid #536E52;
    color: #FFFFFF;
    font-weight: 600;
}
QPushButton#PrimaryButton {
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #365F40, stop:1 #1C3B29);
    color: #F7F1E7;
    border: 1px solid #C2A06D;
    border-radius: 15px;
    font-weight: 600;
    padding: 13px 22px;
    min-height: 22px;
}
QPushButton#PrimaryButton:hover { background: #345941; border-color: #DFC48F; }
QPushButton#PrimaryButton:pressed { background: #173527; }
QPushButton#PrimaryButton:disabled {
    background: #304D3A;
    color: #F7F1E7;
    border: 1px solid #AA956C;
}
QPushButton#SecondaryButton {
    background: #FCF9F3;
    border: 1px solid #CDBD9E;
    color: #203D2A;
    border-radius: 15px;
    font-weight: 600;
    padding: 13px 22px;
    min-height: 22px;
}
QPushButton#SecondaryButton:hover { background: #EFE6D6; border-color: #BBA078; }
QPushButton#SecondaryButton:pressed { background: #E8DECE; }
QPushButton#TextButton {
    color: #315940;
    background: transparent;
    border: none;
    text-decoration: underline;
    padding: 5px;
}
QPushButton#TextButton:hover { color: #183D29; }
QFrame#DropZone {
    border: 1.5px dashed #BEAD8C;
    border-radius: 23px;
    background: #FBF8F1;
}
QFrame#DropZone[dragging="true"] {
    background: #E9EEDD;
    border: 2px dashed #52775A;
}
QLabel#DropTitle {
    font-family: "Georgia", "Times New Roman";
    color: #243D2D;
    font-size: 23px;
}
QLabel#DropSubtitle { color: #526553; font-size: 15px; }
QLabel#Muted { color: #536655; font-size: 14px; }
QLabel#FeatureTitle {
    font-family: "Georgia", "Times New Roman";
    font-size: 21px;
    color: #24402E;
}
QLabel#CardLabel { color: #536554; font-size: 14px; }
QFrame#InfoCard {
    border: 1px solid #E1D8C8;
    border-radius: 16px;
    background: #FCF9F2;
}
QScrollBar:vertical {
    background: transparent;
    width: 10px;
    margin: 3px 1px;
}
QScrollBar::handle:vertical {
    background: #CFCCBC;
    border-radius: 5px;
    min-height: 32px;
}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: none; }
QDialog { background: #FBF7EF; }
'''

STYLE += r'''
QFrame#GalleryCard {
    background: #FCF9F2;
    border: 1px solid #DCD0BB;
    border-radius: 17px;
}
QLabel#GalleryCardTitle {
    font-family: "Georgia", "Times New Roman";
    font-size: 18px;
    color: #233D2B;
    border: none;
}
QLabel#GalleryMeta {
    color: #596E5E;
    font-size: 12px;
    border: none;
}
QPushButton#GalleryThumbnail {
    color: #65796B;
    background: #E9E8DD;
    border: 0px;
    border-radius: 11px;
    padding: 0px;
}
QPushButton#GalleryThumbnail:hover { border: 1px solid #C5A572; }
QPushButton#SmallDeleteButton {
    background: #F7F1E7;
    color: #855449;
    border: 1px solid #D6BCA7;
    border-radius: 8px;
    min-height: 23px;
    padding: 2px 8px;
    font-size: 12px;
}
QPushButton#SmallDeleteButton:hover { background: #F2E0D9; }
QCheckBox#GallerySelect { color: #4B624C; font-size: 12px; spacing: 5px; }
QCheckBox#GallerySelect::indicator { width: 15px; height: 15px; }
QLineEdit#HistorySearch, QComboBox#HistoryFilter {
    background: #FCF9F3;
    border: 1px solid #D6C7AB;
    border-radius: 12px;
    color: #243E2D;
    padding: 8px 13px;
    font-size: 14px;
}
QLineEdit#HistorySearch:focus, QComboBox#HistoryFilter:focus { border: 1px solid #B69B68; }
QComboBox#HistoryFilter::drop-down { border: 0; width: 21px; }
QComboBox QAbstractItemView {
    background: #FCF9F3;
    color: #243E2D;
    selection-background-color: #DDE8D6;
    selection-color: #193D28;
}
'''
