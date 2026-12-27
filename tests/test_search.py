import unittest
import sqlite3
from pathlib import Path
from tempfile import TemporaryDirectory
from local_markdown_search.cli import index,search,fts_query,SearchError

class LocalSearchTests(unittest.TestCase):
    def setUp(self):
        self.tmp=TemporaryDirectory();self.home=Path(self.tmp.name);self.root=self.home/"notes";self.root.mkdir();self.db=self.home/"db.sqlite"
        (self.root/"a.md").write_text("# Coffee\nFresh coffee beans and hot water.",encoding="utf-8")
        (self.root/"b.md").write_text("# Travel\nPack camera and water bottle.",encoding="utf-8")
    def tearDown(self):self.tmp.cleanup()
    def test_index_and_search(self):
        self.assertEqual(index(self.root,self.db)["indexed"],2)
        self.assertEqual(search(self.db,"coffee")[0]["title"],"Coffee")
    def test_multiword(self):
        index(self.root,self.db);self.assertEqual(len(search(self.db,"coffee water")),1)
    def test_phrase(self):
        index(self.root,self.db);self.assertEqual(len(search(self.db,"fresh coffee",phrase=True)),1)
        self.assertEqual(search(self.db,"beans coffee",phrase=True),[])
    def test_safe_query(self):self.assertEqual(fts_query("coffee OR water"),'"coffee" AND "OR" AND "water"')
    def test_no_words(self):
        with self.assertRaises(SearchError):fts_query("**")
    def test_incremental(self):
        index(self.root,self.db);self.assertEqual(index(self.root,self.db)["unchanged"],2)
        (self.root/"a.md").write_text("# Changed\nBanana",encoding="utf-8")
        self.assertEqual(index(self.root,self.db)["indexed"],1)
        self.assertEqual(search(self.db,"coffee"),[]);self.assertEqual(len(search(self.db,"banana")),1)
    def test_removed(self):
        index(self.root,self.db);(self.root/"a.md").unlink()
        self.assertEqual(index(self.root,self.db)["removed"],1)
        self.assertEqual(search(self.db,"coffee"),[])
    def test_hidden(self):
        (self.root/".secret.md").write_text("hidden word",encoding="utf-8")
        self.assertEqual(index(self.root,self.db)["indexed"],2)
    def test_root_guard(self):
        index(self.root,self.db);other=self.home/"other";other.mkdir()
        with self.assertRaises(SearchError):index(other,self.db)
    def test_limit_guard(self):
        index(self.root,self.db)
        with self.assertRaises(SearchError):search(self.db,"water",101)
    def test_missing_db(self):
        with self.assertRaises(SearchError):search(self.db,"water")

    def test_unrelated_database_guard(self):
        with sqlite3.connect(self.db) as conn:
            conn.execute("CREATE TABLE unrelated (value TEXT)")
        with self.assertRaises(SearchError):index(self.root,self.db)
        with sqlite3.connect(self.db) as conn:
            self.assertEqual(conn.execute("SELECT name FROM sqlite_master WHERE type='table'").fetchall(),[("unrelated",)])
