import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import abvx_companion as core


class Storage(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)

    def test_backup_collision(self):
        notes = self.root / 'notes'
        notes.mkdir()
        dest = self.root / 'backup'
        for value in ('first', 'second', 'first'):
            (notes / 'A.TXT').write_text(value)
            core.pull_notes(self.root, dest)
        self.assertEqual(sorted(p.read_text() for p in dest.iterdir()), ['first', 'second'])

    def test_incremental_and_recovery(self):
        def row(name):
            path = self.root / name
            path.write_text(name)
            return path, name + '|en|Author', core.file_sha256(path)
        a, b = row('A'), row('B')
        publish = lambda rows: core.publish_rows(self.root, 'books', rows)
        publish([a])
        with patch.object(core, 'atomic_copy', wraps=core.atomic_copy) as copy:
            publish([a])
            self.assertEqual(copy.call_count, 0)
            publish([a, b])
            self.assertEqual(copy.call_count, 1)
        publish([b])
        books = self.root / 'books'
        index = books / 'BOOKS.IDX'
        self.assertEqual(index.read_text().strip().split('|')[-1], b[2].hex())
        index.unlink()
        next((books / '.abvx-retired').iterdir()).write_text('broken')
        with self.assertRaisesRegex(RuntimeError, 'Recovery payload mismatch'):
            publish([a])
        self.assertFalse(index.exists())


if __name__ == '__main__':
    unittest.main()
