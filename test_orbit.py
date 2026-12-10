import json
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from orbit import Store, parse

BASE = "https://example.org/"
RSS = b"<rss><channel><item><guid>A</guid><title>Old</title></item><item><guid>A</guid><title>New</title><link>https://example.org/a#part</link></item></channel></rss>"
ATOM = b'<feed xmlns="http://www.w3.org/2005/Atom"><entry><id>A</id><title>Atom</title><link href="/x"/><published>2026-01-01T01:00:00+01:00</published><summary>&lt;b&gt;text&lt;/b&gt;</summary></entry></feed>'

class OrbitTests(unittest.TestCase):
    def test_formats(self):
        rss=parse(RSS,BASE)
        self.assertEqual(len(rss),1)
        self.assertEqual((rss[0]["title"],rss[0]["published"],rss[0]["url"]),("New",None,BASE+"a"))
        atom=parse(ATOM,BASE)[0]
        self.assertEqual((atom["published"],atom["summary"],atom["url"]),("2026-01-01T00:00:00+00:00","text",BASE+"x"))
    def test_reject_invalid_xml(self):
        with self.assertRaises(ValueError): parse(b"<!DOCTYPE rss><rss/>",BASE)
    def test_snapshot_recovery(self):
        with tempfile.TemporaryDirectory() as folder:
            path=Path(folder)/"orbit.sqlite"
            sources=[dict(id="s",name="Example",category="test",enabled=True,interval=60,url=BASE)]
            store=Store(sources,path)
            src=sources[0]
            with store.db() as db: db.execute("INSERT INTO feeds(id,version,attempt,success,failures,items) VALUES('s',2,0,NULL,0,'[]')")
            with patch("orbit.fetch",return_value=parse(ATOM,BASE)): store.refresh(src,2)
            with patch("orbit.fetch",return_value=parse(RSS,BASE)): store.refresh(src,1)
            self.assertEqual(store.snapshot()["items"][0]["title"],"Atom")
            with patch("orbit.fetch",side_effect=TimeoutError): store.refresh(src,2)
            snap=store.snapshot()
            self.assertTrue(snap["sources"][0]["stale"])
            self.assertEqual(snap["sources"][0]["error"],"连接超时")
            self.assertEqual(len(snap["items"]),1)
            backup=Path(folder)/"copy.sqlite"
            shutil.copyfile(path,backup)
            self.assertEqual(Store(sources,backup).snapshot()["items"],snap["items"])
            with patch("orbit.fetch",return_value=parse(RSS,BASE)): store.refresh(src,2)
            self.assertFalse(store.snapshot()["sources"][0]["stale"])
            self.assertEqual(len(store.snapshot()["items"]),1)
