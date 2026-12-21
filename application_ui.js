(()=>{
 const $=id=>document.getElementById(id), target=$('match-result')||$('result'); if(!target)return;
 let ticket='',details=null,serial=0;
 const box=document.createElement('section');box.hidden=true;box.className='application-docs';box.style.cssText='margin-top:18px;padding:18px;border:1px solid #e0e1eb;border-radius:14px;background:#f7f8fd';
 const heading=document.createElement('h3');heading.textContent='Preparar candidatura';box.append(heading);
 const explain=document.createElement('p');explain.textContent='Generá borradores en texto simple, revisalos y editalos antes de descargarlos. Las palabras clave deben reflejar experiencia real; ningún formato garantiza superar un ATS.';box.append(explain);
 const label=document.createElement('label');label.textContent='Idioma de los documentos ';const lang=document.createElement('select');lang.style.cssText='display:block;width:100%;max-width:320px;margin:8px 0 12px;padding:8px';for(const [v,t] of [['auto','Detectar idioma de la oferta'],['es','Español'],['en','Inglés']])lang.add(new Option(t,v));label.append(lang);box.append(label);
 const generate=document.createElement('button');generate.type='button';generate.textContent='Generar documentos';box.append(generate);
 const status=document.createElement('p');status.setAttribute('role','status');box.append(status);
 const outputs=document.createElement('div');box.append(outputs);target.after(box);
 window.applicationReset=()=>{serial++;ticket='';details=null;box.hidden=true;outputs.replaceChildren();status.textContent=''};
 window.applicationReady=(token,payload)=>{serial++;ticket=token;details=payload;box.hidden=false;outputs.replaceChildren();status.textContent='';lang.value='auto'};
 generate.onclick=async()=>{
  if(!ticket||!details)return;const run=++serial;generate.disabled=true;outputs.replaceChildren();status.textContent='Generando los documentos…';
  try{const response=await fetch('/api/application',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...details,match_token:ticket,language:lang.value})});const result=await response.json();if(!response.ok)throw Error(result.error||'No se pudieron generar los documentos.');if(run!==serial)return;
   status.textContent='Idioma: '+(result.idioma==='en'?'inglés':'español')+'. Revisá todos los datos antes de usar los borradores.';
   for(const [key,title,filename] of [['cv','CV compatible con ATS','cv.txt'],['carta','Carta de presentación','carta.txt'],['email','Correo de presentación','correo.txt']]){
    const section=document.createElement('div');section.style.marginTop='18px';const titleEl=document.createElement('h4');titleEl.textContent=title;section.append(titleEl);
    const area=document.createElement('textarea');area.value=result[key];area.setAttribute('aria-label',title);area.style.cssText='display:block;width:100%;min-height:180px;padding:10px;box-sizing:border-box;white-space:pre-wrap';section.append(area);
    const download=document.createElement('button');download.type='button';download.textContent='Descargar '+title;download.style.marginTop='8px';download.onclick=()=>{const url=URL.createObjectURL(new Blob(['\ufeff',area.value],{type:'text/plain;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000)};section.append(download);outputs.append(section);
   }
  }catch(e){if(run===serial)status.textContent=e.message}finally{generate.disabled=false}
 };
 if($('context'))$('context').addEventListener('input',window.applicationReset);
 if($('description'))$('description').addEventListener('input',window.applicationReset);
 if($('job'))$('job').addEventListener('change',window.applicationReset);
 if($('cv'))$('cv').addEventListener('input',window.applicationReset);
})();
