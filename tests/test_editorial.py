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
if __name__=='__main__':unittest.main()
