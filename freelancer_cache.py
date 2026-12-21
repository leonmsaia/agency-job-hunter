import json, sqlite3, os
from pathlib import Path
from cryptography.fernet import Fernet, InvalidToken
ROOT=Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve()
def freelancer_jobs():
 try:
  f=Fernet((ROOT/'freelancer-key').read_bytes())
  with sqlite3.connect(f'file:{ROOT / "freelancer.sqlite3"}?mode=ro',uri=True,timeout=5) as c:
   rows=c.execute("SELECT payload FROM cache WHERE datetime(checked)>=datetime('now','-24 hours')").fetchall()
  jobs=[]
  for row in rows:
   try:jobs.append(json.loads(f.decrypt(row[0])))
   except (InvalidToken,ValueError):continue
  return jobs
 except (OSError,sqlite3.Error,ValueError):return []
