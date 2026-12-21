#!/usr/bin/env python3
import json, sqlite3, os, time, threading, ssl, urllib.request, urllib.parse, urllib.error, xml.etree.ElementTree as ET, re
from freelancer_cache import freelancer_jobs
from navigation import render as render_navigation
from salary_reference import reference as salary_reference
from sysarmy_data import load as load_survey
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DB = Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve() / 'jobs.sqlite3'
HTML = render_navigation((ROOT / 'dashboard.html').read_bytes()).replace(b'</body>', b'<script>'+ (ROOT / 'application_ui.js').read_bytes() + b'</script></body>')

# RSS público de WWR: caché sólo en memoria; nunca se escriben avisos en disco.
WWR_URLS = (
    'https://weworkremotely.com/categories/remote-programming-jobs.rss',
    'https://weworkremotely.com/categories/remote-devops-sysadmin-jobs.rss',
)
WWR_LOCK = threading.Lock()
WWR_CACHE = {'until': 0, 'jobs': [], 'error': None}
WWR_REGIONS = ('anywhere', 'worldwide', 'world', 'latin america', 'latam', 'argentina', 'south america', 'central america', 'américa latina', 'global')

def wwr_jobs():
    with WWR_LOCK:
        if time.monotonic() < WWR_CACHE['until']:
            return WWR_CACHE['jobs'], WWR_CACHE['error']
        results, errors, seen = [], [], set()
        now = datetime.now(timezone.utc).isoformat()
        for url in WWR_URLS:
            try:
                req = urllib.request.Request(url, headers={'User-Agent':'AgencyJobHunter/0.1 personal RSS reader'})
                with urllib.request.urlopen(req, timeout=8) as response:
                    raw = response.read(3000001)
                if len(raw) > 3000000 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():
                    raise ValueError('RSS inválido o demasiado grande')
                root = ET.fromstring(raw)
                for item in root.findall('./channel/item'):
                    region = (item.findtext('region') or '').strip()
                    if not any(r in region.lower() for r in WWR_REGIONS):
                        continue
                    link = (item.findtext('link') or '').strip()
                    parsed = urllib.parse.urlsplit(link)
                    if parsed.scheme != 'https' or parsed.hostname not in ('weworkremotely.com', 'www.weworkremotely.com') or link in seen:
                        continue
                    seen.add(link)
                    title = (item.findtext('title') or '').strip()
                    company, sep, job = title.partition(': ')
                    if not sep: company, job = 'Empresa no informada', title
                    try: published = parsedate_to_datetime(item.findtext('pubDate') or '').isoformat()
                    except (TypeError, ValueError, OverflowError): published = ''
                    results.append({'company':company, 'title':job, 'location':region, 'url':link, 'published':published, 'detected':'', 'checked':now, 'source':'We Work Remotely', 'description':item.findtext('description') or ''})
            except Exception as exc:
                errors.append(type(exc).__name__)
        WWR_CACHE.update({'until':time.monotonic() + (1800 if not errors else 300), 'jobs':results, 'error': '; '.join(errors) if errors else None})
        return results, WWR_CACHE['error']

LANGUAGES = {'ingles': re.compile(r'\b(?:english|ingl[eé]s)\b',re.I), 'espanol':re.compile(r'\b(?:spanish|espa[nñ]ol|castellano)\b',re.I), 'portugues':re.compile(r'\b(?:portuguese|portugu[eé]s)\b',re.I)}
def language_mentions(description):
    return [name for name,pattern in LANGUAGES.items() if pattern.search(description or '')]

class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        path = self.path.split('?', 1)[0]
        if path == '/':
            self.reply(200, 'text/html; charset=utf-8', HTML)
        elif path == '/api/cv-status':
            try:

                with sqlite3.connect(DB.parent/'private.sqlite3') as db: row=db.execute('SELECT cv FROM profile WHERE id=1').fetchone()
                self.json_reply(200, {'loaded': bool(row and row[0].strip())})
            except Exception: self.json_reply(503, {'error':'No se pudo consultar el CV.'})
        elif path == '/api/jobs':
            try:
                with sqlite3.connect(f'file:{DB}?mode=ro', uri=True, timeout=5) as db:
                    db.row_factory = sqlite3.Row
                    db.execute('PRAGMA temp_store=MEMORY')
                    jobs = [dict(row) for row in db.execute("SELECT j.company,j.title,j.location,j.url,j.published,j.detected,j.checked,j.source,j.external_id,c.content AS _context FROM jobs j LEFT JOIN job_context c ON c.source=j.source AND c.external_id=j.external_id AND datetime(c.captured_at)>=datetime('now', CASE WHEN j.source='Get on Board' THEN '-24 hours' ELSE '-30 days' END) WHERE (j.source != 'Get on Board' OR datetime(j.checked) >= datetime('now', '-24 hours')) AND (j.source != 'Himalayas' OR datetime(j.checked) >= datetime('now', '-24 hours')) ORDER BY j.checked DESC, j.published DESC")]
                    for job in jobs: job['language_mentions']=language_mentions(job.pop('_context',None))
                    runs = [dict(row) for row in db.execute('SELECT at,source,count,error FROM runs ORDER BY rowid DESC LIMIT 30')]
                freelance=freelancer_jobs()
                for job in freelance: job['language_mentions']=language_mentions(job.get('description',''))
                try: survey=load_survey()
                except (OSError,ValueError): survey=None
                for job in jobs+freelance:job['salary_reference']=salary_reference(job,survey) if survey else None
                body = json.dumps({'jobs': jobs + freelance, 'runs': runs, 'wwr_error': None}, ensure_ascii=False).encode()
                self.reply(200, 'application/json; charset=utf-8', body)
            except sqlite3.Error:
                self.reply(503, 'application/json; charset=utf-8', b'{"error":"database unavailable"}')
        elif path == '/health': self.reply(200, 'text/plain; charset=utf-8', b'ok')
        else: self.reply(404, 'text/plain; charset=utf-8', b'not found')
    def json_reply(self,status,data):
        self.reply(status,'application/json; charset=utf-8',json.dumps(data,ensure_ascii=False).encode())
    def reply(self, status, content_type, body):
        self.send_response(status)
        self.send_header('Content-Type', content_type)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; base-uri 'none'; frame-ancestors 'none'")
        self.end_headers(); self.wfile.write(body)
