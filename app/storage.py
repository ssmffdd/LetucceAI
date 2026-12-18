"""Локальный архив Lettuce AI: SQLite + неизменённые копии фотографий.

Система хранит свои данные в %LOCALAPPDATA%/LettuceAI на Windows.
При удалении анализа удаляет только внутренние копии, но не файл пользователя.
"""

from __future__ import annotations

from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
import json
import os
import re
import shutil
import sqlite3
import uuid

from PIL import Image, ImageOps

ALLOWED_EXTENSIONS = {'.jpg', '.jpeg', '.png'}
CLASSES = ('lettuce_initial', 'lettuce_middle', 'lettuce_adult', 'not_lettuce')


def default_data_dir() -> Path:
    local = os.environ.get('LOCALAPPDATA')
    if local:
        return Path(local) / 'LettuceAI'
    if os.name == 'nt':
        return Path.home() / 'AppData' / 'Local' / 'LettuceAI'
    return Path(os.environ.get('XDG_DATA_HOME', str(Path.home() / '.local' / 'share'))) / 'LettuceAI'


@dataclass(frozen=True)
class AnalysisRecord:
    id: int
    created_at: datetime
    original_name: str
    image_name: str
    thumbnail_name: str
    class_name: str
    confidence: float
    probabilities: tuple[float, float, float, float]


class Storage:
    def __init__(self, base_dir: Path | None = None):
        self.base_dir = Path(base_dir) if base_dir is not None else default_data_dir()
        self.images_dir = self.base_dir / 'images'
        self.thumbs_dir = self.base_dir / 'thumbnails'
        self.trash_dir = self.base_dir / '.deleting'
        for path in (self.base_dir, self.images_dir, self.thumbs_dir, self.trash_dir):
            path.mkdir(parents=True, exist_ok=True)
        self.db_path = self.base_dir / 'history.db'
        self._initialize()

    def _connect(self):
        conn = sqlite3.connect(str(self.db_path), timeout=15)
        conn.row_factory = sqlite3.Row
        return conn

    def _initialize(self):
        with closing(self._connect()) as conn:
            with conn:
                conn.execute('''
                    CREATE TABLE IF NOT EXISTS analyses (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        created_at TEXT NOT NULL,
                        original_name TEXT NOT NULL,
                        image_name TEXT NOT NULL UNIQUE,
                        thumbnail_name TEXT NOT NULL UNIQUE,
                        class_name TEXT NOT NULL,
                        confidence REAL NOT NULL,
                        probabilities TEXT NOT NULL
                    )
                ''')
                conn.execute('CREATE INDEX IF NOT EXISTS ix_analyses_date ON analyses(created_at DESC)')
        # Если удаление было прервано после успешной фиксации SQLite,
        # временные файлы удаляем. Если запись всё ещё существует, восстанавливаем.
        self._recover_deletions()

    @staticmethod
    def _owned_name(name: str) -> str:
        # Файлы каталога приложения именуются UUID, а не оригинальными путями.
        if not re.fullmatch(r'[0-9a-f]{32}\.(?:jpg|jpeg|png)', name):
            raise ValueError('Недопустимое имя файла в локальном архиве')
        return name

    def image_path(self, rec: AnalysisRecord) -> Path:
        return self.images_dir / self._owned_name(rec.image_name)

    def thumbnail_path(self, rec: AnalysisRecord) -> Path:
        return self.thumbs_dir / self._owned_name(rec.thumbnail_name)

    def save(self, source: Path, prediction, analyzed_at: datetime | None = None) -> AnalysisRecord:
        source = Path(source)
        suffix = source.suffix.lower()
        if suffix not in ALLOWED_EXTENSIONS or not source.is_file():
            raise ValueError('Для сохранения нужна фотография JPG или PNG')
        if prediction.class_name not in CLASSES or len(prediction.probabilities) != 4:
            raise ValueError('Некорректный результат распознавания')
        # Корректная обработка источника: только оригинал пользователя, не переписанный Pillow.
        unique = uuid.uuid4().hex
        image_name = unique + suffix
        thumb_name = unique + '.jpg'
        target = self.images_dir / image_name
        thumb = self.thumbs_dir / thumb_name
        timestamp = (analyzed_at or datetime.now()).replace(microsecond=0)
        try:
            shutil.copy2(source, target)
            with Image.open(target) as file:
                image = ImageOps.exif_transpose(file).convert('RGB')
                image.thumbnail((460, 310), Image.Resampling.LANCZOS)
                image.save(thumb, format='JPEG', quality=86, optimize=True)
            probabilities = tuple(float(p) for p in prediction.probabilities)
            with closing(self._connect()) as conn:
                with conn:
                    cursor = conn.execute('''
                        INSERT INTO analyses (
                            created_at, original_name, image_name, thumbnail_name,
                            class_name, confidence, probabilities
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ''', (timestamp.isoformat(timespec='seconds'), source.name,
                          image_name, thumb_name, prediction.class_name,
                          float(prediction.confidence), json.dumps(probabilities)))
                    record_id = cursor.lastrowid
        except Exception:
            target.unlink(missing_ok=True)
            thumb.unlink(missing_ok=True)
            raise
        return AnalysisRecord(record_id, timestamp, source.name,
                              image_name, thumb_name, prediction.class_name,
                              float(prediction.confidence), probabilities)

    @staticmethod
    def _row_to_record(row):
        return AnalysisRecord(
            id=int(row['id']),
            created_at=datetime.fromisoformat(row['created_at']),
            original_name=row['original_name'],
            image_name=row['image_name'],
            thumbnail_name=row['thumbnail_name'],
            class_name=row['class_name'],
            confidence=float(row['confidence']),
            probabilities=tuple(json.loads(row['probabilities'])),
        )

    def list_records(self, query: str = '', class_name: str | None = None):
        filters, values = [], []
        if query.strip():
            filters.append('original_name LIKE ? ESCAPE \'\\\'')
            escaped = query.strip().replace('\\', '\\\\').replace('%', '\\%').replace('_', '\\_')
            values.append('%' + escaped + '%')
        if class_name in CLASSES:
            filters.append('class_name = ?')
            values.append(class_name)
        sql = 'SELECT * FROM analyses'
        if filters:
            sql += ' WHERE ' + ' AND '.join(filters)
        sql += ' ORDER BY created_at DESC, id DESC'
        with closing(self._connect()) as conn:
            rows = conn.execute(sql, values).fetchall()
        return [self._row_to_record(row) for row in rows]

    def get(self, record_id: int) -> AnalysisRecord | None:
        with closing(self._connect()) as conn:
            row = conn.execute('SELECT * FROM analyses WHERE id = ?', (int(record_id),)).fetchone()
        return self._row_to_record(row) if row is not None else None

    def count(self) -> int:
        with closing(self._connect()) as conn:
            return int(conn.execute('SELECT COUNT(*) FROM analyses').fetchone()[0])

    def _recover_deletions(self):
        # Имена этапного удаления: <UUID>.jpg.<token>.staged
        # Восстановление возможно, если запись SQLite ещё существует.
        with closing(self._connect()) as conn:
            still_used = {r[0] for r in conn.execute('SELECT image_name FROM analyses')}
            still_used |= {r[0] for r in conn.execute('SELECT thumbnail_name FROM analyses')}
        for staged in self.trash_dir.glob('*.staged'):
            parts = staged.name.rsplit('.', 2)
            if len(parts) != 3:
                continue
            original_name = parts[0]
            if original_name in still_used:
                # Префикс i/t в токене указывает исходный каталог.
                kind = parts[1][:1]
                folder = self.thumbs_dir if kind == 't' else self.images_dir
                dest = folder / original_name
                if not dest.exists():
                    staged.replace(dest)
                else:
                    staged.unlink(missing_ok=True)
            else:
                staged.unlink(missing_ok=True)

    def delete_ids(self, record_ids: list[int] | tuple[int, ...]) -> int:
        ids = sorted({int(record_id) for record_id in record_ids if int(record_id) > 0})
        total = 0
        for start in range(0, len(ids), 400):
            total += self._delete_batch(ids[start:start + 400])
        return total

    def _delete_batch(self, ids: list[int]) -> int:
        if not ids:
            return 0
        placeholders = ','.join('?' * len(ids))
        with closing(self._connect()) as conn:
            rows = conn.execute(f'SELECT * FROM analyses WHERE id IN ({placeholders})', ids).fetchall()
        if not rows:
            return 0
        staged = []
        try:
            for row in rows:
                for name, folder, kind in (
                    (row['image_name'], self.images_dir, 'i'),
                    (row['thumbnail_name'], self.thumbs_dir, 't'),
                ):
                    src = folder / self._owned_name(name)
                    if src.is_file():
                        temp = self.trash_dir / (name + '.' + kind + uuid.uuid4().hex + '.staged')
                        src.replace(temp)
                        staged.append((temp, src))
            with closing(self._connect()) as conn:
                with conn:
                    conn.execute(f'DELETE FROM analyses WHERE id IN ({placeholders})', ids)
        except Exception:
            for temp, src in reversed(staged):
                if temp.exists():
                    temp.replace(src)
            raise
        for temp, _ in staged:
            try:
                temp.unlink(missing_ok=True)
            except OSError:
                # При следующем запуске остаток будет очищен.
                pass
        return len(rows)

    def clear(self) -> int:
        return self.delete_ids([rec.id for rec in self.list_records()])
