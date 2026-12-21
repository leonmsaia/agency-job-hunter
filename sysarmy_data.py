#!/usr/bin/env python3
"""Resume la encuesta pública Sysarmy 2026.1 sin almacenar respuestas individuales."""
import csv, io, json, os, tempfile, urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
ROOT=Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve()
FILE=ROOT/'sysarmy_2026_1.json'
URL='https://docs.google.com/spreadsheets/d/1PBQxpX3jQtuD92N9BcJtYxzCtPgyY3Y90bVBFPKbUmY/export?format=csv&gid=1573075392'
SOURCE='https://sysarmy.com/blog/posts/resultados-de-la-encuesta-de-sueldos-2026-1/'
COLS=('trabajo_de','seniority','tipo_de_contrato','dedicacion','ultimo_salario_mensual_o_retiro_bruto_en_pesos_argentinos','ultimo_salario_mensual_o_retiro_neto_en_pesos_argentinos')
MIN_N=10
TECH_FIELDS=('lenguajes_de_programacion_o_tecnologias_que_utilices_en_tu_puesto_actual','frameworksherramientas_y_librerias_que_utilices_en_tu_puesto_actual')
TECH_MAP={'php':'PHP','laravel':'Laravel','python':'Python','django':'Django','flask':'Flask','fastapi':'FastAPI','java':'Java','javascript':'JavaScript','typescript':'TypeScript','react.js':'React.js','node.js':'Node.js','.net':'.NET','.net core':'.NET Core','c#':'C#','go':'Go','sql':'SQL','angular':'Angular','vue.js':'Vue.js','wordpress':'WordPress','spring':'Spring','kotlin':'Kotlin','c++':'C++','ruby':'Ruby'}

def quantile(sorted_values,p):
 pos=(len(sorted_values)-1)*p;lo=int(pos);hi=min(lo+1,len(sorted_values)-1)
 return round(sorted_values[lo]+(sorted_values[hi]-sorted_values[lo])*(pos-lo))

def amount(value):
 try:
  n=float(value)
  return n if 0<n<1e12 else None
 except (TypeError,ValueError):return None

def build(blob):
 text=blob.decode('utf-8-sig');rows=list(csv.reader(io.StringIO(text)))
 if 'Creative Commons Atribución-NoComercial-CompartirIgual 4.0' not in text[:5000]:raise ValueError('No se pudo verificar la licencia esperada')
 idx=next((i for i,row in enumerate(rows[:20]) if all(c in row for c in COLS+TECH_FIELDS)),None)
 if idx is None:raise ValueError('Cambió el formato de la encuesta')
 h=rows[idx]; indices={k:h.index(k) for k in COLS+TECH_FIELDS};groups=defaultdict(lambda:{'bruto':[],'neto':[]});tech_groups=defaultdict(lambda:{'bruto':[],'neto':[]});roles=set();seniorities=set();contracts=set();eligible=0
 for row in rows[idx+1:]:
  if len(row)<len(h):continue
  get=lambda k:row[indices[k]].strip()
  role,sen,contract,work=(get(k) for k in COLS[:4])
  if work!='Full-Time' or not role or not sen or not contract:continue
  gross,net=amount(get(COLS[4])),amount(get(COLS[5]))
  if gross is None and net is None:continue
  eligible+=1;roles.add(role);seniorities.add(sen);contracts.add(contract)
  technologies={TECH_MAP[v.strip().casefold()] for field in TECH_FIELDS for v in get(field).split(',') if v.strip().casefold() in TECH_MAP}
  for r in ('',role):
   for s in ('',sen):
    for c in ('',contract):
     g=groups[(r,s,c)]
     if gross is not None:g['bruto'].append(gross)
     if net is not None:g['neto'].append(net)
     for technology in technologies:
      tg=tech_groups[(r,s,c,technology)]
      if gross is not None:tg['bruto'].append(gross)
      if net is not None:tg['neto'].append(net)
 def summary(vals):
  if len(vals)<MIN_N:return None
  vals.sort();return {'n':len(vals),'p25':quantile(vals,.25),'mediana':quantile(vals,.5),'p75':quantile(vals,.75)}
 result=[]
 for (role,sen,contract),g in sorted(groups.items()):
  b,n=summary(g['bruto']),summary(g['neto'])
  if b or n:result.append({'rol':role,'seniority':sen,'contrato':contract,'bruto':b,'neto':n})
 tech_result=[]
 for (role,sen,contract,technology),g in sorted(tech_groups.items()):
  b,n=summary(g['bruto']),summary(g['neto'])
  if b or n:tech_result.append({'rol':role,'seniority':sen,'contrato':contract,'tecnologia':technology,'bruto':b,'neto':n})
 if eligible<1000 or not result:raise ValueError('La encuesta no contiene suficientes datos válidos')
 return {'edicion':'2026.1','periodo':'diciembre 2025 a febrero 2026','fecha_publicacion':'2026-03-06','actualizado_en':datetime.now(timezone.utc).isoformat(),'fuente':SOURCE,'licencia':'CC BY-NC-SA 4.0','licencia_url':'https://creativecommons.org/licenses/by-nc-sa/4.0/','muestra_total':len(rows)-idx-1,'muestra_full_time':eligible,'minimo_muestra':MIN_N,'moneda':'ARS','unidad':'mensual','dedicacion':'Full-Time','roles':sorted({item['rol'] for item in result if item['rol'] and not item['seniority'] and not item['contrato']}),'seniorities':sorted(seniorities),'contratos':sorted(contracts),'grupos':result,'tecnologias':sorted({x['tecnologia'] for x in tech_result if not x['rol'] and not x['seniority'] and not x['contrato']}),'grupos_tecnologia':tech_result}

def refresh():
 req=urllib.request.Request(URL,headers={'User-Agent':'AgencyJobHunter/0.1 personal analysis'})
 with urllib.request.urlopen(req,timeout=45) as r:
  blob=r.read(12_000_001)
 if len(blob)>12_000_000:raise ValueError('Encuesta demasiado grande')
 data=build(blob)
 fd,tmp=tempfile.mkstemp(dir=ROOT,prefix='.sysarmy-')
 try:
  os.fchmod(fd,0o600)
  with os.fdopen(fd,'w',encoding='utf-8') as f:json.dump(data,f,ensure_ascii=False);f.flush();os.fsync(f.fileno())
  os.replace(tmp,FILE)
 finally:
  if os.path.exists(tmp):os.unlink(tmp)
 return data

def load():return json.loads(FILE.read_text(encoding='utf-8'))
if __name__=='__main__':
 d=refresh();print('edición',d['edicion'],'total',d['muestra_total'],'full-time',d['muestra_full_time'],'grupos',len(d['grupos']))
