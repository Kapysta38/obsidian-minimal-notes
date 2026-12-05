"""V4.3 integration tests; Chromium with mocked Obsidian Vault API."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    errors=[]
    page=browser.new_page(viewport={'width':1280,'height':780})
    page.on('pageerror',lambda e: errors.append(str(e)))
    f=boot(page);page.evaluate('plugin.flush()');f.locator('#add').click()
    e=f.locator('#editbody');e.press_sequentially('Formatting test');e.press('Enter');e.press_sequentially('- First');e.press('Enter');e.press_sequentially('Second');e.press('Enter');e.press('Enter');e.press_sequentially('1. One');e.press('Enter');e.press_sequentially('Two');e.press('Enter');e.press('Enter');e.press_sequentially('- [ ] Buy milk');e.press('Enter');e.press_sequentially('Buy bread');e.press('Enter');e.press('Enter');e.press_sequentially('plain')
    ch=next(fr for fr in page.frames if fr.parent_frame is not None)
    text=ch.evaluate('textFromEditor()');print('SOURCE',repr(text));assert text=='Formatting test\n- First\n- Second\n1. One\n2. Two\n- [ ] Buy milk\n- [ ] Buy bread\nplain',repr(text)
    # Selection is retained when opening context menu.
    ch.evaluate("(()=>{let r=document.createRange();r.selectNodeContents(document.querySelector('#editbody').lastElementChild);getSelection().removeAllRanges();getSelection().addRange(r)})()")
    e.locator('div').last.click(button='right');f.locator('[data-format=bold]').click();assert ch.evaluate('textFromEditor()').endswith('**plain**'),ch.evaluate('textFromEditor()')
    e.press('End');e.press('Enter');e.press_sequentially('under');ch.evaluate("(()=>{let r=document.createRange();r.selectNodeContents(document.querySelector('#editbody').lastElementChild);getSelection().removeAllRanges();getSelection().addRange(r)})()")
    e.press('Control+u');assert ch.evaluate('textFromEditor()').endswith('<u>under</u>')
    e.press('End');e.press('Enter');f.locator('#format').click();f.locator('[data-format=link]').click();f.locator('#linktext').fill('Example');f.locator('#linkurl').fill('https://example.com');f.locator('#linkform button[type=submit]').click()
    f.locator('#previewtoggle').click();assert f.locator('#editpreview strong').inner_text()=='plain';assert f.locator('#editpreview u').inner_text()=='under';assert f.locator('#editpreview ol li').count()==2;assert f.locator('#editpreview a').inner_text()=='Example';assert f.locator('#editpreview input[type=checkbox]').count()==2;f.locator('#editpreview input[type=checkbox]').first.check();assert f.locator('#editpreview input[type=checkbox]').first.is_checked();f.locator('#previewtoggle').click();assert '- [x] Buy milk' in ch.evaluate('textFromEditor()')
    # Swipe on blank header surface via mouse drag.
    box=f.locator('#editdate').bounding_box();page.mouse.move(box['x']+50,box['y']+box['height']/2);page.mouse.down();page.mouse.move(box['x']+160,box['y']+box['height']/2,steps=6);page.mouse.up();assert not f.locator('#editor').is_visible();page.evaluate('plugin.flush()')
    assert page.evaluate("[...files.values()].some(f=>f instanceof TFile&&f.body.includes('**plain**')&&f.body.includes('calendar_start:')&&f.body.includes('- [x] Buy milk'))")
    assert page.evaluate("disk.entries['root:Minimal Notes V4 Test'].state.notes.length===0")
    # Rebuild metadata from Markdown alone, with empty plugin registry.
    page.evaluate("plugin.flush().then(()=>{disk.entries={}})");page.evaluate('restartPreview()');f.locator('[data-tab=notes]').click();f.locator('#search').fill('Formatting test');assert f.locator('.note').count()==1
    f.locator('.noteopen').click();f.locator('#editdate').hover();page.mouse.wheel(120,0);page.wait_for_timeout(150);assert not f.locator('#editor').is_visible()
    # Mobile swipe on left edge of editable area.
    mobile=browser.new_page(viewport={'width':390,'height':750},has_touch=True,is_mobile=True);mobile.on('pageerror',lambda e:errors.append(str(e)));mf=boot(mobile);mf.locator('#add').tap();mf.locator('#editbody').fill('Mobile test');cdp=mobile.context.new_cdp_session(mobile)
    box=mf.locator('#editbody').bounding_box();x=box['x']+4;y=box['y']+75
    cdp.send('Input.dispatchTouchEvent',{'type':'touchStart','touchPoints':[{'x':x,'y':y}]});
    for i in range(1,8):cdp.send('Input.dispatchTouchEvent',{'type':'touchMove','touchPoints':[{'x':x+i*16,'y':y}]})
    cdp.send('Input.dispatchTouchEvent',{'type':'touchEnd','touchPoints':[]});mobile.wait_for_timeout(200);assert not mf.locator('#editor').is_visible()
    mobile.set_viewport_size({'width':320,'height':650});mobile.wait_for_timeout(350);mf.locator('#add').tap();mf.locator('#editbody').fill('Narrow editor');mf.locator('#format').tap();assert mf.locator('[data-format=check]').is_visible();mch=next(fr for fr in mobile.frames if fr.parent_frame is not None);assert mch.evaluate('document.documentElement.scrollWidth <= innerWidth');mf.locator('[data-format=check]').tap();assert '- [ ] ' in mch.evaluate('textFromEditor()')
    assert not errors,errors
    print('PASS: list continuation and exit, right-click formatting, shortcut, link dialog, rendered Markdown, checkbox toggle, swipe desktop/mobile, Markdown-only reconstruction.')
    browser.close()
