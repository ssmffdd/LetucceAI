"""Inference on a worker thread: the Qt GUI remains responsive on Windows CPU."""
from pathlib import Path
from PySide6.QtCore import QThread, Signal


class AnalysisWorker(QThread):
    success = Signal(object, object)  # predictor instance and prediction
    failure = Signal(str)

    def __init__(self, path: Path, predictor=None, parent=None):
        super().__init__(parent)
        self.path = Path(path)
        self.predictor = predictor

    def run(self):
        try:
            from .inference import LettucePredictor
            predictor = self.predictor if self.predictor is not None else LettucePredictor()
            prediction = predictor.predict(self.path)
            self.success.emit(predictor, prediction)
        except Exception as exc:
            self.failure.emit(str(exc))
