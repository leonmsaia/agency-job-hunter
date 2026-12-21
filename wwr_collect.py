#!/usr/bin/env python3
import sqlite3, os
from datetime import datetime,timezone
from dashboard import wwr_jobs
from settings import enabled
if not enabled('We Work Remotely'):
 print('We Work Remotely deshabilitado');raise SystemExit(0)
from context_store import init as init_context, save as save_context
now=datetime.now(timezone.utc).isoformat(); jobs,error=wwr_jobs()
with sqlite3.connect(os.path.join(os.environ.get('JOB_HUNTER_DATA','./data'),'jobs.sqlite3'),timeout=30) as c:
 init_context(c)
 for j in jobs:
  c.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET company=excluded.company,title=excluded.title,location=excluded.location,url=excluded.url,published=excluded.published,checked=excluded.checked',('We Work Remotely',j['url'],j['company'],j['title'],j['location'],j['url'],j['published'],now,now));save_context(c,'We Work Remotely',j['url'],j.get('description',''),now)
 c.execute('INSERT INTO runs VALUES (?,?,?,?)',(now,'We Work Remotely',len(jobs),error))
print('We Work Remotely:',len(jobs),'errores:',error or 'ninguno')
