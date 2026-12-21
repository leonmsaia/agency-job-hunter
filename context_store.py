"""Metadatos de contexto conservados localmente con caducidad acotada."""
import sqlite3
from job_context import clean

def init(db):
 db.execute('CREATE TABLE IF NOT EXISTS job_context (source TEXT NOT NULL, external_id TEXT NOT NULL, content TEXT NOT NULL, captured_at TEXT NOT NULL, PRIMARY KEY(source,external_id))')
 db.execute("DELETE FROM job_context WHERE (source='Get on Board' AND datetime(captured_at)<datetime('now','-24 hours')) OR (source!='Get on Board' AND datetime(captured_at)<datetime('now','-30 days'))")
def save(db,source,eid,content,now):
 content=clean(content or '')
 if len(content)<80:return
 db.execute('INSERT INTO job_context VALUES(?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET content=excluded.content,captured_at=excluded.captured_at',(source,str(eid),content,now))
