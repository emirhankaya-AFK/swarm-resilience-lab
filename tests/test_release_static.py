import tempfile,threading,unittest
from pathlib import Path
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from functools import partial
from verify_static import ASSETS,verify
class ReleaseTests(unittest.TestCase):
    def test_exact_content_and_tamper(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp);source=root/"source";served=root/"served";source.mkdir();served.mkdir()
            for name in ASSETS:
                (source/name).write_bytes(name.encode());(served/name).write_bytes(name.encode())
            server=ThreadingHTTPServer(("127.0.0.1",0),partial(SimpleHTTPRequestHandler,directory=str(served)))
            t=threading.Thread(target=server.serve_forever,daemon=True);t.start()
            try:
                url=f"http://127.0.0.1:{server.server_port}/"
                result=verify(source,url);self.assertTrue(result["verified"]);self.assertEqual(len(result["assets"]),6)
                (served/"app.js").write_text("modified")
                with self.assertRaisesRegex(AssertionError,"Deployed file differs"):verify(source,url)
            finally:server.shutdown();server.server_close();t.join()
    def test_unrelated_url_rejected(self):
        with self.assertRaises(ValueError):verify(".","https://example.com/")
