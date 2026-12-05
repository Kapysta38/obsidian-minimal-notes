// Build and copy only plugin release files; never touch data.json.
import { watch } from 'node:fs';
import { mkdir, copyFile } from 'node:fs/promises';
import { execFileSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
import path from 'node:path';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'..');
const vault=process.argv[2];
if(!vault){console.error('Usage: npm run dev -- "C:/path/to/vault"');process.exit(1);}
const target=path.resolve(vault,'.obsidian','plugins','minimal-notes-v4');
let timer,busy=false,again=false;
async function build(){if(busy){again=true;return;}busy=true;try{execFileSync(process.execPath,[path.join(root,'scripts/build.mjs')],{stdio:'inherit'});await mkdir(target,{recursive:true});for(const file of ['main.js','manifest.json','styles.css'])await copyFile(path.join(root,'dist','minimal-notes-v4',file),path.join(target,file));console.log('Updated '+target);}catch(e){console.error(e.message);}finally{busy=false;if(again){again=false;build();}}}
await build();if(process.argv.includes('--once'))process.exit(0);
for(const p of ['src','scripts','manifest.json','styles.css'])watch(path.join(root,p),()=>{clearTimeout(timer);timer=setTimeout(build,200)});
console.log('Watching source files. Reload the plugin in Obsidian to see changes.');
