"""Browser integration smoke test using an Obsidian API double, not Obsidian itself."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, shutil
ROOT = Path(__file__).resolve().parents[1]
MAIN = (ROOT / 'dist/minimal-notes-v4/main.js').read_text()
CSS = (ROOT / 'styles.css').read_text()
MOCK = r'''
window.disk=null; window.notices=[]; window.savedWrites=0;window.files=new Map();
class TFile {constructor(path,body){this.path=path;this.name=path.split('/').pop();this.body=body;this.stat={mtime:Date.now()}}}
class TFolder {constructor(path){this.path=path}}
class PluginSettingTab {constructor(app,plugin){this.app=app;this.plugin=plugin}}
class Setting {}
const vault={getMarkdownFiles:()=>[...files.values()].filter(f=>f instanceof TFile&&f.path.endsWith(".md")),getAbstractFileByPath:p=>files.get(p)||null,createFolder:async p=>{if(files.has(p))throw Error('exists');files.set(p,new TFolder(p));},create:async(p,b)=>{if(files.has(p))throw Error('exists');let f=new TFile(p,b);files.set(p,f);return f;},read:async f=>f.body,process:async(f,fn)=>{f.body=fn(f.body);f.stat.mtime=Date.now();return f.body;}};
const fileManager={renameFile:async(f,p)=>{if(files.has(p))throw Error('exists');files.delete(f.path);f.path=p;f.name=p.split('/').pop();files.set(p,f)}};
class Notice {constructor(text){notices.push(text)}}
class ItemView {constructor(leaf){this.leaf=leaf;this.contentEl=leaf.el}}
class Plugin {
 constructor(){const self=this;this.leaves=[];this.app={vault,fileManager,workspace:{
  getLeavesOfType:t=>self.leaves.filter(l=>l.type===t),
  getLeaf:()=>{const el=document.createElement('div');el.className='view-content';document.querySelector('#root').append(el);const leaf={el,setViewState:async s=>{leaf.type=s.type;leaf.view=self.factory(leaf);await leaf.view.onOpen()}};self.leaves.push(leaf);return leaf},
  revealLeaf:async()=>{},detachLeavesOfType:t=>{for(const l of [...self.leaves])if(l.type===t){l.view.onClose();l.el.remove();self.leaves.splice(self.leaves.indexOf(l),1)}}}}}
 addSettingTab(t){this.settingTab=t} registerView(t,f){this.factory=f} addRibbonIcon(i,t,cb){this.ribbon=cb} addCommand(c){this.command=c}
 async loadData(){return structuredClone(window.disk)}
 async saveData(d){await new Promise(r=>setTimeout(r,5));window.disk=structuredClone(d);window.savedWrites++}
}
const require=name=>{if(name!=='obsidian')throw new Error(name);return{Plugin,ItemView,Notice,TFile,TFolder,PluginSettingTab,Setting,parseYaml:src=>Object.fromEntries(src.trim().split('\n').filter(Boolean).map(l=>{const i=l.indexOf(':');return [l.slice(0,i),JSON.parse(l.slice(i+1).trim())]})),stringifyYaml:obj=>Object.entries(obj).map(([k,v])=>k+': '+JSON.stringify(v)).join('\n')}};const module={exports:{}};
'''
TAIL = '''window.PreviewPlugin=module.exports;window.startPreview=async()=>{window.plugin=new PreviewPlugin();await plugin.onload();await plugin.command.callback()};window.restartPreview=async()=>{await plugin.flush();plugin.onunload();await startPreview()};'''

def boot(page):
    page.set_content('<meta name="viewport" content="width=device-width, initial-scale=1"><style>html,body,#root{margin:0;width:100%;height:100%;overflow:hidden}'+CSS+'</style><div id="root"></div>')
    page.add_script_tag(content=MOCK+'\n(function(require,module){\n'+MAIN+'\n})(require,module);\n'+TAIL)
    page.evaluate('startPreview()')
    f=page.frame_locator('iframe')
    f.locator('#monthtitle').wait_for()
    return f

with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox'])
    errors=[]
    page=browser.new_page(viewport={'width':1280,'height':780})
    page.on('pageerror',lambda e: errors.append(str(e)))
    f=boot(page)
    assert f.locator('#notecount').inner_text()=='3 заметки'
    page.wait_for_function("plugin.entry.state?.notes.length===25 && disk?.entries?.['root:Minimal Notes V4 Test']?.v43")
    # Wheel, mouse drag, long press, collapse by month title.
    f.locator('#calviewport').hover();page.mouse.wheel(0,600)
    assert 'Январь 2027' in f.locator('#monthtitle').inner_text()
    page.wait_for_timeout(300)
    f.locator('#prev').click(); assert 'Декабрь 2026' in f.locator('#monthtitle').inner_text()
    box=f.locator('[data-day="2026-12-05"]').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    page.mouse.move(x,y);page.mouse.down();page.wait_for_timeout(550);page.mouse.up()
    assert f.locator('.monthblock').count()>=25
    f.locator('[data-collapsemonth="2026-12"]').click()
    assert f.locator('.monthblock').count()==0
    box=f.locator('#calviewport').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    page.mouse.move(x,y);page.mouse.down();page.mouse.move(x,y-100,steps=6);page.mouse.up();page.wait_for_timeout(250)
    assert 'Январь 2027' in f.locator('#monthtitle').inner_text()
    f.locator('#prev').click();f.locator('#range').click();f.locator('[data-day="2026-12-30"]').click();f.locator('#next').click();f.locator('[data-day="2027-01-05"]').click()
    assert f.locator('.note').count()==2
    f.locator('#add').click();f.locator('#editbody').press_sequentially('Test title');f.locator('#editbody').press('Enter');f.locator('#editbody').press_sequentially('Test body')
    f.locator('#settings').click();assert f.locator('#dateType').input_value()=='period'
    f.locator('[data-editorfolder]').click();f.locator('#fname').fill('Test folder');f.locator('#fparent').select_option('work');f.locator('#finherit').check();f.locator('#folderform button[type=submit]').click()
    assert f.locator('#noteFolder').locator('option:checked').inner_text()=='Работа / Test folder'
    f.locator('.dialog [data-closemodal]').last.click();f.locator('#done').click();f.locator('[data-tab=notes]').click();f.locator('#search').fill('Test body');assert f.locator('.note').count()==1
    f.locator('.noteopen').click();f.locator('#settings').click();f.locator('.dialog [data-archive]').click();assert f.locator('.note').count()==0
    page.evaluate('plugin.flush()'); assert page.evaluate("[...files.values()].some(f=>f instanceof TFile&&f.path.startsWith('Minimal Notes V4 Test/Архив/')&&f.body.includes('original_folder: \"Работа/Test folder\"')&&f.body.includes('archived: true')&&f.body.endsWith('Test body'))")
    f.locator('[data-tab=archive]').click();f.locator('#search').fill('Test body');assert f.locator('.note').count()==1
    f.locator('.note').hover();f.locator('.archivebtn').click();assert f.locator('.note').count()==0
    f.locator('#theme').click();page.wait_for_function("disk.entries['root:Minimal Notes V4 Test'].state.theme==='dark'");page.evaluate('plugin.flush()')
    assert page.evaluate("plugin.entry.state.notes.at(-1).body")=='Test title\nTest body'
    assert page.evaluate("plugin.entry.state.notes.at(-1).archived") is False
    assert page.evaluate("disk.entries['root:Minimal Notes V4 Test'].state.folders.at(-1).color") is None
    assert page.evaluate("disk.entries['root:Minimal Notes V4 Test'].state.notes.length")==0
    assert page.evaluate("plugin.entry.state.notes.at(-1).start")=='2026-12-30'
    assert page.evaluate("files.get('Minimal Notes V4 Test/Работа/Test folder/Test title.md').body").endswith('---\nTest title\nTest body')
    assert page.evaluate("files.get('Minimal Notes V4 Test/Работа/Test folder') instanceof TFolder")
    assert page.evaluate("[...files.values()].filter(f=>f instanceof TFile).length")==26
    page.evaluate("plugin.setCSS(':root { --accent: #c04080; }')")
    child=next(fr for fr in page.frames if fr.parent_frame is not None)
    child.wait_for_function("getComputedStyle(document.documentElement).getPropertyValue('--accent').trim()==='#c04080'")
    # Round-trip through loadData/saveData and reinitialize the actual embedded HTML.
    page.evaluate('restartPreview()');f.locator('#monthtitle').wait_for();f.locator('[data-tab=notes]').click();f.locator('#search').fill('Test body');assert f.locator('.note').count()==1
    # Sandbox must prevent prototype accessing the host document.
    child=next(fr for fr in page.frames if fr.parent_frame is not None)
    assert child.evaluate("(()=>{try{parent.document;return false}catch{return true}})()")
    # Test that saved arbitrary text cannot break out of the inline script on restore.
    f.locator('.noteopen').click();f.locator('#editbody').fill('Literal </script> text');f.locator('#done').click();page.wait_for_function("plugin.entry.state.notes.some(n=>n.body==='Literal </script> text')");page.evaluate('plugin.flush()');page.evaluate('restartPreview()');f.locator('[data-tab=notes]').click();f.locator('#search').fill('Literal </script>');assert f.locator('.note').count()==1
    for w,h in [(320,550),(390,760),(768,600),(1280,780)]:
        page.set_viewport_size({'width':w,'height':h});page.wait_for_timeout(100)
        f.locator('[data-tab=calendar]').click()
        ch=next(fr for fr in page.frames if fr.parent_frame is not None)
        assert ch.evaluate('document.documentElement.scrollWidth <= innerWidth'), (w,h)
        f.locator('#feedtoggle').click();assert ch.evaluate('document.documentElement.scrollWidth <= innerWidth'), (w,h,'feed')
        f.locator('#feedtoggle').click()
    # Root switch isolates records and does not migrate files. Existing unrelated note must stay untouched.
    page.evaluate("vault.createFolder('Custom'); vault.create('Custom/Existing.md','Original')")
    page.evaluate("plugin.changeRoot('Custom/Notes')")
    f.locator('#monthtitle').wait_for();assert f.locator('#notecount').inner_text()=='0 заметок'
    f.locator('#add').click();f.locator('#editbody').fill('New root note');f.locator('#done').click();page.evaluate('plugin.flush()')
    page.wait_for_function("files.has('Custom/Notes/New root note.md')")
    assert page.evaluate("files.get('Custom/Existing.md').body")=='Original'
    assert page.evaluate("files.has('Minimal Notes V4 Test/Работа/Test folder/Test title.md')") is False # renamed on subsequent edit
    page.evaluate("plugin.changeRoot('Minimal Notes V4 Test')")
    f.locator('#monthtitle').wait_for();f.locator('[data-tab=notes]').click();f.locator('#search').fill('Literal </script>');assert f.locator('.note').count()==1
    # Real Chromium touch input on an emulated phone.
    mobile=browser.new_page(viewport={'width':390,'height':750},has_touch=True,is_mobile=True)
    mobile.on('pageerror',lambda e:errors.append(str(e)));mf=boot(mobile)
    cdp=mobile.context.new_cdp_session(mobile)
    box=mf.locator('#calviewport').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]})
    for i in range(1,7):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x,'y':y-i*15}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});mobile.wait_for_timeout(300)
    assert 'Январь 2027' in mf.locator('#monthtitle').inner_text()
    mobile.wait_for_timeout(350);mf.locator('#prev').tap();mobile.wait_for_timeout(250);assert 'Декабрь 2026' in mf.locator('#monthtitle').inner_text(), mf.locator('#monthtitle').inner_text(); box=mf.locator('[data-day="2026-12-05"]').bounding_box();x=box['x']+box['width']/2;y=box['y']+box['height']/2
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});mobile.wait_for_timeout(550);cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});assert mf.locator('.monthblock').count()>=25
    mf.locator('[data-collapsemonth="2026-12"]').tap();assert mf.locator('.monthblock').count()==0
    assert not errors,errors
    assert not page.evaluate('notices'),page.evaluate('notices')
    print('PASS: plugin host + sandbox, mouse/touch gestures, cross-month range, editor, nested folders, archive/restore, theme, persistence/reload, escaped text, 4 viewport sizes; no JS errors.')
    browser.close()
