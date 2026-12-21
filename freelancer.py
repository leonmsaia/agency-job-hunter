#!/usr/bin/env python3
import json, sqlite3, time, urllib.request, urllib.parse, hashlib, os
from datetime import datetime,timezone
from pathlib import Path
from cryptography.fernet import Fernet
from settings import load, enabled
ROOT=Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve(); DB=ROOT/'freelancer.sqlite3'; NOW=datetime.now(timezone.utc).isoformat()
def main():
 if not enabled('Freelancer'):
  print('Freelancer deshabilitado',flush=True);return 0
 config=load()
 token=(ROOT/'freelancer-token').read_text().strip();f=Fernet((ROOT/'freelancer-key').read_bytes()); records={};errors=0
 for q in config['freelancer_queries']:
  try:
   url=config['freelancer_endpoint']+'?'+urllib.parse.urlencode({'query':q,'limit':50,'sort_field':'time_updated'})
   req=urllib.request.Request(url,headers={'freelancer-oauth-v1':token,'User-Agent':'AgencyJobHunter/0.1 personal','Accept':'application/json'})
   with urllib.request.urlopen(req,timeout=20) as r:doc=json.load(r)
   for p in doc['result']['projects']:
    slug=p.get('seo_url') or '';title=p.get('title') or ''
    if not slug or not title:continue
    timestamp=p.get('time_submitted');published=datetime.fromtimestamp(timestamp,timezone.utc).isoformat() if isinstance(timestamp,(int,float)) else ''
    item={'source':'Freelancer','external_id':str(p['id']),'company':'Freelancer','title':title,'location':'Ubicación no informada','url':'https://www.freelancer.com/projects/'+urllib.parse.quote(slug,safe='/'),'published':published,'detected':'','checked':NOW,'description':p.get('preview_description','')}
    records[str(p['id'])]=f.encrypt(json.dumps(item,ensure_ascii=False).encode())
   time.sleep(.3)
  except Exception as e:
   errors+=1;print('Error Freelancer',q,type(e).__name__,flush=True)
 with sqlite3.connect(DB,timeout=30) as db:
  db.execute('CREATE TABLE IF NOT EXISTS cache (id TEXT PRIMARY KEY, payload BLOB NOT NULL, checked TEXT NOT NULL)')
  db.execute("DELETE FROM cache WHERE datetime(checked)<datetime('now','-24 hours')")
  for id,payload in records.items():db.execute('INSERT INTO cache VALUES(?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,checked=excluded.checked',(hashlib.sha256(id.encode()).hexdigest(),payload,NOW))
 DB.chmod(0o600)
 print('Freelancer proyectos en caché:',len(records),'consultas fallidas:',errors,flush=True)
 return int(errors==len(config['freelancer_queries']))
if __name__=='__main__':raise SystemExit(main())
