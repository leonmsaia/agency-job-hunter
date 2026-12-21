"""Directorio basado exclusivamente en avisos disponibles localmente."""
import hashlib, json, sqlite3, urllib.parse

EXCLUDED={'empresa no informada','fuente no informada','confidencial','anonymous','anónimo','anonimo','freelancer','n/a','no informado','no informada'}

def key(name):
 return ' '.join((name or '').split()).casefold()

def identity(name):
 return hashlib.sha256(key(name).encode()).hexdigest()[:24]

def safe_url(url):
 try:
  p=urllib.parse.urlsplit(url or '')
  return url if p.scheme in ('http','https') and p.hostname and not p.username and not p.password else ''
 except (ValueError,TypeError):return ''

def collect(db):
 groups={}
 with sqlite3.connect(f'file:{db}?mode=ro',uri=True) as c:
  c.row_factory=sqlite3.Row
  rows=c.execute("""SELECT j.source,j.external_id,j.company,j.title,j.location,j.url,j.published,j.checked,
   CASE WHEN datetime(x.captured_at)>=datetime('now',CASE WHEN j.source='Get on Board' OR j.source='Himalayas' THEN '-24 hours' ELSE '-30 days' END) THEN x.content ELSE NULL END AS context
   FROM jobs j LEFT JOIN job_context x ON j.source=x.source AND j.external_id=x.external_id
   WHERE j.source!='Freelancer' AND (j.source!='Get on Board' OR datetime(j.checked)>=datetime('now','-24 hours'))
   AND (j.source!='Himalayas' OR datetime(j.checked)>=datetime('now','-24 hours')) ORDER BY j.checked DESC""")
  for row in rows:
   item=dict(row);name=' '.join((item['company'] or '').split()); norm=key(name)
   if not name or norm in EXCLUDED:continue
   ident=identity(name)
   if ident not in groups:groups[ident]={'id':ident,'name':name,'jobs':[],'sources':set(),'locations':set()}
   g=groups[ident];g['sources'].add(item['source']);g['locations'].add(item['location'] or 'No informada');item['url']=safe_url(item['url']);g['jobs'].append(item)
 for g in groups.values():
  g['sources']=sorted(g['sources']);g['locations']=sorted(g['locations']);g['count']=len(g['jobs']);g['checked']=g['jobs'][0]['checked']
 return groups

def overview(g):
 return {k:g[k] for k in ('id','name','sources','locations','count','checked')}

def fingerprint(g):
 data=[(j['source'],j['external_id'],j['title'],j['context']) for j in g['jobs'][:8]]
 return hashlib.sha256(json.dumps(data,ensure_ascii=False,sort_keys=True).encode()).hexdigest()
