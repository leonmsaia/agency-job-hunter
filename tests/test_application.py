"""Integration test with temporary databases and a local fake model; no external calls."""
import importlib, json, os, sqlite3, sys, tempfile, threading, unittest, urllib.error, urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))

class Model(BaseHTTPRequestHandler):
 def do_POST(self):
  size=int(self.headers['Content-Length']);body=json.loads(self.rfile.read(size));prompt=body['prompt']
  if 'Detectá el idioma predominante' in prompt:raw='EN'
  elif 'DOCUMENTO: redactá solamente el CV' in prompt:raw='Experienced Python developer'
  elif 'DOCUMENTO: redactá solamente una carta' in prompt:raw='Dear hiring team, I am interested.'
  elif 'DOCUMENTO: redactá solamente un correo' in prompt:raw='Subject: Application\nHello, please find my CV.'
  else:raw=json.dumps({'resumen':'Compatible','evidencia_cv':['Python'],'requisitos_conocidos':['Python'],'desconocido':[],'confianza':'media','recomendacion':'Revisar'})
  data=json.dumps({'response':raw}).encode();self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def log_message(self,*a):pass

class ApplicationTest(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.temp=tempfile.TemporaryDirectory();os.environ['JOB_HUNTER_DATA']=cls.temp.name
  cls.app=importlib.import_module('app');cls.app.init()
  cls.model=ThreadingHTTPServer(('127.0.0.1',0),Model);threading.Thread(target=cls.model.serve_forever,daemon=True).start()
  settings=importlib.import_module('settings');config=settings.load();config['llm_endpoint']='http://127.0.0.1:'+str(cls.model.server_port)+'/api/generate';settings.PATH.write_text(json.dumps(config))
  with sqlite3.connect(Path(cls.temp.name)/'jobs.sqlite3') as db:db.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?,?,?)',('Test','1','Company','Developer','Remote','https://example.com','','','2026-01-01'))
  cls.server=ThreadingHTTPServer(('127.0.0.1',0),cls.app.Handler);threading.Thread(target=cls.server.serve_forever,daemon=True).start();cls.base='http://127.0.0.1:'+str(cls.server.server_port)
 @classmethod
 def tearDownClass(cls):
  cls.server.shutdown();cls.server.server_close();cls.model.shutdown();cls.model.server_close();cls.temp.cleanup()
 def request(self,path,data):
  req=urllib.request.Request(self.base+path,data=json.dumps(data).encode(),headers={'Content-Type':'application/json','Origin':self.base})
  try:
   with urllib.request.urlopen(req,timeout=5) as r:return r.status,json.load(r)
  except urllib.error.HTTPError as e:return e.code,json.load(e)
 def test_requires_matching_analysis_and_preserves_language(self):
  description='We are looking for a Python developer with experience building reliable software. '*3
  base={'source':'Test','id':'1','description':description,'language':'en'}
  self.assertEqual(self.request('/api/application',{**base,'match_token':'fake'})[0],400)
  self.assertEqual(self.request('/api/profile',{'cv':'# Candidate\nPython developer with relevant experience.'})[0],200)
  status,match=self.request('/api/match',base);self.assertEqual(status,200)
  status,result=self.request('/api/application',{**base,'match_token':match['match_token']});self.assertEqual(status,200);self.assertEqual(result['idioma'],'en');self.assertIn('Python',result['cv']);self.assertIn('Subject:',result['email']);status,detected=self.request('/api/application',{**base,'language':'auto','match_token':match['match_token']});self.assertEqual(status,200);self.assertEqual(detected['idioma'],'en')
  self.assertEqual(self.request('/api/application',{**base,'description':description+' changed','match_token':match['match_token']})[0],400)
  self.request('/api/profile',{'cv':'# Candidate\nChanged profile'})
  self.assertEqual(self.request('/api/application',{**base,'match_token':match['match_token']})[0],400)

if __name__=='__main__':unittest.main()
