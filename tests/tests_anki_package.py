#!/usr/bin/env python3

import sqlite3
import sys
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent.parent
sys.path.append(str(ROOT / "src"))

from md2anki.cli import parse_cli_args
from md2anki.main import main


class TestAnkiPackage(unittest.TestCase):
    def test_subdeck_note_tags(self):
        example = ROOT / "examples" / "subdeck_example.md"
        with TemporaryDirectory() as directory:
            package = Path(directory) / "subdecks.apkg"
            args = parse_cli_args(
                [str(example), "-o-anki", str(package), "-o-md", "none"]
            )
            self.assertEqual(main(args), 0)
            with ZipFile(package) as archive:
                collection = archive.extract("collection.anki2", directory)
            with closing(sqlite3.connect(collection)) as db:
                rows = db.execute(
                    "SELECT notes.guid, cards.did, notes.tags FROM notes "
                    "JOIN cards ON cards.nid = notes.id"
                ).fetchall()

        expected = {
            750441971: {"global_tag"},
            406542328: {"global_tag", "subdeck_tag_1"},
            406541128: {"global_tag", "subdeck_tag_2"},
            406641128: {"global_tag", "subdeck_tag_2", "subdeck_subdeck_tag"},
        }
        self.assertCountEqual(
            [deck_id for _, deck_id, _ in rows],
            [750441971, 406542328, 750441971, 406541128, 406641128, 406541128],
        )
        for guid, deck_id, tags in rows:
            with self.subTest(guid=guid, deck_id=deck_id):
                self.assertEqual(set(tags.split()), expected[deck_id])
        self.assertEqual(len({guid for guid, _, _ in rows}), len(rows))
