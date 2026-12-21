#!/usr/bin/env python3
"""Explorador local de avisos públicos Ashby; no envía datos personales."""
import argparse, csv, json, sqlite3, sys, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from pathlib import Path
from context_store import init as init_context, save as save_context
from settings import load, enabled

BOARDS = ['canals', 'Zable', 'ElevenLabs', 'anyone-ai', 'pyyne', 'silver', 'homevision', 'Scale Army Careers', 'breakmark']
WORDS = ['software', 'developer', 'development', 'programador', 'programadora', 'desarrollador', 'desarrolladora', 'backend', 'back-end', 'frontend', 'front-end', 'full stack', 'full-stack', 'python', 'php', 'devops', 'cloud engineer', 'data engineer', 'data scientist', 'machine learning', 'ai engineer', 'security engineer', 'cybersecurity', 'qa engineer', 'quality assurance', 'systems engineer', 'solutions architect', 'solution architect', 'technical lead', 'tech lead', 'engineering manager', 'analista de sistemas', 'analista funcional', 'soporte técnico', 'technical support', 'engineering', 'engineer', 'project manager', 'project leader', 'business analyst', 'functional analyst', 'integraciones']
LOCATIONS = ['argentina', 'buenos aires', 'latam', 'latin america', 'latin américa', 'worldwide', 'anywhere']

def get_board(board):
    url = 'https://api.ashbyhq.com/posting-api/job-board/' + urllib.parse.quote(board, safe='')
    req = urllib.request.Request(url, headers={'User-Agent':'AgencyJobHunterPrototype/0.1 (personal research)', 'Accept':'application/json'})
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=20) as response:
                return json.load(response)['jobs']
        except Exception:
            if attempt == 2: raise
            time.sleep(2 ** attempt)

def main():
    p=argparse.ArgumentParser(); p.add_argument('--db',default='jobs.sqlite3'); p.add_argument('--output',default='report'); p.add_argument('--boards',nargs='+',default=None); args=p.parse_args()
    args.boards=(args.boards if args.boards is not None else load()['ashby_boards']) if enabled('Ashby') else []
    db=sqlite3.connect(args.db)
    db.execute('CREATE TABLE IF NOT EXISTS jobs (source TEXT NOT NULL, external_id TEXT NOT NULL, company TEXT, title TEXT, location TEXT, url TEXT, published TEXT, detected TEXT, checked TEXT, PRIMARY KEY(source,external_id))')
    init_context(db)
    db.execute('CREATE TABLE IF NOT EXISTS runs (at TEXT, source TEXT, count INTEGER, error TEXT)')
    now=datetime.now(timezone.utc).isoformat(); errors=0
    for board in args.boards:
        try:
            jobs=get_board(board); count=0
            for j in jobs:
                url=j.get('jobUrl') or ''
                if not url or not j.get('isListed',True): continue
                locations=[j.get('location') or '']+[x.get('location','') for x in (j.get('secondaryLocations') or [])]
                location='; '.join(filter(None,locations)); title=j.get('title') or ''
                if not any(w in title.lower() for w in WORDS): continue
                if not any(w in location.lower() for w in LOCATIONS): continue
                identity=urllib.parse.urlsplit(url)._replace(query='',fragment='').geturl().rstrip('/')
                db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET company=excluded.company,title=excluded.title,location=excluded.location,url=excluded.url,published=excluded.published,checked=excluded.checked',('ashby',identity,board,title,location,url,j.get('publishedAt',''),now,now)); save_context(db,'ashby',identity,j.get('descriptionPlain') or j.get('descriptionHtml',''),now); count+=1
            db.execute('INSERT INTO runs VALUES (?,?,?,?)',(now,board,count,None)); db.commit(); print(f'{board}: {count} coincidencias')
        except Exception as e:
            errors+=1; db.rollback(); db.execute('INSERT INTO runs VALUES (?,?,?,?)',(now,board,0,str(e))); db.commit(); print(f'{board}: error {e}',file=sys.stderr)
    rows=db.execute("SELECT company,title,location,url,published,checked,source FROM jobs WHERE (source != 'Get on Board' OR datetime(checked) >= datetime('now', '-24 hours')) AND (source != 'Himalayas' OR datetime(checked) >= datetime('now', '-24 hours')) ORDER BY checked DESC,published DESC").fetchall()
    with open(args.output+'.csv','w',encoding='utf-8',newline='') as f:
        w=csv.writer(f); w.writerow(['empresa','puesto','ubicacion','url','publicado','verificado','fuente']); w.writerows(rows)
    with open(args.output+'.md','w',encoding='utf-8') as f:
        f.write('# Oportunidades detectadas\n\nCoincidencias por título y ubicación, no evaluación de compatibilidad. La última verificación no confirma vigencia actual; abrir cada enlace.\n\n')
        for company,title,loc,url,published,checked,source in rows:
            f.write(f'- [{title}]({url}) — {company}; fuente: {source}; {loc}; publicación: {published or "desconocida"}; última detección: {checked}.\n')
    print(f'{len(rows)} registros históricos exportados; {errors} fuentes fallaron')
    return 1 if args.boards and errors==len(args.boards) else 0
if __name__=='__main__': sys.exit(main())
