"""V4.7.2 browser/host integration checks; host API double, not Obsidian."""
from pathlib import Path
from playwright.sync_api import sync_playwright
import os, shutil
ROOT=Path(__file__).resolve().parents[1]
# Reuse the legacy API double without executing obsolete V4.6 UI tests.
exec((ROOT/'tests/smoke.py').read_text().split('with sync_playwright() as pw:')[0])
MOCK += '''
window.trashed=[];fileManager.trashFile=async f=>{trashed.push(f.path);files.delete(f.path)};
class Menu {constructor(){this.items=[];window.lastMenu=this}addItem(fn){const item={setTitle(t){this.title=t;return this},setIcon(){return this},onClick(fn){this.callback=fn;return this}};fn(item);this.items.push(item);return this}addSeparator(){return this}showAtPosition(pos){this.position=pos;return this}}
'''
MOCK=MOCK.replace('PluginSettingTab,Setting,parseYaml:', 'PluginSettingTab,Setting,Menu,parseYaml:')
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.environ.get('CHROMIUM') or shutil.which('chromium') or None,headless=True,args=['--no-sandbox'])
    errors=[]
    page=browser.new_page(viewport={'width':375,'height':812},has_touch=True,is_mobile=True)
    page.set_default_timeout(5000);page.on('pageerror',lambda e: errors.append(str(e)))
    f=boot(page); ch=next(fr for fr in page.frames if fr.parent_frame is not None)
    page.wait_for_function("plugin.entry.state?.notes.length===28 && disk?.entries?.['root:Minimal Notes V4 Test']?.v43")
    assert ch.evaluate('data.theme')=='system'
    # Button month navigation; scroll must not change month.
    old=f.locator('#monthtitle').inner_text();f.locator('#calviewport').dispatch_event('wheel',{'deltaY':400});assert f.locator('#monthtitle').inner_text()==old
    f.locator('#next').click();assert f.locator('#monthtitle').inner_text()!=old;f.locator('#prev').click()
    v=f.locator('#calviewport')
    v.dispatch_event('touchstart',{'touches':[{'identifier':1,'target':None,'clientX':40,'clientY':100},{'identifier':2,'target':None,'clientX':200,'clientY':100}]});v.dispatch_event('touchmove',{'touches':[{'identifier':1,'target':None,'clientX':80,'clientY':100},{'identifier':2,'target':None,'clientX':150,'clientY':100}]});assert 'feedmode' in f.locator('#app').get_attribute('class');v.dispatch_event('touchend',{'touches':[]})
    v.dispatch_event('touchstart',{'touches':[{'identifier':1,'target':None,'clientX':80,'clientY':100},{'identifier':2,'target':None,'clientX':150,'clientY':100}]});v.dispatch_event('touchmove',{'touches':[{'identifier':1,'target':None,'clientX':40,'clientY':100},{'identifier':2,'target':None,'clientX':200,'clientY':100}]});assert 'feedmode' not in f.locator('#app').get_attribute('class');v.dispatch_event('touchend',{'touches':[]})
    day=f.locator('[data-day="2026-12-05"]');day.dispatch_event('pointerdown',{'isPrimary':True,'pointerId':1,'button':0,'clientX':10,'clientY':10});page.wait_for_timeout(550);assert ch.evaluate('selection')==['2026-11-30','2026-12-06'];day.dispatch_event('pointerup',{'pointerId':1})
    f.locator('#add').click();f.locator('#editbody').press_sequentially('V472 title');f.locator('#editbody').press('Enter');page.keyboard.type('Normal text');assert ch.evaluate('currentNote().body')=='V472 title\nNormal text';assert ch.evaluate('[...eb.children].map(x=>getComputedStyle(x).fontWeight)')==['700','400']
    page.keyboard.press('Enter');page.keyboard.type('- ');page.keyboard.type('item');page.keyboard.press('Enter');page.keyboard.type('next');assert ch.evaluate('currentNote().body').endswith('- item\n- next')
    page.keyboard.press('Enter');page.keyboard.press('Enter');page.keyboard.type('after')
    ch.evaluate('''()=>{let r=document.createRange();r.selectNodeContents(document.querySelector('#editbody .rich-line:last-child .line-content'));setRange(r)}''');f.locator('#format').click();page.wait_for_function("window.lastMenu?.items?.some(i=>i.title==='Жирный')");page.evaluate("lastMenu.items.find(i=>i.title==='Жирный').callback()");ch.wait_for_function("currentNote().body.endsWith('**after**')");assert f.locator('#editbody strong, #editbody b').count()>=1
    f.locator('#settings').click();f.locator('[data-note-folder="work"]').click();f.locator('.dialog [data-closemodal]').last.click();f.locator('#done').click();page.evaluate('plugin.flush()');assert page.evaluate("files.get('Minimal Notes V4 Test/Работа/V472 title.md').body.includes('**after**')")
    f.locator('[data-tab=notes]').click();s=f.locator('#search');s.fill('V472 title');assert f.locator('.note').count()==1;assert f.locator('#nav').is_hidden();s.evaluate('(e)=>e.setSelectionRange(0,0)');s.click();page.wait_for_timeout(100);assert s.evaluate('(e)=>e.selectionStart===e.value.length');f.locator('#clearSearch').click();assert s.input_value()=='';s.fill('V472 title');s.press('Enter');assert f.locator('#nav').is_visible()
    # Archive and restore actual files.
    f.locator('.noteopen').click();f.locator('#settings').click();f.locator('.dialog [data-archive]').click();page.evaluate('plugin.flush()');assert page.evaluate("files.get('Minimal Notes V4 Test/Архив/V472 title.md').body.includes('original_folder: \"Работа\"')")
    f.locator('[data-tab=archive]').click();f.locator('#search').fill('V472 title');f.locator('#search').press('Enter');f.locator('.archivebtn').click();page.evaluate('plugin.flush()');assert page.evaluate("files.has('Minimal Notes V4 Test/Работа/V472 title.md')")
    f.locator('[data-tab=notes]').click();f.locator('#search').fill('V472 title');f.locator('#search').press('Enter');f.locator('.noteopen').click();f.locator('#settings').click();f.locator('[data-delete]').click();f.locator('#cancelDelete').click();assert page.evaluate('trashed.length')==0;f.locator('[data-delete]').click();f.locator('#confirmDelete').click();page.evaluate('plugin.flush()');assert page.evaluate("!files.has('Minimal Notes V4 Test/Работа/V472 title.md')&&trashed.length===1")
    page.evaluate('restartPreview()');f.locator('#monthtitle').wait_for();ch=next(fr for fr in page.frames if fr.parent_frame is not None);assert ch.evaluate("!data.notes.some(n=>n.body.startsWith('V472 title'))")
    # Theme round trip and no overflow; synthetic 3/4-folder counters at each viewport.
    f.locator('[data-appsettings]').click();f.locator('[data-theme=dark]').click();f.locator('.dialog [data-closemodal]').last.click();page.evaluate('plugin.flush()');assert page.evaluate("disk.entries['root:Minimal Notes V4 Test'].state.theme==='dark'")
    for w in [320,375,390,430,800,1440]:
        page.set_viewport_size({'width':w,'height':812});page.wait_for_timeout(100)
        assert ch.evaluate('document.documentElement.scrollWidth<=innerWidth'),w
        result=ch.evaluate('''()=>{const ids=data.folders.slice(0,4).map(f=>f.id),d=month+'-15';const notes=ids.flatMap((id,i)=>Array.from({length:10+i},()=>({folder:id,start:d,end:d})));const cell=document.querySelector('[data-day="'+d+'"] .counts');cell.innerHTML=counts(d,notes.filter(n=>n.folder!==ids[3])).html;const three=cell.children.length===3&&cell.scrollWidth<=cell.clientWidth;cell.innerHTML=counts(d,notes).html;const more=cell.querySelector('.morecount');return [three,cell.children.length===3&&cell.scrollWidth<=cell.clientWidth,getComputedStyle(more).backgroundColor,more.textContent]}''')
        assert result==[True,True,'rgba(0, 0, 0, 0)','+2'],(w,result)
    assert not errors,errors
    print('PASS: calendar buttons, pinch, week selection, rich editor and native-menu bridge, search, archive/restore, confirmed trash/restart, themes, counters and 6 viewport widths')
    browser.close()
