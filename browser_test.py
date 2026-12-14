import json,unittest,os,base64,struct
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
        url=os.environ.get('SWARM_TEST_URL') or f'http://127.0.0.1:{self.server.server_port}/'
        if os.environ.get('SWARM_TEST_URL') and url!='https://emirhankaya-afk.github.io/swarm-resilience-lab/':raise ValueError('Unexpected live test URL')
        response=self.page.goto(url)
        self.assertEqual(response.status,200)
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
    def test_custom_comparison_fault_and_reset(self):
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        expect(self.page.locator('#comparison tr')).to_have_count(3)
        expect(self.page.locator('#completed')).to_have_text('2 / 2')
        self.page.locator('#time').focus();self.page.keyboard.press('End')
        expect(self.page.locator('#robots')).to_contain_text('STOPPED')
        self.page.locator('#reset').click();expect(self.page.locator('#tick')).to_have_text('0 / 6')
        self.page.locator('#custom-fault-robot').fill('')
        self.page.locator('#custom-walls').fill('[[1,1]]')
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        self.assertEqual(self.page.locator('#policy option').count(),3)
    def test_custom_roundtrip(self):
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        self.page.locator('#policy').select_option('2')
        with self.page.expect_download() as d:self.page.locator('#export').click()
        payload=d.value.path().read_bytes()
        self.page.locator('#upload').set_input_files({'name':'roundtrip.json','mimeType':'application/json','buffer':payload})
        expect(self.page.locator('#status')).to_contain_text('Loaded 1 scenario')
        expect(self.page.locator('#completed')).to_have_text('0 / 2')
        self.assertEqual(json.loads(payload)['scenarios'][0]['reports'][2]['completed'],0)
    def test_full_json_roundtrip(self):
        def export():
            with self.page.expect_download() as d:self.page.locator('#export').click()
            return json.loads(d.value.path().read_text())
        def load(payload):
            self.page.locator('#upload').set_input_files({'name':'complete.json','mimeType':'application/json','buffer':json.dumps(payload).encode()})
        original=json.loads((ROOT/'demo.json').read_text())
        original['metadata']={'seed':2026,'notes':['preserve',{'extra':True}]}
        load(original)
        expect(self.page.locator('#scenario option')).to_have_count(4)
        self.page.locator('#scenario').select_option('3')
        self.page.locator('#policy').select_option('1')
        first=export()
        for k,v in original.items():self.assertEqual(first[k],v)
        self.assertEqual(first['selected_scenario'],3)
        self.assertEqual(first['selected_policy'],'priority')
        self.page.locator('#scenario').select_option('0')
        load(first)
        expect(self.page.locator('#scenario')).to_have_value('3')
        expect(self.page.locator('#policy')).to_have_value('1')
        self.assertEqual(export(),first)
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        custom=export()
        load(custom)
        expect(self.page.locator('#status')).to_contain_text('Loaded 1 scenario')
        self.assertEqual(export(),custom)
    def test_custom_invalid(self):
        self.page.locator('#custom-walls').fill('[[0,0]]')
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_contain_text('Rejected:',timeout=12000)
        expect(self.page.locator('#completed')).to_have_text('2 / 2')
    def test_keyboard_custom_and_export(self):
        self.page.locator('#calculate').focus();self.page.keyboard.press('Enter')
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        self.page.locator('#time').focus();self.page.keyboard.press('End')
        self.page.locator('#reset').focus();self.page.keyboard.press('Enter')
        expect(self.page.locator('#tick')).to_have_text('0 / 6')
        self.page.locator('#export').focus()
        with self.page.expect_download() as d:self.page.keyboard.press('Enter')
        self.assertEqual(json.loads(d.value.path().read_text())['schema_version'],1)
    def test_transient_canvas_size(self):
        self.page.locator('#map').evaluate("c=>c.style.display='none'")
        self.page.locator('#reset').click()
        self.page.locator('#map').evaluate("c=>c.style.display='block'")
        expect(self.page.locator('#map')).to_be_visible()
        self.page.locator('#reset').click()
        self.assertTrue(self.page.locator('#map').evaluate('c=>c.width>16&&c.height>16&&c.getContext("2d").getImageData(0,0,c.width,c.height).data.some((v,i)=>i%4===3&&v>0)'))
    def test_oversized_import(self):
        self.page.locator('#upload').set_input_files({'name':'oversized.json','mimeType':'application/json','buffer':b' '*5000001})
        expect(self.page.locator('#status')).to_contain_text('Maximum file size')
        expect(self.page.locator('#completed')).to_have_text('2 / 2')
    def test_mobile_interactive(self):
        self.page.set_viewport_size({'width':375,'height':812})
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        self.page.locator('#time').focus();self.page.keyboard.press('End')
        expect(self.page.locator('#robots')).to_contain_text('STOPPED')
        self.page.locator('#reset').click()
        expect(self.page.locator('#tick')).to_have_text('0 / 6')
        self.assertLessEqual(self.page.evaluate('document.documentElement.scrollWidth'),375)
    def test_custom_endpoints(self):
        self.page.locator('#custom-width').fill('4')
        self.page.locator('#custom-height').fill('4')
        self.page.locator('#custom-starts').fill('[[0,0],[0,3]]')
        self.page.locator('#custom-tasks').fill('[[3,0],[3,3]]')
        self.page.locator('#custom-fault-robot').fill('')
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        expect(self.page.locator('#completed')).to_have_text('2 / 2')
        expect(self.page.locator('#robots')).to_contain_text('(0, 3)')
    def test_keyboard_tab_workflow(self):
        def tab_to(target):
            for _ in range(50):
                if self.page.evaluate('document.activeElement.id')==target:return
                self.page.keyboard.press('Tab')
            self.fail('Control unreachable using Tab: '+target)
        tab_to('calculate');self.page.keyboard.press('Enter')
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        tab_to('time');self.page.keyboard.press('End')
        expect(self.page.locator('#robots')).to_contain_text('STOPPED')
        tab_to('reset');self.page.keyboard.press('Enter')
        expect(self.page.locator('#tick')).to_have_text('0 / 6')
        tab_to('export')
        with self.page.expect_download() as d:self.page.keyboard.press('Enter')
        self.assertEqual(json.loads(d.value.path().read_text())['schema_version'],1)
    def test_actual_ui_screenshot(self):
        self.page.locator('#calculate').click()
        expect(self.page.locator('#editor-status')).to_have_text('Computed locally: all three policies.',timeout=12000)
        self.page.locator('#time').focus();self.page.keyboard.press('End')
        image=self.page.screenshot(path=str(ROOT/'swarm-interface.png'),full_page=True)
        w,h=struct.unpack('>II',image[16:24])
        encoded=base64.b64encode(image).decode('ascii')
        labels=[('custom-width','1  Custom map and endpoints'),('calculate','2  Local comparison'),('map','3  Mission replay'),('robots','4  Robot state and energy'),('comparison','5  Policy results')]
        annotations=[]
        for id,label in labels:
            box=self.page.locator('#'+id).evaluate('(e)=>{const r=e.getBoundingClientRect();return {x:r.x+window.scrollX,y:r.y+window.scrollY}}')
            y=max(30,min(h-20,box['y']+12))
            annotations.append(f'<path d="M {w+8} {y} H {max(5,box["x"]):.1f}" stroke="#b45309" stroke-width="2" fill="none"/><text x="{w+16}" y="{y-5}" font-family="sans-serif" font-size="16" fill="#172033">{label}</text>')
        svg=f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w+320}" height="{h}" viewBox="0 0 {w+320} {h}"><rect width="100%" height="100%" fill="white"/><image width="{w}" height="{h}" href="data:image/png;base64,{encoded}"/>{"".join(annotations)}</svg>'
        (ROOT/'swarm-interface-annotated.svg').write_text(svg)
if __name__=='__main__':unittest.main(verbosity=2)
