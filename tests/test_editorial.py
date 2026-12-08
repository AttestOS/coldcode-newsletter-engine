import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from live.editorial import CONFIG, quality, generate, render, check_source, CloudflareAI
from live.build_editorial import build

ARTICLE={'subject':'Make your evidence easy to find', 'dek':'A clear way to connect an application with the role.',
 'sections':[{'title':'Start with the role','body':'Read the role carefully and note the stated requirements. Look for evidence in your existing experience rather than adding unsupported claims.'},
 {'title':'Map your evidence','body':'Set the requirements beside relevant experience already in your record. Keep the wording accurate and easy for a reviewer to understand.'},
 {'title':'Review before sharing','body':'Check the document for clarity and ask someone you trust to review it. Remove anything you cannot support with truthful evidence.'}],
 'takeaway':'Use the requirements as a map, not a licence to invent.'}
class FakeAI:
 def text(self,messages,limit=1300):
  return {'pass':True,'reason':'No obvious unsupported claims.'} if limit==220 else ARTICLE
 def image(self,prompt):return b'\xff\xd8\xffexample'
class EditorialTests(unittest.TestCase):
 def test_quality_requires_complete_sections_and_rejects_danger(self):
  self.assertEqual(quality(ARTICLE),[])
  for change in ({'subject':'Buy now at https://evil.test'}, {'takeaway':'Guaranteed outcomes for every reader.'},{'sections':[]},{'dek':'<script>alert(1)</script>'}):
   self.assertTrue(quality({**ARTICLE,**change}))
 def test_block_when_source_or_critic_fails(self):
  with patch('live.editorial.check_source',side_effect=ValueError('changed')):
   self.assertEqual(generate(FakeAI(),'stpi')['state'],'blocked')
  class Bad(FakeAI):
   def text(self,messages,limit=1300):return {'pass':False,'reason':'unsupported'} if limit==220 else ARTICLE
  with patch('live.editorial.check_source',return_value='2026-12-08T00:00:00+00:00'):
   self.assertEqual(generate(Bad(),'stpi')['state'],'blocked')
 def test_image_failure_blocks(self):
  class Bad(FakeAI):
   def image(self,prompt):raise ValueError('failure')
  with patch('live.editorial.check_source',return_value='2026-12-08T00:00:00+00:00'):
   self.assertEqual(generate(Bad(),'stpi')['state'],'blocked')
 def test_draft_renderer_escapes_model_output_and_has_review_status(self):
  a={**ARTICLE,'subject':'A <test> & reason'}
  page=render('stpi',{'article':a,'checked_at':'2026-12-08T00:00:00+00:00'},'2026-12-08')
  self.assertIn('A &lt;test&gt; &amp; reason',page)
  self.assertIn('NOT APPROVED FOR SENDING',page);self.assertIn('hero.jpg',page)
 def test_hold_and_private_data_absent(self):
  self.assertNotIn('openpractice',CONFIG);self.assertNotIn('kiln',CONFIG)
  with tempfile.TemporaryDirectory() as d, patch('live.build_editorial.generate',return_value={'state':'blocked','reason':'source unavailable'}):
   result=build(d,'2026-12-08',FakeAI())
   self.assertEqual(len(result),8)
   self.assertFalse((Path(d)/'newsletter'/'kiln').exists())
   self.assertIn('on hold',(Path(d)/'newsletter'/'index.html').read_text())
 def test_call_limit_fails_closed(self):
  ai=CloudflareAI('a'*32,'token',0)
  with self.assertRaises(ValueError):ai.run('ignored',{})

class ReuseAndRedirectTests(unittest.TestCase):
 def test_known_commercial_license_required_before_any_fetch_or_ai(self):
  from live.editorial import rights_ok
  cfg=CONFIG['stpi']
  self.assertTrue(rights_ok(cfg))
  for rights in (None, {}, {**cfg['rights'],'license':'CC BY-NC 3.0 IGO'},
                 {**cfg['rights'],'license_url':'https://evil.example/'}):
   self.assertFalse(rights_ok({**cfg,'rights':rights}))
  with patch.dict(CONFIG, {'no_rights':{'title':'Undocumented'}}), patch('live.editorial.check_source') as source:
   self.assertEqual(generate(FakeAI(),'no_rights')['state'],'blocked')
   source.assert_not_called()
 def test_redirect_rejected_before_off_origin_request(self):
  import urllib.request
  from live.editorial import SameOriginRedirect, _origin
  h=SameOriginRedirect(_origin('https://source.test/a'))
  req=urllib.request.Request('https://source.test/a')
  for target in ('https://other.test/b','http://source.test/b','https://source.test:8443/b','https://user@source.test/b'):
   with self.assertRaises(ValueError):h.redirect_request(req,None,302,'Found',{},target)
  self.assertEqual(h.redirect_request(req,None,302,'Found',{},'https://source.test/b').full_url,'https://source.test/b')
 def test_source_final_origin_and_source_changed_fail(self):
  class Response:
   status=200
   def __enter__(self):return self
   def __exit__(self,*a):pass
   def __init__(self,url,body):self.url=url;self.body=body
   def geturl(self):return self.url
   def read(self,n):return self.body
  cfg={'source':'https://source.test/article','quote':'Exact verified sentence.'}
  self.assertTrue(check_source(cfg,lambda *a,**kw:Response(cfg['source'],b'<p>Exact verified sentence.</p>')))
  with self.assertRaises(ValueError):check_source(cfg,lambda *a,**kw:Response('https://other.test/x',b'Exact verified sentence.'))
  with self.assertRaises(ValueError):check_source(cfg,lambda *a,**kw:Response(cfg['source'],b'<p>Changed source</p>'))
 def test_attribution_is_rendered_with_license_and_changes(self):
  page=render('stpi',{'article':ARTICLE,'checked_at':'2026-12-07T00:00:00+00:00'},'2026-12-07')
  for text in ('World Bank','CC BY 3.0 IGO','https://creativecommons.org/licenses/by/3.0/igo/','Changes:','does not endorse','rights review'):
   self.assertIn(text,page)
 def test_review_output_has_markdown_attribution(self):
  result={'state':'review','article':ARTICLE,'checked_at':'2026-12-07T00:00:00+00:00','image':b'fake'}
  with tempfile.TemporaryDirectory() as d, patch('live.build_editorial.generate',return_value=result):
   # Build is called with a single permitted source to isolate the attribution path.
   with patch.dict(CONFIG, {'stpi':CONFIG['stpi']},clear=True):build(d,'2026-12-07',FakeAI())
   txt=(Path(d)/'newsletter'/'stpi'/'issue.md').read_text()
   self.assertIn('CC BY 3.0 IGO',txt);self.assertIn('Changes:',txt);self.assertIn('not approved for sending',txt)

if __name__=='__main__':unittest.main()
