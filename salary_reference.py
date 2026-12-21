"""Referencias salariales orientativas por título, sin inventar requisitos."""
import re
RULES=(
 (r'\b(?:technical lead|tech lead|technical leader|líder técnico|lider tecnico)\b','Technical Leader'),
 (r'\b(?:architect|arquitect[oa])\b','Architect'),
 (r'\b(?:engineering manager|director de (?:sistemas|tecnología|tecnologia|desarrollo)|cto)\b','Manager / Director'),
 (r'\b(?:data engineer|ingenier[oa] de datos)\b','Data Engineer'),
 (r'\b(?:data scientist|cient[ií]fic[oa] de datos)\b','Data Scientist'),
 (r'\b(?:data analyst|bi analyst|analista de datos)\b','BI Analyst / Data Analyst'),
 (r'\b(?:ai engineer|machine learning engineer|ingenier[oa] de ia)\b','AI Engineer'),
 (r'\b(?:devops|sysadmin|site reliability|\bsre\b)\b','SysAdmin / DevOps / SRE'),
 (r'\b(?:qa engineer|qa tester|quality assurance|tester)\b','QA / Tester'),
 (r'\b(?:security engineer|cybersecurity|cyber security|seguridad inform[aá]tica)\b','Infosec'),
 (r'\b(?:business analyst|analista de negocios)\b','Business Analyst'),
 (r'\b(?:product owner)\b','Product Owner'),
 (r'\b(?:developer|desarrollador[ae]?|programador[ae]?|software engineer|ingenier[oa] de software|full.?stack|back.?end|front.?end)\b','Developer'),
)
SENIORITY=((r'\b(?:senior|sr\.?|sr)\b','Senior'),(r'\b(?:semi.?senior|ssr|mid.?level|midlevel)\b','Semi-Senior'),(r'\b(?:junior|jr\.?)\b','Junior'))

def reference(job,survey):
 title=job.get('title') or ''
 if not isinstance(title,str) or re.search(r'\b(?:sales|ventas|recruiter|recruiting|reclutador|talent acquisition)\b',title,re.I):return None
 role=next((target for pattern,target in RULES if re.search(pattern,title,re.I)),None)
 if not role:return None
 # Evitar que "semi-senior" se clasifique como senior por una coincidencia parcial.
 seniority=next((target for pattern,target in reversed(SENIORITY) if re.search(pattern,title,re.I)),'')
 contract=''
 if re.search(r'\bfreelance\b',title,re.I):contract='Freelance'
 elif re.search(r'\bcontractor\b',title,re.I):contract='Contractor'
 group=next((x for x in survey.get('grupos',[]) if x['rol']==role and x['seniority']==seniority and x['contrato']==contract),None)
 stats=group.get('bruto') if group else None
 if not stats:return None
 return {'rol':role,'seniority':seniority,'contrato':contract,'n':stats['n'],'mediana':stats['mediana'],'p25':stats['p25'],'p75':stats['p75'],'edicion':survey['edicion'],'periodo':survey['periodo'],'fuente':survey['fuente']}
