"""Month overview and single-choice folder chips, using the Obsidian API double."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    errors=[]
    page=browser.new_page(viewport={'width':1280,'height':780});page.on('pageerror',lambda e: errors.append(str(e)))
    f=boot(page)
    assert f.locator('#notestitle').inner_text()=='Декабрь 2026'
    assert f.locator('.note').count()==16
    assert f.locator('.day.selected').count()==0
    day=f.locator('[data-day="2026-12-05"]');day.click();assert f.locator('.note').count()==3;assert f.locator('.day.selected').count()==1
    day.click();assert f.locator('.note').count()==16;assert f.locator('.day.selected').count()==0
    f.locator('#range').click();f.locator('[data-day="2026-12-30"]').click();f.locator('#next').click();f.locator('[data-day="2027-01-05"]').click();assert f.locator('.note').count()==2
    f.locator('[data-day="2027-01-03"]').click();assert f.locator('.note').count()==3;assert f.locator('#notestitle').inner_text()=='Январь 2027';assert f.locator('.day.selected').count()==0
    f.locator('#prev').click();assert f.locator('.note').count()==16
    f.locator('#filter').click();f.locator('[data-folder=study]').uncheck();f.locator('[data-closepop]').click();assert f.locator('.note').count()==10
    f.locator('#filter').click();f.locator('[data-folder=study]').check();f.locator('[data-closepop]').click()
    f.locator('#add').click();f.locator('#editbody').fill('Chip test');f.locator('#settings').click();assert f.locator('#dateType').input_value()=='date';assert f.locator('#startDate').input_value().startswith('2026-12-')
    chips=f.locator('#noteFolder [data-note-folder]');assert chips.count()==5;assert f.locator('#noteFolder [aria-pressed=true]').inner_text()=='Корень'
    f.locator('[data-note-folder=work]').click();assert f.locator('#noteFolder [aria-pressed=true]').inner_text()=='Работа'
    f.locator('[data-note-folder=dev]').click();assert f.locator('#noteFolder [aria-pressed=true]').inner_text()=='Работа / Проекты';assert f.locator('[data-note-folder=work]').get_attribute('aria-pressed')=='false'
    f.locator('#settingscolor').fill('#ab7890');assert f.locator('[data-note-folder=dev]').evaluate("el=>el.style.getPropertyValue('--folder').trim()")== '#ab7890'
    f.locator('.dialog [data-closemodal]').last.click();f.locator('#done').click();page.evaluate('plugin.flush()');assert page.evaluate("files.has('Minimal Notes V4 Test/Работа/Проекты/Chip test.md')")
    f.locator('#feedtoggle').click();assert f.locator('[data-month="2026-12"] .inline-more').count()==1
    f.locator('[data-collapsemonth="2026-12"]').first.click();assert f.locator('#notestitle').inner_text()=='Декабрь 2026';assert f.locator('.note').count()==17
    mobile=browser.new_page(viewport={'width':320,'height':650},has_touch=True,is_mobile=True);mobile.on('pageerror',lambda e:errors.append(str(e)));mf=boot(mobile);mf.locator('#add').tap();mf.locator('#settings').tap();mf.locator('[data-note-folder=dev]').tap();assert mf.locator('#noteFolder [aria-pressed=true]').inner_text()=='Работа / Проекты'
    ch=next(fr for fr in mobile.frames if fr.parent_frame is not None);assert ch.evaluate('document.documentElement.scrollWidth <= innerWidth && document.querySelector(".dialog").scrollWidth <= document.querySelector(".dialog").clientWidth')
    mf.locator('.dialog [data-closemodal]').last.tap();mf.locator('#done').tap();mf.locator('#feedtoggle').tap();assert mf.locator('[data-month="2026-12"] .inline-more').is_visible();mf.locator('[data-month="2026-12"] .inline-more').tap();assert mf.locator('.monthblock').count()==0
    assert not errors,errors
    print('PASS: month overview, deselection, cross-month range, filter, single-choice nested folder chips, color, Markdown persistence, mobile layout and feed.')
    browser.close()
