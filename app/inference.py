"""Точная предобработка и CNN из обучающей тетради Lettuce AI.

Внимание: принимает только наш собственный доверенный checkpoint эпохи 20.
Никакие внешние модели или внешние сервисы не используются.
"""

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps
from torch import nn

PROJECT_ROOT = Path(__file__).resolve().parent.parent
CHECKPOINT_PATH = PROJECT_ROOT / 'models' / 'lettuce_cnn_candidate_epoch20.pth'
CLASSES = ('lettuce_initial', 'lettuce_middle', 'lettuce_adult', 'not_lettuce')
LABELS = {
    'lettuce_initial': 'Начальная стадия',
    'lettuce_middle': 'Средняя стадия',
    'lettuce_adult': 'Взрослая стадия',
    'not_lettuce': 'Не латук',
}
IMAGE_SIZE = 224


def conv_block(in_channels: int, out_channels: int):
    return nn.Sequential(
        nn.Conv2d(in_channels, out_channels, 3, padding=1),
        nn.BatchNorm2d(out_channels),
        nn.ReLU(inplace=True),
        nn.Conv2d(out_channels, out_channels, 3, padding=1),
        nn.BatchNorm2d(out_channels),
        nn.ReLU(inplace=True),
        nn.MaxPool2d(2),
    )


class LettuceCNN(nn.Module):
    def __init__(self, num_classes: int = 4):
        super().__init__()
        self.features = nn.Sequential(
            conv_block(3, 32),
            conv_block(32, 64),
            conv_block(64, 128),
            conv_block(128, 256),
        )
        self.classifier = nn.Sequential(
            nn.AdaptiveAvgPool2d((1, 1)),
            nn.Flatten(),
            nn.Dropout(0.35),
            nn.Linear(256, num_classes),
        )

    def forward(self, image):
        return self.classifier(self.features(image))


def preprocess(path: str | Path) -> torch.Tensor:
    """EXIF transpose → RGB → ImageOps.pad(224) → ToTensor → Normalize(0.5).

    Поведение эквивалентно torchvision.transforms.ToTensor() и Normalize,
    использованным при обучении, без необходимости устанавливать torchvision.
    """
    with Image.open(path) as source:
        image = ImageOps.exif_transpose(source).convert('RGB')
        image = ImageOps.pad(
            image, (IMAGE_SIZE, IMAGE_SIZE),
            method=Image.Resampling.LANCZOS, color=(114, 114, 114),
        )
        data = np.asarray(image, dtype=np.uint8).copy()
    image_tensor = torch.from_numpy(data).permute(2, 0, 1).float().div_(255.0)
    image_tensor.sub_(0.5).div_(0.5)
    return image_tensor.unsqueeze(0)


@dataclass(frozen=True)
class Prediction:
    class_name: str
    confidence: float
    probabilities: tuple[float, float, float, float]


class LettucePredictor:
    """Модель загружается один раз, обрабатывает фотографии на CPU."""
    def __init__(self, checkpoint_path: Path = CHECKPOINT_PATH):
        path = Path(checkpoint_path)
        if not path.is_file():
            raise FileNotFoundError(
                'Файл модели не найден. Поместите скачанный файл '
                'lettuce_cnn_candidate_epoch20.pth в папку models рядом с main.py.'
            )

        # Читаем только созданный нами и доверенный checkpoint, не произвольные .pth из интернета.
        try:
            checkpoint = torch.load(path, map_location='cpu', weights_only=True)
        except Exception as exc:
            # В некоторых версиях PyTorch веса и история checkpoint могут
            # содержать NumPy объекты и требовать weights_only=False.
            # Разрешаем только локальную доверенную модель, скачанную из собственного Colab.
            try:
                checkpoint = torch.load(path, map_location='cpu', weights_only=False)
            except Exception as second_exc:
                raise ValueError('Не удалось прочитать файл модели. Проверьте скачанный checkpoint.') from second_exc

        if not isinstance(checkpoint, dict):
            raise ValueError('Неверный формат checkpoint: ожидался словарь PyTorch.')
        if checkpoint.get('epoch') != 20:
            raise ValueError('Выбранная модель должна быть сохранена после 20-й эпохи.')
        if tuple(checkpoint.get('classes', [])) != CLASSES:
            raise ValueError('Порядок классов модели не совпадает с Lettuce AI.')
        if checkpoint.get('image_size') != IMAGE_SIZE:
            raise ValueError('Ожидался размер входного изображения 224 × 224.')
        if 'model_state_dict' not in checkpoint:
            raise ValueError('В checkpoint отсутствуют обученные параметры модели.')

        self.model = LettuceCNN().cpu()
        self.model.load_state_dict(checkpoint['model_state_dict'], strict=True)
        self.model.eval()

    def predict(self, path: str | Path) -> Prediction:
        tensor = preprocess(path)
        with torch.inference_mode():
            scores = self.model(tensor)
            probabilities = torch.softmax(scores, dim=1)[0].tolist()
        index = max(range(4), key=probabilities.__getitem__)
        return Prediction(
            class_name=CLASSES[index],
            confidence=float(probabilities[index]),
            probabilities=tuple(float(p) for p in probabilities),
        )
