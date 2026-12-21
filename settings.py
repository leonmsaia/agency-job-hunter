"""Configuración local de Job Hunter, sin credenciales en las respuestas."""
import fcntl, json, os, tempfile, urllib.parse
from pathlib import Path
ROOT=Path(os.environ.get('JOB_HUNTER_DATA','./data')).resolve()
PATH=ROOT/'settings.json'
TOKEN=ROOT/'freelancer-token'
LLM_KEY=ROOT/'llm-key'
SOURCES=('Freelancer','We Work Remotely','Empleos IT','Findjobit','Jobicy','Get on Board','Remotive','Greenhouse','Lever','Ashby','Himalayas','Remote Backend Jobs')
DEFAULT={'llm_endpoint':'http://host.docker.internal:11434/api/generate','llm_model':'qwen3.5:4b','freelancer_endpoint':'https://www.freelancer.com/api/projects/0.1/projects/active/','freelancer_queries':['php','laravel','python','django','backend','software architect'],'ashby_boards':['canals','Zable','ElevenLabs','anyone-ai','pyyne','silver','homevision','Scale Army Careers','breakmark'],'sources':{s:s!='Freelancer' for s in SOURCES}}

def load():
    data={**DEFAULT,'sources':dict(DEFAULT['sources'])}
    if PATH.exists():
        saved=json.loads(PATH.read_text(encoding='utf-8'))
        if not isinstance(saved,dict):raise ValueError('Configuración inválida')
        for k in DEFAULT:
            if k=='sources':data[k].update(saved.get(k,{}))
            elif k in saved:data[k]=saved[k]
    return data

def enabled(name):return load()['sources'].get(name,True)

def atomic_write(path, content):
    fd,name=tempfile.mkstemp(prefix='.settings-',dir=ROOT)
    try:
        os.fchmod(fd,0o600)
        with os.fdopen(fd,'w',encoding='utf-8') as f:f.write(content);f.flush();os.fsync(f.fileno())
        os.replace(name,path)
    finally:
        if os.path.exists(name):os.unlink(name)

def public():
    d=load();d['freelancer_token_configured']=TOKEN.exists() and TOKEN.stat().st_size>0;d['llm_key_configured']=LLM_KEY.exists() and LLM_KEY.stat().st_size>0
    return d

def validate(data):
    if not isinstance(data,dict):raise ValueError('Configuración inválida')
    out={}
    for key in ('llm_endpoint','freelancer_endpoint'):
        v=data.get(key);p=urllib.parse.urlsplit(v if isinstance(v,str) else '')
        if not isinstance(v,str) or len(v)>2048 or p.scheme not in ('http','https') or not p.hostname or p.username or p.password or p.fragment or p.query:raise ValueError('Endpoint inválido: '+key)
        if key=='freelancer_endpoint' and (p.scheme!='https' or p.hostname!='www.freelancer.com' or p.port not in (None,443) or not p.path.startswith('/api/')):raise ValueError('El endpoint de Freelancer debe usar su dominio HTTPS y una ruta /api/.')
        out[key]=v
    model=data.get('llm_model')
    if not isinstance(model,str) or not model.strip() or len(model)>200:raise ValueError('Modelo inválido')
    out['llm_model']=model.strip()
    for key in ('freelancer_queries','ashby_boards'):
        vals=data.get(key)
        if not isinstance(vals,list) or not vals or len(vals)>50 or any(not isinstance(v,str) or not v.strip() or len(v)>100 for v in vals):raise ValueError('Lista inválida: '+key)
        out[key]=list(dict.fromkeys(v.strip() for v in vals))
    sources=data.get('sources')
    if not isinstance(sources,dict) or set(sources)!=set(SOURCES) or any(type(v) is not bool for v in sources.values()):raise ValueError('Selección de fuentes inválida')
    out['sources']=sources
    for flag in ('clear_freelancer_token','clear_llm_key'):
        if type(data.get(flag,False)) is not bool:raise ValueError('Opción de credencial inválida')
    for key in ('freelancer_token','llm_key'):
        value=data.get(key,'')
        if not isinstance(value,str) or len(value)>4096 or any(c in value for c in '\r\n'):raise ValueError('Credencial inválida')
    return out

def save(data):
    clean=validate(data)
    with open(ROOT/'settings.lock','a') as lock:
        os.chmod(ROOT/'settings.lock',0o600);fcntl.flock(lock,fcntl.LOCK_EX)
        if data.get('clear_freelancer_token'):
            TOKEN.unlink(missing_ok=True)
        elif data.get('freelancer_token'):atomic_write(TOKEN,data['freelancer_token'].strip())
        if data.get('clear_llm_key'):
            LLM_KEY.unlink(missing_ok=True)
        elif data.get('llm_key'):atomic_write(LLM_KEY,data['llm_key'].strip())
        atomic_write(PATH,json.dumps(clean,ensure_ascii=False,indent=2)+'\n')
    return public()
