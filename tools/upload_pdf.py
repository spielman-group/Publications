#!/usr/bin/env python3
"""Upload an authorized, verified published PDF using GitHub CLI; verify public bytes.
No credentials are read by this script: gh manages authentication for API operations.
"""
import argparse,hashlib,json,re,subprocess,tempfile,unicodedata
from pathlib import Path
from urllib.request import urlopen
from urllib.parse import quote

REPO='spielman-group/Publications'
def gh(*args):
    return subprocess.check_output(['gh',*map(str,args)],text=True)
def sha(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for b in iter(lambda:f.read(1024*1024),b''):h.update(b)
    return h.hexdigest()
def assets(release_id):
    pages=json.loads(gh('api',f'repos/{REPO}/releases/{release_id}/assets?per_page=100','--paginate','--slurp'))
    return [a for page in pages for a in page]
def upload(pdf,key,tag,title,manifest,name=None):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',key):raise ValueError('Invalid citation key')
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]*',tag):raise ValueError('Invalid release tag')
    if not pdf.is_file() or pdf.read_bytes()[:5]!=b'%PDF-':raise ValueError('Expected an existing PDF')
    name=name or pdf.name
    if Path(name).name!=name or not name.lower().endswith('.pdf'):raise ValueError('Expected a PDF basename')
    name=re.sub(r'[^A-Za-z0-9._-]','_',unicodedata.normalize('NFKD',name).encode('ascii','ignore').decode())
    name=re.sub('_+','_',name)
    digest=sha(pdf)
    # Listing avoids treating authentication/network failures as missing releases.
    pages=json.loads(gh('api',f'repos/{REPO}/releases?per_page=100','--paginate','--slurp'))
    release=next((r for page in pages for r in page if r['tag_name']==tag),None)
    if release is None:
        gh('release','create',tag,'--repo',REPO,'--draft','--title',title,'--notes','Published-paper PDFs. See Publications.bib and catalog.json in the repository for citations and verified download information.')
        pages=json.loads(gh('api',f'repos/{REPO}/releases?per_page=100','--paginate','--slurp'))
        release=next(r for page in pages for r in page if r['tag_name']==tag)
    current=next((a for a in assets(release['id']) if a['name']==name),None)
    if current:
        if current['size']!=pdf.stat().st_size or current.get('digest')!='sha256:'+digest:
            raise ValueError('Existing asset differs; stop and resolve the discrepancy. Never clobber a published paper.')
    else:
        with tempfile.TemporaryDirectory() as td:
            staged=Path(td)/name
            # Keep the source untouched; the temporary name uses the chosen descriptive filename.
            staged.symlink_to(pdf.resolve())
            gh('release','upload',tag,staged,'--repo',REPO)
        current=next(a for a in assets(release['id']) if a['name']==name)
        if current['size']!=pdf.stat().st_size or current.get('digest')!='sha256:'+digest:
            raise ValueError('Uploaded asset digest or size mismatch')
    if release['draft']:
        gh('release','edit',tag,'--repo',REPO,'--draft=false','--latest=false')
        current=next(a for a in assets(release['id']) if a['name']==name)
    url=current['browser_download_url'];h=hashlib.sha256();size=0
    with urlopen(url,timeout=120) as r:
        for chunk in iter(lambda:r.read(1024*1024),b''):h.update(chunk);size+=len(chunk)
    if h.hexdigest()!=digest or size!=pdf.stat().st_size:raise ValueError('Public download does not match source')
    data=json.loads(manifest.read_text()) if manifest.exists() else {'schema_version':1,'repository':REPO,'papers':{}}
    row={'filename':name,'url':url,'sha256':digest,'bytes':size,'release':tag}
    paper=data['papers'].setdefault(key,{'files':[]})
    paper['files']=[f for f in paper['files'] if f['url']!=url and f['sha256']!=digest]+[row]
    temp=manifest.with_suffix('.json.tmp');temp.write_text(json.dumps(data,ensure_ascii=False,indent=2)+'\n');temp.replace(manifest)
    return row
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--pdf',type=Path,required=True);p.add_argument('--key',required=True)
    p.add_argument('--tag',default='papers');p.add_argument('--title',default='Papers');p.add_argument('--name',help='Existing descriptive BibDesk filename; spaces become underscores');p.add_argument('--publish',action='store_true',help='Perform the already-authorized public upload')
    p.add_argument('--manifest',type=Path,default=Path(__file__).resolve().parents[1]/'catalog.json')
    a=p.parse_args()
    if not a.publish:p.error('Read the workflow and pass --publish only for an authorized upload.')
    print(json.dumps(upload(a.pdf,a.key,a.tag,a.title,a.manifest,a.name)))
