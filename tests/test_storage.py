"""Не требуют PySide6: проверяют настоящее сохранение и удаление файлов."""

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app.storage import Storage


class StorageTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.source = self.root / 'image_a.png'
        Image.new('RGB', (480, 300), '#3A993E').save(self.source)
        self.storage = Storage(self.root / 'data')
        self.prediction = SimpleNamespace(
            class_name='lettuce_middle', confidence=0.768,
            probabilities=(0.12, 0.768, 0.08, 0.032),
        )

    def test_save_reload_and_delete(self):
        record = self.storage.save(self.source, self.prediction)
        self.assertEqual(self.storage.count(), 1)
        self.assertTrue(self.storage.image_path(record).exists())
        self.assertTrue(self.storage.thumbnail_path(record).exists())
        self.assertEqual(self.storage.image_path(record).read_bytes(), self.source.read_bytes())
        reopened = Storage(self.root / 'data')
        found = reopened.list_records()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].class_name, 'lettuce_middle')
        self.assertAlmostEqual(found[0].confidence, 0.768)
        self.assertEqual(reopened.delete_ids([record.id]), 1)
        self.assertFalse(self.storage.image_path(record).exists())
        self.assertFalse(self.storage.thumbnail_path(record).exists())
        self.assertTrue(self.source.exists(), 'Нельзя удалять исходник пользователя')

    def test_search_filter_and_clear(self):
        for _ in range(3):
            self.storage.save(self.source, self.prediction)
        self.assertEqual(len(self.storage.list_records('image_a')), 3)
        self.assertEqual(len(self.storage.list_records('missing')), 0)
        self.assertEqual(len(self.storage.list_records(class_name='not_lettuce')), 0)
        self.assertEqual(self.storage.clear(), 3)
        self.assertEqual(self.storage.count(), 0)

    def test_file_recovered_if_app_stopped_during_delete(self):
        rec = self.storage.save(self.source, self.prediction)
        original = self.storage.image_path(rec)
        moved = self.storage.trash_dir / (rec.image_name + '.i' + '0' * 32 + '.staged')
        original.replace(moved)
        reopened = Storage(self.root / 'data')
        self.assertTrue(reopened.image_path(rec).exists())
        self.assertFalse(moved.exists())

    def test_invalid_result_never_copies_file(self):
        bad = SimpleNamespace(class_name='unknown', confidence=1.0, probabilities=(1.0,))
        with self.assertRaises(ValueError):
            self.storage.save(self.source, bad)
        self.assertEqual(len(list(self.storage.images_dir.iterdir())), 0)


if __name__ == '__main__':
    unittest.main()
