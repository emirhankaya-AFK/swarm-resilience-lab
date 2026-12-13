import json,unittest
from functools import partial
from http.server import SimpleHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright,expect
ROOT=Path(__file__).resolve().parent
class BrowserTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server=ThreadingHTTPServer(('127.0.0.1',0),partial(SimpleHTTPRequestHandler,directory=str(ROOT)))
        Thread(target=cls.server.serve_forever,daemon=True).start()
        cls.p=sync_playwright().start();cls.browser=cls.p.chromium.launch()
    @classmethod
    def tearDownClass(cls):
        cls.browser.close();cls.p.stop();cls.server.shutdown();cls.server.server_close()
    def setUp(self):
        self.context=self.browser.new_context(accept_downloads=True,viewport={'width':1280,'height':900})
        self.addCleanup(self.context.close);self.page=self.context.new_page();self.errors=[]
        self.page.on('pageerror',lambda e:self.errors.append(str(e)))
        self.page.goto(f'http://127.0.0.1:{self.server.server_port}/')
        expect(self.page.locator('#completed')).to_have_text('2 / 2')
    def tearDown(self):self.assertEqual(self.errors,[])
    def test_policy(self):
        self.page.locator('#policy').select_option('2');expect(self.page.locator('#completed')).to_have_text('0 / 2');expect(self.page.locator('#outcome')).to_have_text('fault stop')
    def test_seek(self):
        self.page.locator('#time').focus();self.page.keyboard.press('End');expect(self.page.locator('#tick')).to_have_text('6 / 6');expect(self.page.locator('#robots')).to_contain_text('STOPPED');expect(self.page.locator('#events')).to_contain_text('task reassigned')
    def test_play(self):
        self.page.locator('#play').click();expect(self.page.locator('#tick')).not_to_have_text('0 / 6');self.page.locator('#play').click();expect(self.page.locator('#play')).to_have_text('Play')
    def test_import(self):
        self.page.locator('#upload').set_input_files(str(ROOT/'demo.json'));expect(self.page.locator('#scenario option')).to_have_count(4);self.page.locator('#scenario').select_option('3');expect(self.page.locator('#completed')).to_have_text('1 / 2')
    def test_invalid_import(self):
        self.page.locator('#upload').set_input_files({'name':'bad.json','mimeType':'application/json','buffer':b'{}'});expect(self.page.locator('#status')).to_contain_text('Import rejected');expect(self.page.locator('#completed')).to_have_text('2 / 2')
    def test_export(self):
        with self.page.expect_download() as d:self.page.locator('#export').click()
        self.assertEqual(json.loads(d.value.path().read_text())['report']['completed'],2)
    def test_mobile(self):
        for width in (320,375,768):
            self.page.set_viewport_size({'width':width,'height':812});expect(self.page.locator('#play')).to_be_visible();self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),width)
    def test_canvas(self):self.assertTrue(self.page.locator('#map').evaluate('c=>c.width>0&&c.getContext("2d").getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>0)'))
if __name__=='__main__':unittest.main(verbosity=2)
