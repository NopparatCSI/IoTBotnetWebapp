// Offline bootstrap: copy installed packages; never write to the source checkout.
import fs from 'node:fs';
import path from 'node:path';
import {fileURLToPath} from 'node:url';
const root=path.resolve(path.dirname(fileURLToPath(import.meta.url)),'../frontend');
const source=process.argv[2];
if(!source||!fs.existsSync(source))throw new Error('Pass an existing node_modules directory');
const modules=path.join(root,'node_modules');
fs.mkdirSync(modules,{recursive:true});
const copied=new Map();
function findPackage(start,name){let current=start;while(true){const found=path.join(current,'node_modules',name);if(fs.existsSync(path.join(found,'package.json')))return found;const parent=path.dirname(current);if(parent===current)break;current=parent;}return null;}
function copy(directory){const real=fs.realpathSync(directory);const manifest=JSON.parse(fs.readFileSync(path.join(real,'package.json'),'utf8'));if(copied.has(manifest.name)){if(copied.get(manifest.name).version!==manifest.version)throw new Error('Conflicting version: '+manifest.name);return;}
const target=path.resolve(modules,manifest.name);if(!target.startsWith(modules+path.sep))throw new Error('Invalid package name');
fs.cpSync(real,target,{recursive:true,dereference:true,filter:p=>!p.split(path.sep).includes('.cache')});
copied.set(manifest.name,{version:manifest.version,source:real});
for(const dep of Object.keys(manifest.dependencies??{})){const found=findPackage(real,dep);if(!found)throw new Error(`Missing ${manifest.name} dependency ${dep}`);copy(found);}
for(const dep of Object.keys(manifest.optionalDependencies??{})){const found=findPackage(real,dep);if(found)copy(found);}
}
const selected=['react','react-dom','lucide-react','@types/react','@types/react-dom','typescript','vite'];
selected.forEach(name=>copy(path.join(source,name)));
const project=JSON.parse(fs.readFileSync(path.join(root,'package.json'),'utf8'));
for(const group of ['dependencies','devDependencies'])for(const name of Object.keys(project[group])){if(copied.has(name))project[group][name]=copied.get(name).version;else delete project[group][name];}
project.scripts={dev:'node node_modules/vite/bin/vite.js --host 127.0.0.1',build:'node node_modules/typescript/bin/tsc -b && node node_modules/vite/bin/vite.js build'};
fs.writeFileSync(path.join(root,'package.json'),JSON.stringify(project,null,2)+'\n');
fs.writeFileSync(path.join(root,'offline-dependencies.json'),JSON.stringify({note:'Existing installed packages copied as independent files; source directories were read only. Fresh npm install uses package.json.',packages:Object.fromEntries(copied)},null,2)+'\n');
console.log('Copied '+copied.size+' packages into '+modules);
