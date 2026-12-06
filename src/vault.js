// Vault adapter: only files explicitly created by this prototype are managed.
const { TFile, TFolder, parseYaml, stringifyYaml } = require('obsidian');
const ARCHIVE='Архив';
const parentPath=p=>p.includes('/')?p.slice(0,p.lastIndexOf('/')):'';
const relative=(root,p)=>root?p.slice(root.length+1):p;
function segment(value) {
  const s=String(value).trim();
  if (!s || s.startsWith('.') || /[\\/:*?"<>|\x00-\x1f]/.test(s) || /[. ]$/.test(s) || /^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(s)) throw Error('Недопустимое имя: '+s);
  return s;
}
function rootPath(value) {
  const s=String(value).trim().replace(/\\/g,'/');
  if (!s || s==='/') return '';
  if(s.startsWith('/') || /^[a-z]:/i.test(s)) throw Error('Укажите путь относительно хранилища.');
  return s.replace(/\/+$/,'').split('/').map(segment).join('/');
}
const joinPath=(a,b)=>a?a+'/'+b:b;
const inside=(root,p)=>!root || p.startsWith(root+'/');
async function ensureFolder(vault,p) {
  let cur='';
  for(const name of p.split('/').filter(Boolean)) {
    cur=joinPath(cur,name);const file=vault.getAbstractFileByPath(cur);
    if(file && !(file instanceof TFolder)) throw Error('Путь занят файлом: '+cur);
    if(!file) await vault.createFolder(cur);
  }
}
function folderPaths(state,root) {
  const index=new Map(state.folders.map(f=>[f.id,f]));
  const paths=new Map([['root',root]]), visiting=new Set();
  function resolve(id) {
    if(paths.has(id))return paths.get(id);
    const f=index.get(id);if(!f||visiting.has(id))throw Error('Некорректная структура папок');
    visiting.add(id);const p=joinPath(f.parent?resolve(f.parent):root,segment(f.name));visiting.delete(id);paths.set(id,p);return p;
  }
  for(const f of state.folders)resolve(f.id);
  for(const p of paths.values())if(p===joinPath(root,ARCHIVE)||p.startsWith(joinPath(root,ARCHIVE)+'/'))throw Error('Папка «Архив» зарезервирована для архивных заметок');
  if(new Set(paths.values()).size!==paths.size)throw Error('Совпадающие имена папок');
  return paths;
}
function filename(body) {
  let s=(String(body).split('\n')[0].trim()||'Без названия').replace(/[\\/:*?"<>|\x00-\x1f]/g,'-').replace(/^\.+|[. ]+$/g,'').slice(0,100).trim().replace(/[. ]+$/g,'');
  if(!s)s='Без названия';
  if(/^(con|prn|aux|nul|com[1-9]|lpt[1-9])(?:\.|$)/i.test(s))s='Заметка '+s;
  return s+'.md';
}
function freePath(vault,dir,name,own) {
  let p=joinPath(dir,name),i=2;
  while(vault.getAbstractFileByPath(p)&&p!==own) p=joinPath(dir,name.slice(0,-3)+' ('+i+++').md');
  return p;
}
// Markdown frontmatter is the authoritative store. Registry is in-memory only.
function splitMarkdown(raw) {
  const m=/^\uFEFF?---[ \t]*\r?\n([\s\S]*?)^---[ \t]*(?:\r?\n|$)/m.exec(raw);
  if(!m||m.index!==0)return {props:{},body:raw};
  const props=parseYaml(m[1]);
  if(props!=null&&(typeof props!=='object'||Array.isArray(props)))throw Error('Некорректный YAML Frontmatter');
  return {props:props||{},body:raw.slice(m[0].length)};
}
function managedProps(n,root,dir,previous={}) {
  const props={...previous,minimal_notes_id:n.id,archived:!!n.archived,calendar_start:n.start||null,calendar_end:n.end||n.start||null};
  if(n.archived)props.original_folder=dir===root?'':relative(root,dir);
  else delete props.original_folder;
  return props;
}
function encodeMarkdown(props,body) {return '---\n'+stringifyYaml(props).trimEnd()+'\n---\n'+body;}
function dateValue(v){if(v instanceof Date)return v.toISOString().slice(0,10);return typeof v==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(v)?v:null;}
function folderForPath(state,root,dir){
  if(dir===root)return 'root';
  if(!inside(root,dir))throw Error('Папка вне выбранного корня');
  let parent=null;
  for(const name of relative(root,dir).split('/')){
    segment(name);if(!parent&&name===ARCHIVE)throw Error('Архив не может быть исходной папкой');
    let f=state.folders.find(f=>f.id!=='root'&&f.name===name&&f.parent===parent);
    if(!f){f={id:'folder-'+Math.random().toString(36).slice(2)+'-'+Date.now().toString(36),name,parent,color:parent?null:'#99969f'};state.folders.push(f);state.selectedFolders.push(f.id);}
    parent=f.id;
  }return parent||'root';
}
async function syncVault(app,root,entry,state,renameIds) {
  const vault=app.vault, paths=folderPaths(state,root), archive=joinPath(root,ARCHIVE);
  await ensureFolder(vault,archive);
  for(const p of paths.values()) await ensureFolder(vault,p);
  for(const n of state.notes) {
    const original=paths.get(n.folder);if(original===undefined)throw Error('Не найдена папка заметки');
    const dir=n.archived?archive:original;
    let rec=entry.files[n.id];
    if(!rec) {
      const p=freePath(vault,dir,filename(n.body)), raw=encodeMarkdown(managedProps(n,root,original),n.body);
      await vault.create(p,raw);entry.files[n.id]={path:p,body:n.body,raw};continue;
    }
    if(!inside(root,rec.path))throw Error('Файл за пределами выбранной папки');
    const file=vault.getAbstractFileByPath(rec.path);
    if(!(file instanceof TFile))throw Error('Файл перемещён или удалён: '+rec.path+'. Переоткройте вкладку.');
    const before=await vault.read(file), legacy=rec.raw===undefined;
    if(before!==(legacy?rec.body:rec.raw))throw Error('Заметка изменена вне Minimal Notes: '+rec.path+'. Переоткройте вкладку.');
    const old=legacy?{props:{},body:before}:splitMarkdown(before);
    const props=managedProps(n,root,original,old.props);
    const changed=legacy||n.body!==old.body||JSON.stringify(props)!==JSON.stringify(old.props);
    const raw=changed?encodeMarkdown(props,n.body):before;
    const newName=renameIds.has(n.id)?filename(n.body):file.name;
    const target=freePath(vault,dir,newName,rec.path);
    if(raw!==before)await vault.process(file,text=>{if(text!==before)throw Error('Конфликт редактирования: '+rec.path);return raw;});
    rec.raw=raw;rec.body=n.body;
    if(target!==rec.path){
      try{await app.fileManager.renameFile(file,target);rec.path=target;}
      catch(e){if(raw!==before){try{await vault.process(file,text=>{if(text!==raw)throw Error('Конфликт отката');return before;});rec.raw=legacy?undefined:before;rec.body=old.body;}catch{}}throw e;}
    }
  }
}
async function refreshVault(app,root,entry) {
  const vault=app.vault;
  // Migrate only known legacy files. Never adopt arbitrary Markdown files.
  if(!entry.v43&&entry.state?.notes.length){
    for(const n of entry.state.notes){const r=entry.files[n.id];if(!r)continue;const f=vault.getAbstractFileByPath(r.path);if(!(f instanceof TFile))throw Error('Не найден файл для миграции: '+r.path);const text=await vault.read(f);let parsed;try{parsed=splitMarkdown(text);}catch{}if(parsed?.props.minimal_notes_id===n.id){r.raw=text;r.body=parsed.body;n.body=parsed.body;}else if(text!==r.body){if(n.body!==r.body&&n.body!==text)(entry.conflicts||(entry.conflicts=[])).push({id:n.id,path:r.path,body:n.body,at:new Date().toISOString()});n.body=r.body=text;}}
    await syncVault(app,root,entry,entry.state,new Set());entry.v43=true;
  }
  const files=vault.getMarkdownFiles().filter(f=>inside(root,f.path)), state=entry.state||emptyState(), found=[], records={}, ids=new Set();
  for(const f of files){
    const raw=await vault.read(f);let parsed;try{parsed=splitMarkdown(raw);}catch{continue;}
    const p=parsed.props,id=p.minimal_notes_id;
    if(typeof id!=='string'||!/^[A-Za-z0-9_-]{1,200}$/.test(id)||['__proto__','constructor','prototype'].includes(id))continue;
    if(ids.has(id))throw Error('Повторяющийся minimal_notes_id: '+id+' ('+f.path+')');ids.add(id);
    const archived=p.archived===true;
    let dir=parentPath(f.path);
    if(archived){const original=typeof p.original_folder==='string'?rootPath(p.original_folder):'';dir=original?joinPath(root,original):root;}
    else if(dir===joinPath(root,ARCHIVE)||dir.startsWith(joinPath(root,ARCHIVE)+'/'))dir=root;
    const folder=folderForPath(state,root,dir),start=dateValue(p.calendar_start),end=dateValue(p.calendar_end)||start;
    found.push({id,body:parsed.body,folder,start,end:start&&end>=start?end:start,modified:new Date(f.stat.mtime).toISOString(),archived});records[id]={path:f.path,body:parsed.body,raw};
  }
  if(found.length||entry.state||entry.v43){state.notes=found;entry.state=state;entry.files=records;entry.v43=true;return true;}
  return false;
}

// Only explicit confirmed IDs are deleted; an omitted note in a snapshot is never a delete request.
async function deleteManagedNotes(app,root,entry,state,ids){
  for(const id of ids||[]){
    if(state.notes.some(n=>n.id===id))continue;
    if(!Object.prototype.hasOwnProperty.call(entry.files,id))continue;
    const rec=entry.files[id];if(!inside(root,rec.path))throw Error('Файл за пределами выбранной папки');
    const file=app.vault.getAbstractFileByPath(rec.path);if(!(file instanceof TFile))throw Error('Файл перемещён или удалён: '+rec.path);
    const raw=await app.vault.read(file);if(raw!==rec.raw||splitMarkdown(raw).props.minimal_notes_id!==id)throw Error('Заметка изменена вне Minimal Notes. Переоткройте вкладку.');
    await app.fileManager.trashFile(file);delete entry.files[id];
  }
}
