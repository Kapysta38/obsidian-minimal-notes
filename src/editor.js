// Minimal Notes editor: plain Markdown source, rendered preview, native undo on keyboard edits.
const eb=$('editbody'), ep=$('editpreview'), formatButton=$('format'), previewButton=$('previewtoggle');
let editorPreview=false, formatRange=null, editGesture=null, touchTimer=null, formatSuppressed=false;
const formatIcons={bold:'B',italic:'I',underline:'U',strike:'S',highlight:'==',heading:'#',bullet:'•',number:'1.',check:'☑',link:'↗',wiki:'[[ ]]',code:'` `',quote:'›'};
function editorSelection(){const sel=getSelection();if(!sel||!sel.rangeCount||!eb.contains(sel.anchorNode)||!eb.contains(sel.focusNode))return null;return sel.getRangeAt(0).cloneRange();}
function editorLine(r){let node=r.startContainer;if(node===eb)return eb.children[Math.min(r.startOffset,eb.children.length-1)]||eb.firstElementChild;while(node&&node.parentNode!==eb)node=node.parentNode;return node?.nodeType===1?node:null;}
function lineText(line){return line?.innerText.replace(/\n$/,'').replace(/\u00a0/g,' ')||'';}
function setRange(r){eb.focus({preventScroll:true});const sel=getSelection();sel.removeAllRanges();sel.addRange(r);}
function selectLine(line){const r=document.createRange();r.selectNodeContents(line);setRange(r);return r;}
function insertMarkdown(text){document.execCommand('insertText',false,text);saveBody();}
function wrapMarkdown(left,right,placeholder){const r=editorSelection();if(!r)return;const value=r.toString()||placeholder;insertMarkdown(left+value+right);}
function listCommand(prefix){const r=editorSelection();if(!r)return;const line=editorLine(r);if(!line)return;const raw=lineText(line),clean=raw.replace(/^(\s*)(?:(?:[-+*]|\d+\.)\s+(?:\[[ xX]\]\s+)?|#{1,6}\s+|>\s+)/,'$1');selectLine(line);insertMarkdown(prefix+clean);}
function showEditorFormat(){if(editorPreview||!editId)return;formatRange=editorSelection()||formatRange;if(!formatRange||!eb.contains(formatRange.startContainer)){const r=document.createRange();r.selectNodeContents(eb.lastElementChild||eb);r.collapse(false);formatRange=r;}modal(`<div class="sectionhead"><h3>Форматирование</h3><button class="icon" data-closemodal>${I('close')}</button></div><div class="formatgrid">${[['bold','Жирный'],['italic','Курсив'],['underline','Подчёркнутый'],['strike','Зачёркнутый'],['highlight','Выделение'],['heading','Заголовок'],['bullet','Список'],['number','Нумерация'],['check','Чекбокс'],['quote','Цитата'],['code','Код'],['link','Ссылка'],['wiki','Ссылка Obsidian']].map(([key,label])=>`<button class="formatitem" data-format="${key}"><b class="fmt-${key}">${formatIcons[key]}</b><span>${label}</span></button>`).join('')}</div>`);}
function linkDialog(wiki=false){const selected=formatRange?.toString()||'';modal(`<div class="sectionhead"><h3>${wiki?'Ссылка Obsidian':'Ссылка'}</h3><button class="icon" data-closemodal>${I('close')}</button></div><form id="linkform"><label class="formlabel" for="linktext">Текст ссылки</label><input id="linktext" class="field" value="${esc(selected)}" placeholder="Название"><label class="formlabel" for="linkurl">${wiki?'Имя заметки или путь':'Адрес (https://)'}</label><input id="linkurl" class="field" required placeholder="${wiki?'Работа/Планы':'https://example.com'}"><div class="formrow"><button type="button" class="textbtn" data-closemodal>Отмена</button><button type="submit" class="primary">Вставить</button></div></form>`);$('linkurl').focus();$('linkform').onsubmit=e=>{e.preventDefault();const url=$('linkurl').value.trim(),label=$('linktext').value.trim();if(wiki?(!url||/[\[\]|\r\n]/.test(url)):!/^https?:\/\/[^\s()<>]+$/i.test(url)){toast('Проверьте адрес ссылки');return;}closeModal();if(formatRange)setRange(formatRange);const safeLabel=label.replace(/[\[\]|\r\n]/g,'');insertMarkdown(wiki?`[[${url}${safeLabel?'|'+safeLabel:''}]]`:`[${safeLabel||url}](${url})`);formatRange=null;};}
function applyFormat(key){if(key==='link'||key==='wiki'){linkDialog(key==='wiki');return;}closeModal();if(formatRange)setRange(formatRange);formatRange=null;switch(key){case'bold':wrapMarkdown('**','**','текст');break;case'italic':wrapMarkdown('*','*','текст');break;case'underline':wrapMarkdown('<u>','</u>','текст');break;case'strike':wrapMarkdown('~~','~~','текст');break;case'highlight':wrapMarkdown('==','==','текст');break;case'code':wrapMarkdown('`','`','код');break;case'heading':listCommand('## ');break;case'bullet':listCommand('- ');break;case'number':listCommand('1. ');break;case'check':listCommand('- [ ] ');break;case'quote':listCommand('> ');break;}}
formatButton.addEventListener('pointerdown',e=>{formatRange=editorSelection();if(e.pointerType==='mouse')e.preventDefault();});formatButton.onclick=showEditorFormat;
eb.addEventListener('contextmenu',e=>{e.preventDefault();if(!formatSuppressed)showEditorFormat();});
document.addEventListener('click',e=>{const b=e.target.closest('[data-format]');if(b){applyFormat(b.dataset.format);}});
eb.addEventListener('keydown',e=>{if(e.isComposing)return;
  if((e.ctrlKey||e.metaKey)&&!e.altKey){const key=e.key.toLowerCase(),map={b:'bold',i:'italic',u:'underline',k:'link'};if(map[key]){e.preventDefault();formatRange=editorSelection();applyFormat(map[key]);return;}}
  if(e.key!=='Enter'||e.shiftKey||e.ctrlKey||e.metaKey||e.altKey)return;
  const r=editorSelection();if(!r||!r.collapsed)return;const line=editorLine(r),raw=lineText(line),m=/^(\s*)([-+*]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.*)$/.exec(raw);if(!m)return;
  e.preventDefault();
  if(!m[4].trim()){selectLine(line);document.execCommand('delete',false);saveBody();return;}
  const marker=/^\d/.test(m[2])?String(parseInt(m[2],10)+1)+m[2].slice(-1):m[2];
  // Native paragraph split preserves undo/selection and the first-line typography.
  document.execCommand('insertParagraph',false);insertMarkdown(m[1]+marker+' '+(m[3]!==undefined?'[ ] ':''));
});
// Render a deliberately limited, safe Markdown subset. Never inject raw user HTML.
function inlineMarkdown(text,parent){
  const re=/(\[\[([^\]\n]+)\]\]|\[([^\]\n]+)\]\((https?:\/\/[^\s)]+)\)|\*\*([^*\n]+)\*\*|__([^_\n]+)__|\*([^*\n]+)\*|_([^_\n]+)_|~~([^~\n]+)~~|==([^=\n]+)==|<u>([^\n]*?)<\/u>|`([^`\n]+)`)/gi;let pos=0;
  for(const m of text.matchAll(re)){parent.append(document.createTextNode(text.slice(pos,m.index)));let node;
    if(m[2]||m[4]){node=document.createElement('a');node.href='#';const [target,label]=m[2]?m[2].split('|'):[];node.textContent=m[2]?(label||target):m[3];node.onclick=e=>{e.preventDefault();const value=m[2]?target:m[4];if(typeof CHANNEL!=='undefined')parentWindowLink(value,!!m[2]);else if(!m[2])window.open(value,'_blank','noopener,noreferrer');};}
    else{const [tag,value]=m[5]||m[6]?['strong',m[5]||m[6]]:m[7]||m[8]?['em',m[7]||m[8]]:m[9]?['s',m[9]]:m[10]?['mark',m[10]]:m[11]!==undefined?['u',m[11]]:['code',m[12]];node=document.createElement(tag);node.textContent=value;}
    parent.append(node);pos=m.index+m[0].length;
  }parent.append(document.createTextNode(text.slice(pos)));
}
function parentWindowLink(value,wiki){window.parent.postMessage({channel:CHANNEL,type:'open-link',id:editId,value,wiki},'*');}
function renderMarkdownPreview(){const n=currentNote();if(!n)return;ep.replaceChildren();let list=null,listKind='',code=null;const lines=n.body.split('\n');for(let i=0;i<lines.length;i++){let raw=lines[i];if(/^\s*```/.test(raw)){if(code){code=null;}else{const pre=document.createElement('pre');code=document.createElement('code');pre.append(code);ep.append(pre);}list=null;continue;}if(code){code.append(document.createTextNode(raw+'\n'));continue;}
  const m=/^(\s*)([-+*]|\d+[.)])\s+(?:\[([ xX])\]\s+)?(.*)$/.exec(raw);let el;
  if(m&&i!==0){const kind=/^\d/.test(m[2])?'ol':'ul';if(!list||listKind!==kind){list=document.createElement(kind);if(kind==='ol')list.start=parseInt(m[2]);ep.append(list);listKind=kind;}el=document.createElement('li');el.style.marginLeft=Math.min(m[1].length,12)+'ch';list.append(el);if(m[3]!==undefined){el.classList.add('taskline');const cb=document.createElement('input');cb.type='checkbox';cb.checked=m[3].toLowerCase()==='x';cb.setAttribute('aria-label','Отметить пункт');cb.onchange=()=>{const parts=n.body.split('\n');parts[i]=parts[i].replace(/^(\s*(?:[-+*]|\d+[.)])\s+)\[[ xX]\]/,`$1[${cb.checked?'x':' '}]`);n.body=parts.join('\n');eb.innerHTML=n.body.split('\n').map(l=>`<div>${esc(l)||'<br>'}</div>`).join('');touchNote(n);renderMarkdownPreview();};el.append(cb);}inlineMarkdown(m[4],el);continue;}
  list=null;if(/^\s*([-*_])(?:\s*\1){2,}\s*$/.test(raw)&&i!==0){ep.append(document.createElement('hr'));continue;}
  const h=/^(#{1,6})\s+(.*)$/.exec(raw),quote=/^>\s?(.*)$/.exec(raw);el=document.createElement(i===0?'h1':h?'h'+h[1].length:quote?'blockquote':'div');if(i===0)el.classList.add('previewtitle');inlineMarkdown(h?h[2]:quote?quote[1]:raw,el);if(!raw)el.append(document.createElement('br'));ep.append(el);
}}
function setEditorPreview(value){if(value)saveBody();editorPreview=value;eb.hidden=value;ep.hidden=!value;formatButton.hidden=value;previewButton.setAttribute('aria-pressed',String(value));previewButton.title=value?'Редактировать Markdown':'Просмотр форматирования';previewButton.innerHTML=value?'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="m14 5 5 5M4 20l5-1 12-12-5-5L4 14z"/></svg>':'<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7"><path d="M2 12s4-7 10-7 10 7 10 7-4 7-10 7S2 12 2 12Z"/><circle cx="12" cy="12" r="3"/></svg>';if(value)renderMarkdownPreview();}
previewButton.onclick=()=>setEditorPreview(!editorPreview);setEditorPreview(false);
// Rightward edge swipe closes a note. Touch starting in editable text away from the
// edge is left to native selection; horizontal swipes on non-editable surfaces work both ways.
const editSurface=$('editor');
function startEditGesture(e){if(!editId||!$('modal').hidden||e.button>0||e.target.closest('button,input,textarea,select,a'))return;const rect=editSurface.getBoundingClientRect(),edge=e.clientX-rect.left<=30;const inText=eb.contains(e.target);editGesture={x:e.clientX,y:e.clientY,id:e.pointerId,edge,inText,type:e.pointerType};}
editSurface.addEventListener('pointerdown',startEditGesture);
editSurface.addEventListener('pointerup',e=>{if(!editGesture||e.pointerId!==editGesture.id)return;const g=editGesture;editGesture=null;const dx=e.clientX-g.x,dy=e.clientY-g.y;if(Math.abs(dy)>Math.abs(dx)*.55||Math.abs(dx)<85||(!g.edge&&g.inText)||(g.edge&&dx<0))return;if(!editId||!$('modal').hidden)return;e.preventDefault();closeEditor();});
editSurface.addEventListener('pointercancel',()=>editGesture=null);
// A long press in text opens the same formatting sheet, provided the finger did not move.
let pressPoint=null;
eb.addEventListener('touchstart',e=>{if(e.touches.length!==1)return;const t=e.touches[0];pressPoint={x:t.clientX,y:t.clientY};clearTimeout(touchTimer);touchTimer=setTimeout(()=>{if(!pressPoint||!editId||editorPreview)return;showEditorFormat();formatSuppressed=true;setTimeout(()=>formatSuppressed=false,700);},650);},{passive:true});
eb.addEventListener('touchmove',e=>{const t=e.touches[0];if(!t||!pressPoint||Math.hypot(t.clientX-pressPoint.x,t.clientY-pressPoint.y)>10){clearTimeout(touchTimer);pressPoint=null;}},{passive:true});
for(const ev of ['touchend','touchcancel'])eb.addEventListener(ev,()=>{clearTimeout(touchTimer);pressPoint=null;},{passive:true});

// Horizontal trackpad gesture: ignore vertical scrolling, zoom and scrollable code blocks.
let editWheel=0,editWheelTimer;
editSurface.addEventListener('wheel',e=>{if(!editId||!$('modal').hidden||e.ctrlKey||Math.abs(e.deltaX)<Math.abs(e.deltaY)*1.8||Math.abs(e.deltaX)<1)return;let t=e.target;while(t&&t!==editSurface){if(t.scrollWidth>t.clientWidth+4&&['auto','scroll'].includes(getComputedStyle(t).overflowX))return;t=t.parentElement;}e.preventDefault();clearTimeout(editWheelTimer);editWheelTimer=setTimeout(()=>editWheel=0,220);editWheel+=e.deltaX*(e.deltaMode===1?16:e.deltaMode===2?400:1);if(Math.abs(editWheel)>=85){editWheel=0;closeEditor();}},{passive:false});
