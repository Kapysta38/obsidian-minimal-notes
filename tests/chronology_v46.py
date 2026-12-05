"""Calendar order follows attachment dates, independent from edits."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    errors=[]
    for width in [390,1280]:
        page=browser.new_page(viewport={'width':width,'height':750},has_touch=width<760,is_mobile=width<760)
        page.on('pageerror',lambda e: errors.append(str(e)))
        f=boot(page)
        titles=lambda: f.locator('#notelist .note-title').all_text_contents()
        groups=lambda: f.locator('#notelist .group').all_text_contents()
        expected=titles()
        assert len(expected)==16 and expected[0]=='Архитектура календаря' and expected[-1]=='Планы на январь',expected
        assert groups()==['2 декабря','3 декабря','5 декабря','8 декабря','12 декабря','16 декабря','19 декабря','23 декабря','26 декабря','27 декабря','30 декабря'],groups()
        assert not any('Сегодня' in x or 'Вчера' in x for x in f.locator('#notelist .note-meta').all_text_contents())
        f.locator('#notelist .noteopen').filter(has_text='Итоги месяца').click()
        f.locator('#editbody').fill('Итоги месяца\nНовая редакция')
        f.locator('#done').click()
        assert titles()==expected and groups()[0]=='2 декабря'
        f.locator('[data-tab=notes]').click();assert titles()[0]=='Итоги месяца',titles()
        assert groups()[0]=='Сегодня',groups()
        f.locator('[data-tab=archive]').click();assert titles()==['Старые наброски'] and groups()
        f.locator('[data-tab=calendar]').click();assert titles()==expected
        f.locator('[data-day="2026-12-03"]').click();assert titles()==['Архитектура календаря','Подготовка к семинару'] and not groups()
        f.locator('[data-day="2026-12-03"]').click();assert titles()==expected
        f.locator('#range').click();f.locator('[data-day="2026-12-30"]').click();f.locator('#next').click();f.locator('[data-day="2027-01-05"]').click()
        assert titles()==['Планы на январь','Новогодние планы'] and groups()==['30 декабря 2026 г.','3 января'],groups()
        f.locator('[data-day="2027-01-03"]').click();f.locator('#prev').click();f.locator('#feedtoggle').click()
        inline=f.locator('[data-month="2026-12"] .inline-title').all_text_contents();assert inline==expected[:3],inline
        assert f.locator('[data-month="2026-12"] .inline-date').count()==3
        f.locator('[data-collapsemonth="2026-12"]').first.click()
        if width==390:
            ch=next(fr for fr in page.frames if fr.parent_frame is not None)
            ch.evaluate("document.querySelector('#main').scrollTop=1e6")
            page.screenshot(path='/mnt/data/minimal-notes-v46-calendar-order.png')
        page.close()
    assert not errors,errors
    browser.close();print('PASS: calendar chronology, grouping, editing without reordering, notes/archive modification grouping, cross-month range, feed date labels on mobile and desktop.')
