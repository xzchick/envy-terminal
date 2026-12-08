import socket
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from envy_terminal import cli, features

class ResearchTests(unittest.TestCase):
 def test_private_web_addresses_rejected(self):
  address=[(socket.AF_INET,socket.SOCK_STREAM,6,'',('127.0.0.1',80))]
  with patch.object(socket,'getaddrinfo',return_value=address):
   with self.assertRaises(ValueError):cli.validate_url('http://example.invalid/private')
 def test_url_credentials_rejected(self):
  with self.assertRaises(ValueError):cli.validate_url('https://user:password@example.invalid/')
 def test_paid_pacer_not_automated(self):
  with self.assertRaises(ValueError):cli.validate_url('https://pcl.uscourts.gov/')
 def test_offline_denies_web(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=features.LocalStore(Path(tmp));app=cli.Research(store);app.online=False
   self.assertFalse(app.call_tool('web_search',{'query':'test'})['access_succeeded'])
   self.assertFalse(app.call_tool('read_url',{'url':'https://example.invalid/'})['access_succeeded'])
   store.db.close()
 def test_library_range_clamped_at_end(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=features.LocalStore(Path(tmp)/'data');p=Path(tmp)/'test.txt';p.write_text('A fictional record for testing.')
   store.add_document(p,'/nonexistent');app=cli.Research(store)
   result=app.library_search('fictional')[0]
   self.assertEqual(len(app.read_document_pages(result['id'],1,20)),1)
   with self.assertRaises(ValueError):app.read_document_pages(result['id'],2,1)
   store.db.close()
 def test_long_attachment_pages_with_next_offset(self):
  with tempfile.TemporaryDirectory() as tmp:
   store=features.LocalStore(Path(tmp)/'data');p=Path(tmp)/'script.txt';p.write_text('x'*50000)
   app=cli.Research(store);app.attach(str(p))
   # The attach message says the file is only partly shown and where to continue.
   self.assertIn('read_source with source_id S1 and offset 24000',app.messages[-1]['content'])
   short=Path(tmp)/'short.txt';short.write_text('A fictional record for testing.');app.attach(str(short))
   self.assertIn('cite this file as [S2]',app.messages[-1]['content'])
   self.assertNotIn('rest is unread',app.messages[-1]['content'])
   first=app.read_source('S1')
   self.assertTrue(first['more_available']);self.assertEqual(first['next_offset'],24000)
   second=app.read_source('S1',first['next_offset'])
   self.assertEqual(second['next_offset'],48000)
   last=app.read_source('S1',second['next_offset'])
   self.assertFalse(last['more_available']);self.assertNotIn('next_offset',last);self.assertEqual(len(last['text']),2000)
   # A text attachment has no PDF pages; the error points the model back to read_source.
   error=app.call_tool('read_document_pages',{'source_id':'S1','start_page':2})
   self.assertFalse(error['access_succeeded']);self.assertIn('next_offset',error['error'])
   store.db.close()
 def test_attached_pdf_without_pdf_name_reads_pages(self):
  from pypdf import PdfWriter
  with tempfile.TemporaryDirectory() as tmp:
   writer=PdfWriter()
   for _ in range(8):writer.add_blank_page(width=200,height=200)
   p=Path(tmp)/'scan';writer.write(p)
   store=features.LocalStore(Path(tmp)/'data');app=cli.Research(store);app.attach(str(p))
   # The attach note points to read_document_pages, so that call must work for a PDF with no .pdf name.
   self.assertIn('read_document_pages with source_id S1 and start_page 6',app.messages[-1]['content'])
   pages=app.call_tool('read_document_pages',{'source_id':'S1','start_page':6})
   self.assertNotIn('error',pages);self.assertTrue(pages['text'].startswith('Total PDF pages: 8. Read pages 6–8.'))
   store.db.close()
if __name__=='__main__':unittest.main()
