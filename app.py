#!/usr/bin/env python3
"""Single-origin local server and initial database setup."""
import os, sqlite3
from pathlib import Path
from http.server import ThreadingHTTPServer
import dashboard, private
from context_store import init as init_context

DATA=Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve()
def init():
 os.umask(0o077)
 DATA.mkdir(parents=True,exist_ok=True,mode=0o700)
 with sqlite3.connect(DATA/'jobs.sqlite3') as db:
  db.execute('CREATE TABLE IF NOT EXISTS jobs (source TEXT NOT NULL, external_id TEXT NOT NULL, company TEXT, title TEXT, location TEXT, url TEXT, published TEXT, detected TEXT, checked TEXT, PRIMARY KEY(source,external_id))')
  db.execute('CREATE TABLE IF NOT EXISTS runs (at TEXT, source TEXT, count INTEGER, error TEXT)')
  init_context(db)
 private.init()

class Handler(dashboard.Handler):
 def do_GET(self):
  path=self.path.split('?',1)[0]
  if path in ('/','/health','/api/cv-status','/api/jobs'):
   return dashboard.Handler.do_GET(self)
  return private.Handler.do_GET(self)
 def do_POST(self):return private.Handler.do_POST(self)
 # private.Handler methods referenced by its dispatcher
 send=private.Handler.send
 companies_get=private.Handler.companies_get
 company_save=private.Handler.company_save
 company_analyze=private.Handler.company_analyze
 context=private.Handler.context
 application=private.Handler.application
 match=private.Handler.match
 match_profiles=private.Handler.match_profiles

if __name__=='__main__':
 init()
 ThreadingHTTPServer((os.environ.get('HOST','0.0.0.0'),int(os.environ.get('PORT','8080'))),Handler).serve_forever()
