#!/usr/bin/env python3
"""Recolección de fuentes públicas; no envía datos del usuario."""
import json, sqlite3, time, urllib.parse, urllib.request, sys, os, xml.etree.ElementTree as ET
from email.utils import parsedate_to_datetime
from datetime import datetime, timezone
from context_store import init as init_context, save as save_context
from empleosit import collect as collect_empleosit
from settings import enabled
DB=os.path.join(os.environ.get('JOB_HUNTER_DATA','./data'),'jobs.sqlite3')
NOW=datetime.now(timezone.utc).isoformat()
IT=('software','developer','development','programador','programadora','desarrollador','desarrolladora','backend','back-end','frontend','front-end','full stack','full-stack','python','php','devops','cloud','data engineer','data scientist','machine learning','ai engineer','security','qa','systems','technical lead','tech lead','engineering manager','analista','architect','arquitect','engineering','engineer','platform','administrador de sistemas','project manager','project leader','líder técnico','lider tecnico','integraciones','functional analyst','business analyst','analista de procesos')
REGIONS=('argentina','buenos aires','latam','latin america','latin américa','latinoamérica','latinoamerica','américas','americas','worldwide','anywhere','global','worldwide','world','remote','remoto','chile','peru','perú','colombia','méxico','mexico','uruguay','brazil','brasil','panamá','panama','costa rica','ecuador','bolivia','paraguay')
def fetch(url):
 req=urllib.request.Request(url,headers={'User-Agent':'AgencyJobHunter/0.1 personal','Accept':'application/json'})
 with urllib.request.urlopen(req,timeout=25) as response:return json.load(response)
def relevant(title,where):return any(x in title.lower() for x in IT) and any(x in where.lower() for x in REGIONS)
def save(db,source,id,company,title,location,url,published):
 if not url or urllib.parse.urlparse(url).scheme!='https':return
 db.execute('INSERT INTO jobs VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT(source,external_id) DO UPDATE SET company=excluded.company,title=excluded.title,location=excluded.location,url=excluded.url,published=excluded.published,checked=excluded.checked',(source,str(id),company or 'Empresa no informada',title,location,url,published or '',NOW,NOW))
def greenhouse(db,board='santex',company='Santex'):
 data=fetch('https://boards-api.greenhouse.io/v1/boards/'+urllib.parse.quote(board,safe='')+'/jobs?content=true'); n=0
 for x in data['jobs']:
  title=x.get('title','');loc=x.get('location',{}).get('name','')
  if any(x in title.lower() for x in IT) and any(x in loc.lower() for x in ('argentina','buenos aires','latam','latin america','latin américa','latinoamérica','latinoamerica','south america','worldwide','anywhere')):save(db,'Greenhouse',x['id'],x.get('company_name') or company,title,loc,x.get('absolute_url',''),x.get('first_published',''));save_context(db,'Greenhouse',x['id'],x.get('content',''),NOW);n+=1
 return n
def remotive(db):
 data=fetch('https://remotive.com/api/remote-jobs?category=software-dev');n=0
 for x in data['jobs']:
  title=x.get('title','');loc=x.get('candidate_required_location','')
  if relevant(title,loc):save(db,'Remotive',x['id'],x.get('company_name',''),title,loc,x.get('url',''),x.get('publication_date',''));save_context(db,'Remotive',x['id'],x.get('description',''),NOW);n+=1
 return n
def findjobit(db):
 url='https://findjobit.com/jobs/country/argentina/feed'
 req=urllib.request.Request(url,headers={'User-Agent':'AgencyJobHunter/0.1 personal','Accept':'application/rss+xml, application/xml'})
 with urllib.request.urlopen(req,timeout=25) as response:
  raw=response.read(2_000_001)
 if len(raw)>2_000_000 or b'<!DOCTYPE' in raw.upper() or b'<!ENTITY' in raw.upper():raise RuntimeError('Feed de Findjobit inválido o demasiado grande')
 root=ET.fromstring(raw);n=0
 if root.tag!='rss' or root.find('channel') is None:raise RuntimeError('Feed de Findjobit inválido')
 for item in root.findall('./channel/item'):
  title=(item.findtext('title') or '').strip();link=(item.findtext('link') or '').strip()
  if urllib.parse.urlparse(link).hostname not in ('findjobit.com','www.findjobit.com') or not title:continue
  category=item.findtext('category') or ''
  if not any(x in (title+' '+category).lower() for x in IT):continue
  company,title=(title.split(' busca un ',1) if ' busca un ' in title else ('Empresa no informada',title))
  date=item.findtext('pubDate') or ''
  try:date=parsedate_to_datetime(date).isoformat() if date else ''
  except (TypeError,ValueError,OverflowError):date=''
  description=item.findtext('description') or ''
  context='Tipo de trabajo: '+(item.findtext('type') or 'no informado')+'\n'+description
  location=item.findtext('region') or 'Argentina'
  save(db,'Findjobit',link,company,title,location,link,date)
  save_context(db,'Findjobit',link,context,NOW);n+=1
 return n

def jobicy(db):
 # Jobicy permite una sincronización como máximo por hora.
 last=db.execute("SELECT 1 FROM runs WHERE source=? AND datetime(at)>datetime('now','-1 hour') LIMIT 1",('Jobicy',)).fetchone()
 if last: return None
 n=0; cursor=None; seen=set()
 for page in range(10):
  params={'count':100,'geo':'argentina','industry':'engineering'}
  if cursor:params['cursor']=cursor
  data=fetch('https://jobicy.com/api/jobs?'+urllib.parse.urlencode(params))
  for j in data.get('jobs',[]):
   identity=j.get('id');title=j.get('jobTitle') or '';url=j.get('url') or ''
   if not identity or identity in seen or not any(x in title.lower() for x in IT):continue
   if urllib.parse.urlparse(url).hostname not in ('jobicy.com','www.jobicy.com'):continue
   seen.add(identity)
   location=j.get('jobGeo') or 'Ubicación no informada'
   save(db,'Jobicy',identity,j.get('companyName',''),title,location,url,j.get('pubDate',''))
   kind=j.get('jobType') or []
   if isinstance(kind,list):kind=', '.join(kind)
   context='Tipo de trabajo: '+str(kind)+'\n'+(j.get('jobDescription') or j.get('jobExcerpt') or '')
   save_context(db,'Jobicy',identity,context,NOW);n+=1
  cursor=data.get('nextCursor')
  if not data.get('hasMore') and not cursor:break
  if not cursor:raise RuntimeError('Jobicy indica más páginas sin cursor')
  time.sleep(.3)
 else:raise RuntimeError('Jobicy superó el límite de 10 páginas')
 return n

def himalayas(db):
 # Búsquedas acotadas por Argentina; el proveedor incluye también worldwide.
 # El dashboard oculta resultados con más de 24 h sin detección.
 seen=set();n=0
 for term in ('software','developer','python','php','devops','tech lead'):
  for page in (1,2):
   query=urllib.parse.urlencode({'country':'AR','q':term,'sort':'recent','page':page})
   data=fetch('https://himalayas.app/jobs/api/search?'+query)
   for j in data.get('jobs',[]):
    title=j.get('title') or '';identity=j.get('guid') or '';link=j.get('applicationLink') or ''
    locations=j.get('locationRestrictions') or []
    if not isinstance(locations,list) or not isinstance(identity,str) or not identity or identity in seen:continue
    if locations and not any('argentina' in str(x).lower() or str(x).lower() in ('worldwide','anywhere','latin america','latam') for x in locations):continue
    if not any(x in title.lower() for x in IT):continue
    parts=urllib.parse.urlparse(link)
    if parts.scheme!='https' or parts.hostname not in ('himalayas.app','www.himalayas.app'):continue
    expires=j.get('expiryDate')
    if isinstance(expires,(int,float)) and expires<time.time():continue
    published=''  # pubDate del proveedor es la última actualización, no la publicación.
    location=', '.join(str(x) for x in locations) if locations else 'Worldwide'
    save(db,'Himalayas',identity,j.get('companyName',''),title,location,link,published)
    context='Tipo de trabajo: '+str(j.get('employmentType') or 'no informado')+'\n'+(j.get('description') or j.get('excerpt') or '')
    save_context(db,'Himalayas',identity,context,NOW);seen.add(identity);n+=1
   if len(data.get('jobs',[]))<20:break
   time.sleep(.3)
 return n

def remote_backend_jobs(db):
 # API de la red de bolsas: se conservan links a su propio sitio y atribución.
 seen=set();matches=[]
 for board in ('backend','frontend','java'):
  for offset in (0,20):
   query=urllib.parse.urlencode({'board':board,'regions':'latin-america,worldwide','limit':20,'offset':offset})
   data=fetch('https://www.remotebackendjobs.com/api/jobs?'+query)
   if not isinstance(data,list):raise ValueError('Respuesta inválida de Remote Backend Jobs')
   for j in data:
    identity=j.get('id') or '';title=j.get('title') or '';loc=j.get('location') or ''
    if not isinstance(identity,str) or not identity.isalnum() or identity in seen:continue
    if not any(x in title.lower() for x in IT):continue
    if not any(x in loc.lower() for x in ('argentina','latin america','latin american','latam','worldwide','anywhere','the world')):continue
    seen.add(identity);matches.append(j)
   if len(data)<20:break
   time.sleep(.4)
 for j in matches:
  identity=j['id'];url='https://www.remotebackendjobs.com/'+identity
  save(db,'Remote Backend Jobs',identity,j.get('author') or (j.get('company') or {}).get('name',''),j.get('title',''),j.get('location',''),url,j.get('isoDate',''))
  snippet=j.get('contentSnippet') or ''
  existing=db.execute("SELECT 1 FROM job_context WHERE source='Remote Backend Jobs' AND external_id=?",(identity,)).fetchone()
  if not existing:save_context(db,'Remote Backend Jobs',identity,'Fragmento de la publicación: '+snippet,NOW)
 # Intentar completar hasta seis descripciones por pasada sin bloquear la fuente.
 db.execute('CREATE TABLE IF NOT EXISTS remote_backend_attempts (external_id TEXT PRIMARY KEY, attempted_at TEXT NOT NULL)')
 candidates=[]
 for j in matches:
  if db.execute("SELECT 1 FROM job_context WHERE source='Remote Backend Jobs' AND external_id=? AND content NOT LIKE 'Fragmento de la publicación:%'",(j['id'],)).fetchone():continue
  attempt=db.execute('SELECT attempted_at FROM remote_backend_attempts WHERE external_id=?',(j['id'],)).fetchone()
  candidates.append((attempt[0] if attempt else '',j))
 candidates.sort(key=lambda pair:pair[0])
 for _,j in candidates[:6]:
  try:
   detail=fetch('https://www.remotebackendjobs.com/api/jobs/'+j['id'])
   save_context(db,'Remote Backend Jobs',j['id'],detail.get('content') or '',NOW)
  except Exception as e:print('Remote Backend Jobs detalle',j['id'],type(e).__name__,file=sys.stderr,flush=True)
  db.execute('INSERT INTO remote_backend_attempts VALUES (?,?) ON CONFLICT(external_id) DO UPDATE SET attempted_at=excluded.attempted_at',(j['id'],NOW))
  time.sleep(.5)
 return len(matches)

def getonboard(db):
 n=0; seen=set()
 for term in ('software','backend','php','tecnología'):
  for page in (1,2):
   q=urllib.parse.urlencode({'query':term,'per_page':50,'page':page,'expand[]':'company'})
   data=fetch('https://www.getonbrd.com/api/v0/search/jobs?'+q)
   for x in data['data']:
    a=x['attributes'];title=a.get('title','');countries=a.get('countries') or [];loc=', '.join(countries);url=x.get('links',{}).get('public_url','');id=x['id']
    if id in seen or not relevant(title,loc):continue
    seen.add(id); company=((a.get('company') or {}).get('data') or {}).get('attributes',{}).get('name','')
    timestamp=a.get('published_at');pub=datetime.fromtimestamp(timestamp,timezone.utc).isoformat() if isinstance(timestamp,(int,float)) else ''
    save(db,'Get on Board',id,company,title,loc,url,pub);save_context(db,'Get on Board',id,' '.join(a.get(k) or '' for k in ('projects','functions','description','desirable')),NOW);n+=1
   if page>=data.get('meta',{}).get('total_pages',1):break
   time.sleep(.3)
  time.sleep(.3)
 return n

def lever(db,board,company,location=None):
 count=0;skip=0
 while True:
  params={'mode':'json','limit':100,'skip':skip}
  if location:params['location']=location
  q=urllib.parse.urlencode(params)
  data=fetch('https://api.lever.co/v0/postings/'+urllib.parse.quote(board,safe='')+'?'+q)
  for j in data:
   cat=j.get('categories') or {};places=cat.get('allLocations') or [];loc='; '.join(places) or cat.get('location','')
   country=(j.get('country') or '').upper()
   eligible=country=='AR' or any(x in loc.lower() for x in ('argentina','buenos aires','córdoba','cordoba','rosario','la plata','latam','latin america','south america','worldwide','anywhere'))
   title=j.get('text','')
   if not eligible or not any(x in title.lower() for x in IT):continue
   stamp=j.get('createdAt');published=datetime.fromtimestamp(stamp/1000,timezone.utc).isoformat() if isinstance(stamp,(int,float)) else ''
   save(db,'Lever',j.get('id',''),company,title,loc,j.get('hostedUrl',''),published)
   blocks=[j.get('descriptionPlain') or j.get('description') or '',j.get('additionalPlain') or j.get('additional') or '', j.get('descriptionBodyPlain') or j.get('descriptionBody') or '',j.get('salaryDescriptionPlain') or j.get('salaryDescription') or '']
   for section in j.get('lists') or []:blocks.extend([section.get('text',''),section.get('content','')])
   save_context(db,'Lever',j.get('id',''),' '.join(blocks),NOW);count+=1
  if len(data)<100:break
  skip+=len(data)
  if skip>=1000:raise RuntimeError('Límite de paginación alcanzado')
  time.sleep(.3)
 return count

def main():
 with sqlite3.connect(DB,timeout=30) as db:
  init_context(db)
  failed=0
  sources=[('Himalayas',himalayas),('Remote Backend Jobs',remote_backend_jobs),('Empleos IT',lambda db:collect_empleosit(db,NOW)),('Findjobit Argentina',findjobit),('Jobicy',jobicy),('Get on Board',getonboard),('Remotive',remotive),('Greenhouse / Santex',greenhouse),('Greenhouse / Webstacks',lambda db:greenhouse(db,'webstacks','Webstacks')),('Greenhouse / Sezzle',lambda db:greenhouse(db,'sezzle','Sezzle')),('Greenhouse / Newsweek',lambda db:greenhouse(db,'newsweek','Newsweek')),('Greenhouse / QuintoAndar',lambda db:greenhouse(db,'quintoandar','Grupo QuintoAndar')),('Greenhouse / Aspenview',lambda db:greenhouse(db,'aspenviewtech','Aspenview Technology Partners')),('Lever / Coderio',lambda db:lever(db,'coderio','Coderio')),('Lever / RYZ Labs',lambda db:lever(db,'RyzLabs','RYZ Labs')),('Lever / BriteCore',lambda db:lever(db,'britecore','BriteCore')),('Lever / Bluelight Buenos Aires',lambda db:lever(db,'bluelightconsulting','Bluelight Consulting','Buenos Aires Province, Argentina'))]
  for name,fn in sources:
   group=name.split(' / ',1)[0]
   if group=='Findjobit Argentina':group='Findjobit'
   if not enabled(group):print(name,'deshabilitado',flush=True);continue
   try:
    n=fn(db)
    if n is None:print(name,'sincronización omitida: menos de una hora',flush=True);continue
    db.execute('INSERT INTO runs VALUES (?,?,?,?)',(NOW,name,n,None));db.commit();print(name,n,flush=True)
   except Exception as e:
    db.rollback();db.execute('INSERT INTO runs VALUES (?,?,?,?)',(NOW,name,0,str(e)));db.commit();failed+=1;print(name,'ERROR',str(e),file=sys.stderr,flush=True)
 return int(failed==len(sources))
if __name__=='__main__':sys.exit(main())
