"""V4.6: mobile navigation geometry, safe-area ownership and folder colors."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
GEOMETRY = '''() => {
  const nav=document.querySelector('.nav'), main=document.querySelector('.main');
  const n=nav.getBoundingClientRect(),m=main.getBoundingClientRect(),app=document.querySelector('.app').getBoundingClientRect();
  return m.bottom <= n.top+.5 && n.bottom <= app.bottom+.5 && app.bottom<=innerHeight+.5 && [...nav.children].every(b=>{const r=b.getBoundingClientRect();return r.top>=n.top+5 && r.bottom<=n.bottom-4 && r.left>=n.left && r.right<=n.right});
}'''
COLORS='''() => [...document.querySelectorAll('.folderchip')].map(b=>{const s=getComputedStyle(b);const sw=document.createElement('span');sw.style.color=s.getPropertyValue('--folder');document.body.append(sw);const color=getComputedStyle(sw).color;sw.remove();return {id:b.dataset.noteFolder,border:s.borderTopColor,folder:color,bg:s.backgroundColor,active:b.getAttribute('aria-pressed')==='true',ring:s.boxShadow}})'''
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    errors=[]
    for width,height in [(320,560),(390,650),(414,740),(768,600),(1280,780)]:
        page=browser.new_page(viewport={'width':width,'height':height},has_touch=width<760,is_mobile=width<760);page.on('pageerror',lambda e: errors.append(str(e)));f=boot(page);ch=next(fr for fr in page.frames if fr.parent_frame is not None)
        assert ch.evaluate(GEOMETRY),(width,height,'initial')
        assert ch.evaluate("document.documentElement.hasAttribute('data-mn-embedded') && getComputedStyle(document.documentElement).getPropertyValue('--mn-nav-safe-bottom').trim()==='0px'")
        if width<760:
            ch.evaluate("document.querySelector('#main').scrollTop=1e6")
            assert ch.evaluate("document.querySelector('.notelist .note:last-child').getBoundingClientRect().bottom < document.querySelector('.nav').getBoundingClientRect().top-8")
        f.locator('[data-tab=notes]').click();assert ch.evaluate(GEOMETRY)
        f.locator('[data-tab=archive]').click();assert ch.evaluate(GEOMETRY)
        f.locator('[data-tab=calendar]').click();f.locator('#feedtoggle').click();assert ch.evaluate(GEOMETRY);f.locator('#feedtoggle').click()
        for dark in [False,True]:
            if dark:f.locator('#theme').click()
            assert ch.evaluate(GEOMETRY)
            f.locator('#add').click();f.locator('#settings').click();f.locator('[data-note-folder=work]').click();page.mouse.move(0,0);page.wait_for_timeout(200)
            colors=ch.evaluate(COLORS);assert all(c['border']==c['folder'] for c in colors),colors
            assert sum(c['active'] for c in colors)==1
            work=next(c for c in colors if c['id']=='work');dev=next(c for c in colors if c['id']=='dev');study=next(c for c in colors if c['id']=='study');assert work['bg']!=dev['bg'] and dev['bg']!=study['bg'] and work['ring']!='none' and dev['ring']=='none',colors
            f.locator('[data-note-folder=dev]').click();page.mouse.move(0,0);page.wait_for_timeout(200);colors2=ch.evaluate(COLORS);assert next(c for c in colors2 if c['id']=='work')['bg']==dev['bg'];assert next(c for c in colors2 if c['id']=='dev')['bg']==work['bg']
            assert ch.evaluate('document.querySelector(".dialog").scrollWidth<=document.querySelector(".dialog").clientWidth')
            if width==390 and not dark:page.screenshot(path='/mnt/data/minimal-notes-v46-folder-chips.png')
            f.locator('.dialog [data-closemodal]').last.click();f.locator('#done').click()
        if width==390:
            f.locator('#theme').click();ch.evaluate("document.querySelector('#main').scrollTop=1e6");page.screenshot(path='/mnt/data/minimal-notes-v46-mobile.png')
        page.close()
    # Simulate the standalone iPhone bottom inset of 34px. Buttons must fit inside the bar, not cross its top border.
    page=browser.new_page(viewport={'width':390,'height':650},has_touch=True,is_mobile=True);page.set_content((ROOT/'dist/preview.html').read_text());page.evaluate("document.documentElement.style.setProperty('--mn-nav-safe-bottom','34px')");assert page.evaluate(GEOMETRY);assert page.evaluate("document.querySelector('.nav').getBoundingClientRect().height >= 100");assert not errors,errors
    browser.close();print('PASS: navigation in 5 viewport sizes, calendar/feed/notes/archive, scroll end, simulated 34px inset, folder colors and single selection in both themes.')
