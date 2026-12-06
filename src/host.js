'use strict';
const { Plugin, ItemView, Notice, PluginSettingTab, Setting, Menu } = require('obsidian');
const VIEW_TYPE = 'minimal-notes-v4-preview';
const CHANNEL = 'minimal-notes-v4-preview';
const INITIAL_MARKER = 'null /*__MN_INITIAL_STATE__*/';

// The approved HTML runs in its own viewport. Vault writes are handled by the host.
function validState(s) {
  return !!s && Array.isArray(s.folders) && Array.isArray(s.notes) &&
    Array.isArray(s.selectedFolders) && ['system', 'light', 'dark'].includes(s.theme);
}
function inlineJSON(value) {
  return JSON.stringify(value).replace(/</g, '\\u003c').replace(/\u2028/g, '\\u2028').replace(/\u2029/g, '\\u2029');
}
function htmlFor(state, css) {
  return PROTOTYPE.replace(INITIAL_MARKER, () => inlineJSON(state)).replace('null /*__MN_CUSTOM_CSS__*/',()=>inlineJSON(css));
}
const DEFAULT_ROOT='Minimal Notes V4 Test';
const emptyState=()=>({folders:[{id:'root',name:'Корень',parent:null,color:'#99969f'}],notes:[],selectedFolders:['root'],theme:'system'});
const newEntry=(demo=false)=>({state:demo?null:emptyState(),files:{},v43:!demo});
class PreviewSettings extends PluginSettingTab {
  constructor(app,plugin){super(app,plugin);this.plugin=plugin;}
  display(){
    const el=this.containerEl;el.empty();const p=this.plugin;
    let root=p.config.root||'/';let css=p.config.css;
    el.createEl('h2',{text:'Minimal Notes V4 — прототип'});
    new Setting(el).setName('Корневая папка').setDesc('Относительно хранилища; / — корень. Новая папка создаётся автоматически. Смена корня не переносит файлы. Подпапка «Архив» зарезервирована.').addText(t=>t.setPlaceholder('Notes/Minimal Notes').setValue(root).onChange(v=>root=v)).addButton(b=>b.setButtonText('Применить').onClick(async()=>{try{await p.changeRoot(root);new Notice('Minimal Notes: корень изменён');this.display();}catch(e){new Notice(String(e));}}));
    new Setting(el).setName('Скрывать нижнюю панель Obsidian').setDesc('Только в активной вкладке Minimal Notes на мобильном устройстве. Отключите, если нужна системная навигация.').addToggle(t=>t.setValue(p.config.hideMobileNavbar!==false).onChange(async v=>{p.config.hideMobileNavbar=v;p.activeView?.applyNavbarPreference();await p.saveConfig();}));
    new Setting(el).setName('Демонстрационные заметки').setDesc('Создать демонстрационные примеры в текущем корне, только если набор Minimal Notes пуст. Существующие файлы не перезаписываются.').addButton(b=>b.setButtonText('Добавить примеры').onClick(async()=>{try{await p.seedDemo();new Notice('Minimal Notes: демонстрационный набор открыт');}catch(e){new Notice(String(e));}}));
    new Setting(el).setName('Пользовательский CSS').setDesc('Применяется только внутри Minimal Notes. Предпросмотр при вводе; сохранение кнопкой ниже.').addTextArea(t=>{t.setValue(css).setPlaceholder(':root { --accent: #9275ca; }');t.inputEl.rows=12;t.inputEl.style.width='100%';t.onChange(v=>{css=v;p.previewCSS(v);});});
    new Setting(el).addButton(b=>b.setButtonText('Сохранить CSS').setCta().onClick(async()=>{await p.setCSS(css);new Notice('Minimal Notes: CSS сохранён');})).addButton(b=>b.setButtonText('Сбросить CSS').onClick(async()=>{await p.setCSS('');this.display();}));
    el.createEl('p',{text:'Пример: :root { --accent: #9275ca; --soft: #f0ebf8; } .note { border-radius: 12px; } .monthtitle { font-size: 24px; }'});
  }
}


class PreviewView extends ItemView {
  constructor(leaf, plugin) {
    super(leaf);
    this.plugin = plugin;
    this.frame = null;
    this.listener = null;
    this.readyTimeout = null;
    this.hostWindow = null;
    this.viewportCleanup = null;
  }
  getViewType() { return VIEW_TYPE; }
  getDisplayText() { return 'Minimal Notes V4'; }
  getIcon() { return 'calendar-days'; }
  applyNavbarPreference(){this.contentEl.classList.toggle('mn-v4-hide-navbar',this.plugin.config.hideMobileNavbar!==false);}
  sendViewport(){const frame=this.frame,win=this.hostWindow;if(!frame||!win||!frame.isConnected)return;const r=frame.getBoundingClientRect(),v=win.visualViewport;const left=v?.offsetLeft||0,top=v?.offsetTop||0,right=left+(v?.width||win.innerWidth),bottom=top+(v?.height||win.innerHeight);frame.contentWindow?.postMessage({channel:CHANNEL,type:'viewport',rect:{left:Math.max(0,left-r.left),top:Math.max(0,top-r.top),right:Math.max(0,Math.min(r.width,right-r.left)),bottom:Math.max(0,Math.min(r.height,bottom-r.top))}},'*');}
  async onOpen() {
    const el = this.contentEl;
    el.classList.add('mn-v4-preview-host');
    el.replaceChildren();
    // Avoid competing snapshots if a workspace restores duplicate preview tabs.
    if (this.plugin.activeView && this.plugin.activeView !== this) {
      const button = el.ownerDocument.createElement('button');
      button.textContent = 'Открыть активную вкладку Minimal Notes';
      button.addEventListener('click', () => this.plugin.openPreview());
      el.append(button);
      return;
    }
    this.plugin.activeView = this;
    this.applyNavbarPreference();
    const win = el.ownerDocument.defaultView;
    this.hostWindow = win;
    const frame = el.ownerDocument.createElement('iframe');
    frame.className = 'mn-v4-preview-frame';
    frame.title = 'Minimal Notes V4 — интерактивный прототип';
    frame.setAttribute('sandbox', 'allow-scripts allow-forms');
    frame.setAttribute('referrerpolicy', 'no-referrer');
    this.frame = frame;
    this.listener = (event) => {
      if (event.source !== frame.contentWindow || event.origin !== 'null') return;
      const msg = event.data;
      if (!msg || msg.channel !== CHANNEL) return;
      if (msg.type === 'ready') {
        win.clearTimeout(this.readyTimeout);
        this.readyTimeout = null;
        this.plugin.previewCSS(this.plugin.config.css);
        this.sendViewport();
        return;
      }
      if(msg.type==='open-link'&&typeof msg.value==='string'&&msg.value.length<=4096){
        if(msg.wiki===true){const rec=this.plugin.entry.files[msg.id];if(rec)Promise.resolve(this.plugin.app.workspace.openLinkText(msg.value,rec.path,true)).catch(e=>new Notice('Minimal Notes: '+String(e))); }
        else{try{const u=new URL(msg.value);if(['https:','http:'].includes(u.protocol))win.open(u.href,'_blank','noopener,noreferrer');}catch{}}
        return;
      }
      if(msg.type==='format-menu'&&typeof msg.id==='string'&&Number.isFinite(msg.x)&&Number.isFinite(msg.y)){
        const send=(command,text)=>frame.contentWindow?.postMessage({channel:CHANNEL,type:'format-command',id:msg.id,command,text},'*');
        if(typeof Menu!=='function'){send('fallback');return;}
        try{const menu=new Menu(this.plugin.app);const items=[['bold','Жирный','bold'],['italic','Курсив','italic'],['underline','Подчёркнутый','underline'],['strike','Зачёркнутый','strikethrough'],['highlight','Выделить','highlighter'],['heading','Заголовок','heading'],['bullet','Список','list'],['number','Нумерация','list-ordered'],['check','Чекбокс','list-checks'],['quote','Цитата','quote'],['code','Код','code'],['link','Ссылка','link'],['wiki','Ссылка Obsidian','link-2']];
          for(const [cmd,label,icon] of items)menu.addItem(item=>item.setTitle(label).setIcon(icon).onClick(()=>send(cmd)));
          const clipboard=win.navigator.clipboard;if(clipboard){menu.addSeparator();if(msg.selected){for(const [cmd,label] of [['copy','Копировать'],['cut','Вырезать']])menu.addItem(item=>item.setTitle(label).onClick(async()=>{try{await clipboard.writeText(String(msg.selected));if(cmd==='cut')send('cut');}catch(e){new Notice('Minimal Notes: буфер обмена недоступен');}}));}menu.addItem(item=>item.setTitle('Вставить').onClick(async()=>{try{send('paste',await clipboard.readText());}catch(e){new Notice('Minimal Notes: буфер обмена недоступен');}}));}
          const r=frame.getBoundingClientRect();menu.showAtPosition({x:Math.max(r.left,Math.min(r.right,r.left+msg.x)),y:Math.max(r.top,Math.min(r.bottom,r.top+msg.y))},el.ownerDocument);
        }catch(e){console.error(e);send('fallback');}return;
      }
      if (msg.type !== 'save'  || !Number.isSafeInteger(msg.seq) || !validState(msg.state)) return;
      this.plugin.enqueue(msg.state, msg.renameId, (ok,deleteIds) => {
        if (this.frame === frame) frame.contentWindow?.postMessage({ channel: CHANNEL, type: 'saved', seq: msg.seq, ok, deleteIds }, '*');
      }, msg.deleteId);
    };
    win.addEventListener('message', this.listener);
    this.readyTimeout = win.setTimeout(() => {
      new Notice('Minimal Notes: интерфейс не запустился. Попробуйте открыть вкладку повторно.');
    }, 8000);
    await this.plugin.prepare();
    if(this.frame!==frame)return;
    frame.srcdoc = htmlFor(this.plugin.entry.state,this.plugin.config.css);
    el.append(frame);
    const update=()=>this.sendViewport();
    win.addEventListener('resize',update);win.visualViewport?.addEventListener('resize',update);win.visualViewport?.addEventListener('scroll',update);
    const observer=win.ResizeObserver?new win.ResizeObserver(update):null;observer?.observe(frame);
    this.viewportCleanup=()=>{observer?.disconnect();win.removeEventListener('resize',update);win.visualViewport?.removeEventListener('resize',update);win.visualViewport?.removeEventListener('scroll',update);};
  }
  async onClose() {
    this.viewportCleanup?.();this.viewportCleanup=null;
    if (this.hostWindow) {
      this.hostWindow.clearTimeout(this.readyTimeout);
      if (this.listener) this.hostWindow.removeEventListener('message', this.listener);
    }
    this.frame?.remove();
    this.frame = null;
    this.listener = null;
    this.hostWindow = null;
    this.contentEl.classList.remove('mn-v4-preview-host','mn-v4-hide-navbar');
    this.contentEl.replaceChildren();
    if (this.plugin.activeView === this) this.plugin.activeView = null;
    await this.plugin.flush();
  }
}

class MinimalNotesPreview extends Plugin {
  async onload() {
    this.activeView = null; this.pending = null; this.writer = null;this.writeTail=Promise.resolve();this.transition=false;
    const saved=await this.loadData();
    if(saved && saved.schemaVersion!==2)throw Error('Неизвестный формат данных Minimal Notes V4');
    this.config=saved||{schemaVersion:2,root:DEFAULT_ROOT,css:'',entries:{}};
    this.config.root=rootPath(this.config.root);
    this.addSettingTab(new PreviewSettings(this.app,this));
    this.registerView(VIEW_TYPE, leaf => new PreviewView(leaf, this));
    this.addRibbonIcon('calendar-days', 'Minimal Notes V4', () => this.openPreview());
    this.addCommand({ id: 'open-preview', name: 'Открыть Minimal Notes V4', callback: () => this.openPreview() });
  }
  async openPreview() {
    const ws = this.app.workspace;
    let leaf = this.activeView?.leaf || ws.getLeavesOfType(VIEW_TYPE)[0];
    if (!leaf) {
      leaf = ws.getLeaf('tab');
      await leaf.setViewState({ type: VIEW_TYPE, active: true });
    }
    await ws.revealLeaf(leaf);
  }
  get entry(){return this.config.entries['root:'+this.config.root]||(this.config.entries['root:'+this.config.root]=newEntry(this.config.root===DEFAULT_ROOT));}
  saveConfig(){const snapshot=JSON.parse(JSON.stringify(this.config));for(const e of Object.values(snapshot.entries)){if(e.v43){if(e.state)e.state.notes=[];e.files={};}}const job=this.writeTail.catch(()=>{}).then(()=>this.saveData(snapshot));this.writeTail=job;return job;}
  async prepare(){await this.flush();if(await refreshVault(this.app,this.config.root,this.entry))await this.saveConfig();}
  previewCSS(css){this.activeView?.frame?.contentWindow?.postMessage({channel:CHANNEL,type:'style',css:String(css)},'*');}
  async setCSS(css){this.config.css=String(css);this.previewCSS(css);await this.saveConfig();}
  async replaceView(action){if(this.transition)throw Error('Подождите завершения операции');this.transition=true;try{const had=!!this.activeView;await this.flush();if(had){const view=this.activeView;await view.onClose();this.app.workspace.detachLeavesOfType(VIEW_TYPE);}await action();await this.saveConfig();if(had||action.open)await this.openPreview();}finally{this.transition=false;}}
  async changeRoot(value){const root=rootPath(value);if(root===this.config.root)return;await ensureFolder(this.app.vault,root);await this.replaceView(async()=>{this.config.root=root;});}
  async seedDemo(){await this.prepare();if(this.entry.state?.notes.length)throw Error('В текущем корне уже есть заметки Minimal Notes');const action=async()=>{this.entry.state=null;this.entry.v43=false;};action.open=true;await this.replaceView(action);}
  enqueue(state, renameId, ack, deleteId) {
    const renameIds=this.pending?.renameIds||new Set();if(typeof renameId==='string')renameIds.add(renameId);
    const deleteIds=this.pending?.deleteIds||new Set();if(typeof deleteId==='string'&&/^[A-Za-z0-9_-]{1,200}$/.test(deleteId)&&!state.notes.some(n=>n.id===deleteId))deleteIds.add(deleteId);
    this.pending = { state, ack, renameIds, deleteIds, root:this.config.root, entry:this.entry };
    if (!this.writer) this.writer = this.drain();
  }
  async drain() {
    // Coalesce intermediate keystrokes while a disk write is in flight.
    while (this.pending) {
      const job = this.pending;
      this.pending = null;
      try {
        await syncVault(this.app,job.root,job.entry,job.state,job.renameIds);
        await deleteManagedNotes(this.app,job.root,job.entry,job.state,job.deleteIds);
        job.entry.state=job.state;job.entry.v43=true;delete job.entry.failedDraft;
        await this.saveConfig();
        job.ack(true,[...job.deleteIds]);
      } catch (error) {
        // Keep failed draft for retry/recovery; never report it as saved.
        job.entry.failedDraft=job.state;
        try{await this.saveConfig();}catch{}
        console.error('Minimal Notes preview: save failed', error);
        new Notice('Minimal Notes: '+(error.message||error));
        job.ack(false,[...job.deleteIds]);
      }
    }
    this.writer = null;
  }
  async flush() { while (this.writer) await this.writer; await this.writeTail; }
  onunload() {
    this.app.workspace.detachLeavesOfType(VIEW_TYPE);
  }
}
module.exports = MinimalNotesPreview;
