"""Lettuce AI v0.6: интерфейс PySide6, собственная CNN и история SQLite."""

import sys

try:
    from PySide6.QtWidgets import QApplication
    from PySide6.QtCore import Qt
except ModuleNotFoundError:
    print('Не установлен PySide6. Сначала выполните: python -m pip install -r requirements.txt')
    raise SystemExit(1)

from app.window import MainWindow


def main():
    application = QApplication(sys.argv)
    application.setApplicationName('Lettuce AI')
    application.setOrganizationName('LettuceAI')
    # Qt 6 автоматически учитывает масштаб Windows и DPI.
    application.setStyle('Fusion')
    window = MainWindow()
    window.show()
    return application.exec()


if __name__ == '__main__':
    raise SystemExit(main())
