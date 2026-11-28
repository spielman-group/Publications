import io,json,tempfile,unittest,hashlib,sys
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
import upload_pdf as u
import export_bibliography as e
class ArchiveTests(unittest.TestCase):
 def test_public_filter(self):
  self.assertFalse(e.public_entry({'ID':'Private'},{'publication_status':'in_preparation'}))
  self.assertTrue(e.public_entry({'eprint':'2601.01234'},{'publication_status':'submitted'}))
  self.assertTrue(e.public_entry({}, {'publication_status':'published'}))
 def test_export_removes_private_fields_preserves_urls(self):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);b=d/'in.bib';t=d/'state.toml';o=d/'out.bib'
   b.write_text('@misc{Public, title={A {B} title}, url={https://arxiv.org/abs/2601.01234}, eprint={2601.01234}, file={/Users/example/private.pdf}}\n@misc{Private,title={Unreleased}}')
   t.write_text('[papers.Public]\npublication_status="submitted"\n[papers.Private]\npublication_status="in_preparation"\n')
   before=b.read_bytes();self.assertEqual(e.export(b,t,o),(1,['Private']));self.assertEqual(b.read_bytes(),before)
   self.assertNotIn('/Users/',o.read_text());self.assertIn('https://arxiv.org/abs/2601.01234',o.read_text());self.assertNotIn('Unreleased',o.read_text())
 def run_upload(self, draft=False, conflict=False, bad_download=False):
  with tempfile.TemporaryDirectory() as td:
   d=Path(td);p=d/'paper.pdf';p.write_bytes(b'%PDF-test');h=hashlib.sha256(p.read_bytes()).hexdigest()
   row={'name':'Key__paper.pdf','size':len(p.read_bytes()),'digest':'sha256:'+('bad' if conflict else h),'browser_download_url':'https://example.test/final.pdf'}
   early=dict(row,browser_download_url='https://example.test/temporary.pdf')
   calls=[]
   def gh(*args):
    calls.append(args)
    if args[0]=='api':return json.dumps([[{'id':123,'tag_name':'paper-Key-v1','draft':draft}]])
    return ''
   with patch.object(u,'gh',gh),patch.object(u,'assets',side_effect=([early],[row]) if draft else [[row]]),patch.object(u,'urlopen',return_value=io.BytesIO(b'wrong' if bad_download else p.read_bytes())) as download:
    if conflict or bad_download:
     with self.assertRaises(ValueError):u.upload(p,'Key','paper-Key-v1','Key',d/'catalog.json')
     self.assertFalse((d/'catalog.json').exists())
    else:
     result=u.upload(p,'Key','paper-Key-v1','Key',d/'catalog.json');self.assertEqual(result['sha256'],h)
     self.assertEqual(download.call_args.args[0],row['browser_download_url']);self.assertFalse(any('upload' in c for c in calls))
 def test_idempotent_reuse(self):self.run_upload()
 def test_draft_url_refreshed(self):self.run_upload(draft=True)
 def test_conflict_refused(self):self.run_upload(conflict=True)
 def test_download_mismatch_refused(self):self.run_upload(bad_download=True)
if __name__=='__main__':unittest.main()
