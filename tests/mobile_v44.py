"""V4.4 regression: scoped host navbar, selected-text toolbar, visible viewport bounds."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':390,'height':750},has_touch=True,is_mobile=True)
    errors=[];page.on('pageerror',lambda e: errors.append(str(e)))
    f=boot(page)
    page.evaluate('''() => {document.body.classList.add('is-mobile','is-phone');const root=document.querySelector('#root');root.classList.add('workspace-leaf','mod-active');const nav=document.createElement('div');nav.className='mobile-navbar';nav.textContent='System navigation';document.body.append(nav)}''')
    assert not page.locator('.mobile-navbar').is_visible()
    page.evaluate("document.querySelector('#root').classList.remove('mod-active')");assert page.locator('.mobile-navbar').is_visible()
    page.evaluate("document.querySelector('#root').classList.add('mod-active');plugin.config.hideMobileNavbar=false;plugin.activeView.applyNavbarPreference()");assert page.locator('.mobile-navbar').is_visible()
    page.evaluate("plugin.config.hideMobileNavbar=true;plugin.activeView.applyNavbarPreference()");assert not page.locator('.mobile-navbar').is_visible()
    f.locator('#add').tap();f.locator('#editbody').fill('Selection test');ch=next(fr for fr in page.frames if fr.parent_frame is not None)
    ch.evaluate('''() => {const e=document.querySelector('#editbody');const r=document.createRange();r.setStart(e.firstChild.nodeType===3?e.firstChild:e.firstChild.firstChild,0);r.setEnd(r.startContainer,9);getSelection().removeAllRanges();getSelection().addRange(r)}''')
    f.locator('#formatpanel').wait_for(state='visible');assert f.locator('[data-format=bold]').is_visible();assert not f.locator('#modal').is_visible()
    # Simulate the parent viewport being clipped by the software keyboard.
    page.evaluate("plugin.activeView.frame.contentWindow.postMessage({channel:'minimal-notes-v4-preview',type:'viewport',rect:{left:0,top:0,right:390,bottom:390}},'*')")
    page.wait_for_timeout(250)
    assert ch.evaluate("document.querySelector('#formatpanel').getBoundingClientRect().bottom<=391")
    f.locator('[data-format=bold]').tap();assert '**Selection** test'==ch.evaluate('textFromEditor()')
    f.locator('#format').tap();f.locator('[data-format=link]').tap();assert f.locator('#linkurl').is_visible();assert ch.evaluate("document.querySelector('.dialog').getBoundingClientRect().bottom<=391")
    f.locator('[data-closemodal]').first.tap();f.locator('#done').tap();assert not f.locator('#formatpanel').is_visible()
    page.evaluate('plugin.flush()');page.evaluate('plugin.onunload()');assert page.locator('.mobile-navbar').is_visible();assert not errors,errors
    print('PASS: navbar active/inactive/setting/unload, automatic selection toolbar, preserved selection, simulated keyboard clipping and link dialog.')
    browser.close()
