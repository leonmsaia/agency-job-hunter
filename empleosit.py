#!/usr/bin/env python3
"""Recolección del portal Empleos IT para uso personal."""
import html, json, re, sqlite3, time, urllib.parse, urllib.request
from datetime import datetime, timezone
from job_context import clean
from context_store import save as save_context

BASE='https://www.empleosit.com.ar'
HEADERS={'User-Agent':'AgencyJobHunter/0.1 personal research','Accept':'text/html'}
LIST=BASE+'/search-results-jobs/?action=search&page=1&listings_per_page=100&view=list'

def get(url):
    parts=urllib.parse.urlsplit(url)
    if parts.scheme!='https' or parts.hostname!='www.empleosit.com.ar':raise ValueError('URL fuera de Empleos IT')
    normalized=urllib.parse.urlunsplit((parts.scheme,parts.netloc,urllib.parse.quote(parts.path,safe='/%'),parts.query,''))
    req=urllib.request.Request(normalized,headers=HEADERS)
    with urllib.request.urlopen(req,timeout=20) as response:
        if urllib.parse.urlsplit(response.url).hostname!='www.empleosit.com.ar':raise ValueError('Redirección fuera del portal')
        data=response.read(2_000_001)
        if len(data)>2_000_000:raise ValueError('Respuesta demasiado grande')
        return data.decode('utf-8','replace')

def parse_list(text):
    marker=re.compile(r'<div\s+class="listing-title"[^>]*>',re.I)
    parts=marker.split(text)[1:]
    if not parts:raise ValueError('Estructura de resultados no reconocida')
    found={}
    for block in parts:
        match=re.search(r'<a\s+href="(https://www\.empleosit\.com\.ar/display-job/(\d+)/[^"?]+)(?:\?[^"]*)?"[^>]*>(.*?)</a>',block,re.I|re.S)
        if not match:continue
        url,identity,title=html.unescape(match[1]),match[2],clean(match[3])
        def field(cls):
            m=re.search(r'<span\s+class="[^"]*\b'+cls+r'\b[^"]*"[^>]*>(.*?)</span>',block,re.I|re.S)
            return clean(m[1]) if m else ''
        date=field('posted-ico')
        try:date=datetime.strptime(date,'%d/%m/%Y').date().isoformat()
        except ValueError:date=''
        brief=re.search(r'<div\s+class=["\']show-brief["\'][^>]*>(.*?)</div>',block,re.I|re.S)
        snippet=clean(brief[1]) if brief else ''
        found[identity]={'id':identity,'url':url,'title':title,'company':field('company-ico') or 'Empresa no informada','location':field('location-ico') or 'Ubicación no informada','published':date,'snippet':snippet}
    if len(found)<len(parts)*.8:raise ValueError('No se pudieron interpretar los resultados de Empleos IT')
    return list(found.values())

def description(text):
    for block in re.findall(r'<script\b[^>]*type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',text,re.I|re.S):
        try:data=json.loads(block)
        except (ValueError,TypeError):continue
        candidates=data if isinstance(data,list) else [data]
        for job in candidates:
            if isinstance(job,dict) and job.get('@type')=='JobPosting':return job.get('description') or ''
    match=re.search(r'<h2\b[^>]*>\s*Descripci[oó]n del empleo:\s*</h2>\s*<div\b[^>]*class=["\']displayField["\'][^>]*>(.*?)</div>',text,re.I|re.S)
    if match and len(clean(match[1]))>=80:return match[1]
    raise ValueError('Detalle sin descripción disponible')

def collect(db,now):
    jobs=parse_list(get(LIST))
    db.execute('CREATE TABLE IF NOT EXISTS empleosit_details (external_id TEXT PRIMARY KEY, attempted_at TEXT NOT NULL, complete INTEGER NOT NULL DEFAULT 0)')
    for job in jobs:
        db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET company=excluded.company,title=excluded.title,location=excluded.location,url=excluded.url,published=excluded.published,checked=excluded.checked',('Empleos IT',job['id'],job['company'],job['title'],job['location'],job['url'],job['published'],now,now))
        existing=db.execute("SELECT 1 FROM job_context WHERE source='Empleos IT' AND external_id=?",(job['id'],)).fetchone()
        if not existing and len(job['snippet'])>=80:save_context(db,'Empleos IT',job['id'],'Fragmento del aviso, descripción completa no disponible: '+job['snippet'],now)
    # Cuatro detalles por pasada, priorizando avisos sin contexto y respetando
    # el Crawl-delay de 10 segundos declarado para el agente genérico.
    candidates=[]
    for job in jobs:
        row=db.execute('SELECT attempted_at,complete FROM empleosit_details WHERE external_id=?',(job['id'],)).fetchone()
        context=db.execute("SELECT content FROM job_context WHERE source='Empleos IT' AND external_id=?",(job['id'],)).fetchone()
        if not row or not row[1] or not context or context[0].startswith('Fragmento del aviso,'):candidates.append((row[0] if row else '',job))
    candidates.sort(key=lambda x:x[0])
    errors=0
    for _,job in candidates[:4]:
        time.sleep(11)
        complete=0
        try:
            full=description(get(job['url']))
            if len(clean(full))<80:raise ValueError('Descripción demasiado breve')
            save_context(db,'Empleos IT',job['id'],full,now);complete=1
        except (OSError,ValueError,TypeError) as e:
            errors+=1;print('Empleos IT detalle',job['id'],type(e).__name__,flush=True)
        db.execute('INSERT INTO empleosit_details VALUES (?,?,?) ON CONFLICT(external_id) DO UPDATE SET attempted_at=excluded.attempted_at,complete=excluded.complete',(job['id'],now,complete))
    print('Empleos IT: detalles consultados',min(len(candidates),4),'errores',errors,flush=True)
    return len(jobs)
