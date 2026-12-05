"""Archive relocation, legacy migration and YAML-based recovery; no real Obsidian required."""
from pathlib import Path
exec(compile(Path(__file__).with_name('smoke.py').read_text().split('with sync_playwright() as pw:')[0],str(Path(__file__).with_name('smoke.py')),'exec'))
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=shutil.which('chromium'),headless=True,args=['--no-sandbox'])
    page=browser.new_page(viewport={'width':1280,'height':780});page.set_content('<style>html,body,#root{margin:0;width:100%;height:100%;overflow:hidden}'+CSS+'</style><div id="root"></div>');page.add_script_tag(content=MOCK+'\n(function(require,module){\n'+MAIN+'\n})(require,module);\n'+TAIL)
    page.evaluate('''async()=>{await vault.createFolder('Test');await vault.createFolder('Test/Work');await vault.createFolder('Test/Work/Deep');await vault.createFolder('Test/Архив');await vault.create('Test/Work/Deep/Same.md','Same\\nOriginal');await vault.create('Test/Архив/Same.md','Unrelated');window.disk={schemaVersion:2,root:'Test',css:'',entries:{'root:Test':{state:{folders:[{id:'root',name:'Корень',parent:null,color:'#99969f'},{id:'w',name:'Work',parent:null,color:'#6695de'},{id:'d',name:'Deep',parent:'w',color:null}],notes:[{id:'legacy',body:'Same\\nOriginal',folder:'d',start:'2026-12-01',end:'2026-12-10',archived:true,modified:'2026-12-01T10:00:00Z'}],selectedFolders:['root','w','d'],theme:'light'},files:{legacy:{path:'Test/Work/Deep/Same.md',body:'Same\\nOriginal'}}}}};await startPreview()}''')
    f=page.frame_locator('iframe');f.locator('#monthtitle').wait_for();page.evaluate('plugin.flush()');assert page.evaluate("files.has('Test/Архив/Same (2).md') && !files.has('Test/Work/Deep/Same.md')")
    assert page.evaluate("files.get('Test/Архив/Same (2).md').body.includes('original_folder: \\\"Work/Deep\\\"') && files.get('Test/Архив/Same (2).md').body.includes('calendar_end: \\\"2026-12-10\\\"')")
    assert page.evaluate("files.get('Test/Архив/Same.md').body==='Unrelated'")
    # Remove registry and create a conflicting file before restore. Archive remains recoverable from YAML alone.
    page.evaluate("async()=>{await plugin.flush();disk.entries={};await vault.create('Test/Work/Deep/Same (2).md','Do not overwrite');await restartPreview()}")
    f.locator('[data-tab=archive]').click();assert f.locator('.note').count()==1;f.locator('.note').hover();f.locator('.archivebtn').click();page.evaluate('plugin.flush()');assert page.evaluate("files.get('Test/Work/Deep/Same (2).md').body==='Do not overwrite'")
    assert page.evaluate("[...files.values()].some(f=>f instanceof TFile&&f.path.startsWith('Test/Work/Deep/')&&f.body.includes('minimal_notes_id: \\\"legacy\\\"')&&f.body.includes('archived: false')&&!f.body.includes('original_folder:')&&f.body.endsWith('Original'))")
    assert page.evaluate("!files.has('Test/Архив/Same (2).md') && files.get('Test/Архив/Same.md').body==='Unrelated'")
    print('PASS: migration from V4.2, physical archive relocation, nested original folder, calendar dates, collision-safe archive and restore, registry loss/recovery, unrelated files untouched.')
    browser.close()
