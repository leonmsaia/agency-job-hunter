import html, json, re, urllib.request, urllib.parse, xml.etree.ElementTree as ET
from html.parser import HTMLParser
from freelancer_cache import freelancer_jobs

class Text(HTMLParser):
 def __init__(self): super().__init__(); self.parts=[]
 def handle_data(self, text): self.parts.append(text)
def clean(value):
 p=Text();p.feed(html.unescape(value or ''));return re.sub(r'\s+',' ',' '.join(p.parts)).strip()[:20000]
def get(url):
 req=urllib.request.Request(url,headers={'User-Agent':'AgencyJobHunter/0.1 personal','Accept':'application/json, application/rss+xml'})
 with urllib.request.urlopen(req,timeout=12) as r:
  b=r.read(5000001)
  if len(b)>5000000:raise ValueError('Respuesta demasiado grande')
  return b
def retrieve(source,eid,title):
 if source=='Freelancer':
  j=next((j for j in freelancer_jobs() if j.get('external_id')==eid),None)
  return clean(j.get('description','')) if j else ''
 if source=='Lever':
  return ''  # La descripción llega con la recolección; sin adivinar la empresa.
 if source=='Greenhouse' and eid.isdecimal():
  d=json.loads(get('https://boards-api.greenhouse.io/v1/boards/santex/jobs/'+eid));return clean(d.get('content',''))
 if source=='ashby':
  u=urllib.parse.urlsplit(eid);parts=u.path.strip('/').split('/')
  if u.hostname!='jobs.ashbyhq.com' or len(parts)!=2:return ''
  d=json.loads(get('https://api.ashbyhq.com/posting-api/job-board/'+urllib.parse.quote(parts[0],safe='')))
  j=next((x for x in d.get('jobs',[]) if (x.get('jobUrl') or '').rstrip('/').split('?')[0]==eid.rstrip('/').split('?')[0]),None)
  return clean((j or {}).get('descriptionPlain') or (j or {}).get('descriptionHtml',''))
 if source=='Remotive':
  q=urllib.parse.urlencode({'search':title});d=json.loads(get('https://remotive.com/api/remote-jobs?'+q))
  j=next((x for x in d.get('jobs',[]) if str(x.get('id'))==eid),None)
  return clean((j or {}).get('description',''))
 if source=='Get on Board':
  q=urllib.parse.urlencode({'query':title,'per_page':50,'page':1})
  d=json.loads(get('https://www.getonbrd.com/api/v0/search/jobs?'+q));j=next((x for x in d.get('data',[]) if x.get('id')==eid),None)
  if not j:return ''
  a=j.get('attributes',{});return clean(' '.join(a.get(k) or '' for k in ('projects','functions','description','desirable')))
 if source=='We Work Remotely':
  target=urllib.parse.urlsplit(eid)._replace(query='',fragment='').geturl().rstrip('/')
  for category in ('remote-programming-jobs','remote-devops-sysadmin-jobs'):
   data=get('https://weworkremotely.com/categories/'+category+'.rss')
   if b'<!DOCTYPE' in data.upper() or b'<!ENTITY' in data.upper():continue
   for item in ET.fromstring(data).findall('./channel/item'):
    url=urllib.parse.urlsplit(item.findtext('link') or '')._replace(query='',fragment='').geturl().rstrip('/')
    if url==target:return clean(item.findtext('description') or '')
 return ''
