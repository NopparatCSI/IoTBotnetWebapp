"""Publish readable links while keeping frozen experiment documents byte-exact."""
from pathlib import Path
import hashlib,json,os,re

ROOT=Path(__file__).resolve().parents[1]
MIGRATION=ROOT/'docs/organization/migration_v2'


def sha(path):
    with path.open('rb') as stream:return hashlib.file_digest(stream,'sha256').hexdigest()


def collect():
    mapping=json.loads((MIGRATION/'DOCUMENT_LOCATIONS.json').read_text(encoding='utf-8'))
    records=[];targets={}
    for row in mapping['documents']:
        canonical=ROOT/row['canonical_path']
        if row['legacy_runtime_path']:
            published=ROOT/'docs/reading'/canonical.relative_to(ROOT/'docs')
            records.append(dict(original=ROOT/row['original_name'],source=canonical,published=published,kind='relocated_root_document'))
        else:published=canonical
        targets[str((ROOT/row['original_name']).resolve()).casefold()]=published
        targets[str(canonical.resolve()).casefold()]=published
    layout=ROOT/'configs/compat/runtime_layout.json'
    if layout.exists():
        data=json.loads(layout.read_text(encoding='utf-8'))
        for row in data['files']+data['directories']:
            targets[str((ROOT/row['original_path']).resolve()).casefold()]=ROOT/row['canonical_path']
    # The previous top-level code index has also moved into the document tree.
    targets[str((ROOT/'experiments/README.md').resolve()).casefold()]=ROOT/'docs/development/CODE_MAP_TH.md'
    skip={'source_snapshot','external_sources','_plot_dependencies','models','cache','train_device_features','fingerprint_index','__pycache__'}
    for folder,dirs,files in os.walk(ROOT/'results'):
        dirs[:]=[n for n in dirs if n not in skip]
        for name in files:
            if not name.endswith('.md'):continue
            source=Path(folder)/name;published=ROOT/'docs/reports'/source.relative_to(ROOT/'results')
            records.append(dict(original=source,source=source,published=published,kind='sealed_report_reading_copy'))
            targets[str(source.resolve()).casefold()]=published
    return records,targets


def rewrite(text,original,targets):
    def target(value):
        value=value.strip();bracket=value.startswith('<') and value.endswith('>')
        value=value.strip('<>')
        if value.startswith(('http://','https://','mailto:','#')):return value
        path,mark,fragment=value.partition('#')
        if not path:return value
        p=Path(path);p=p if p.is_absolute() else original.parent/p
        key=str(p.resolve()).casefold();p=targets.get(key,p.resolve())
        return p.as_posix()+('#'+fragment if mark else '')
    text=re.sub(r'\]\(([^)\n]+)\)',lambda m:']('+target(m.group(1))+')',text)
    return re.sub(r'^(\[[^\]]+\]:)\s*(.+)$',lambda m:m.group(1)+' '+target(m.group(2)),text,flags=re.M)


def fix_table_separators(text):
    lines=text.splitlines(keepends=True);changes=0;fenced=False
    for i,line in enumerate(lines):
        if line.startswith('```'):fenced=not fenced;continue
        if fenced or i==0 or not re.fullmatch(r'\|(?:\s*:?-+:?\s*\|)+\s*',line):continue
        previous=lines[i-1]
        if not previous.startswith('|'):continue
        expected=len(re.findall(r'(?<!\\)\|',previous))-1
        cells=line.strip().split('|')[1:-1]
        if len(cells)!=expected:
            cells=(cells+[' --- ']*expected)[:expected]
            lines[i]='|'+'|'.join(cells)+'|\n';changes+=1
    return ''.join(lines),changes


def main():
    records,targets=collect();registry=[]
    for row in records:
        source=row['source'];out=row['published'];out.parent.mkdir(parents=True,exist_ok=True)
        content=source.read_text(encoding='utf-8-sig')
        header='> ฉบับอ่านที่ปรับลิงก์และรูปแบบตารางตามโครงสร้างใหม่ สร้างจาก [ต้นฉบับ]('+source.as_posix()+') โดยคงต้นฉบับไว้ตามหลักฐานเดิม ไม่แก้ฉบับสร้างอัตโนมัตินี้โดยตรง\n\n'
        body,formatting=fix_table_separators(rewrite(content,row['original'],targets))
        out.write_text(header+body,encoding='utf-8')
        registry.append(dict(original_path=row['original'].relative_to(ROOT).as_posix(),source_path=source.relative_to(ROOT).as_posix(),published_path=out.relative_to(ROOT).as_posix(),kind=row['kind'],source_sha256=sha(source),published_sha256=sha(out),table_separator_format_adjustments=formatting))
    (MIGRATION/'READING_VIEWS.json').write_text(json.dumps(registry,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    print('Published reading editions: '+str(len(registry)))
    return records,targets


if __name__=='__main__':main()
