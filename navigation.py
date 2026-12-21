"""Menú compartido de Job Hunter para todas sus vistas."""
import re

NAV='''<aside class="side-nav"><a class="side-brand" href="/">Job Hunter<span>.</span></a><div class="side-sub">inteligencia laboral</div><nav aria-label="Navegación principal"><a data-nav="inicio" href="/">Resumen</a><a data-nav="oportunidades" href="/#oportunidades">Oportunidades</a><a data-nav="fuentes" href="/#fuentes">Otras fuentes</a><a data-nav="empresas" href="/empresas">Empresas</a><a data-nav="perfil" href="/perfil">Perfil y match</a><a data-nav="ingresos" href="/ingresos">Ingresos y cotizaciones</a><a data-nav="configuracion" href="/configuracion">Configuración</a></nav><div class="side-foot">HERRAMIENTA PERSONAL<br>Información de fuentes externas</div></aside>'''

CSS='''\n/* Navegación común: los estilos de cada pantalla no modifican el menú. */
aside.side-nav{box-sizing:border-box;position:fixed;inset:0 auto 0 0;width:252px;background:#eceef9;padding:30px 16px;display:flex;flex-direction:column;z-index:2;overflow-y:auto;font-family:Roboto,'Segoe UI',system-ui,sans-serif;font-size:14px;line-height:1.5}
aside.side-nav *{box-sizing:border-box}aside.side-nav .side-brand{display:block;font-size:22px;line-height:1.5;font-weight:750;letter-spacing:-.7px;color:#252b54;padding:0 12px;text-decoration:none}aside.side-nav .side-brand span{color:#5367ba}aside.side-nav .side-sub{color:#69708a;font-size:10px;line-height:1.5;letter-spacing:1.5px;text-transform:uppercase;margin:3px 12px 28px}aside.side-nav nav a{display:block;color:#42475a;padding:11px 16px;border-radius:100px;margin:3px 0;font-family:inherit;font-size:14px;line-height:1.5;font-weight:500;text-decoration:none}aside.side-nav nav a:hover,aside.side-nav nav a[aria-current]{background:#dce3ff;color:#243b88}aside.side-nav nav a[aria-current]{font-weight:700}aside.side-nav nav a:focus-visible{outline:3px solid #536fd2;outline-offset:3px}aside.side-nav .side-foot{margin:auto 12px 0;padding-top:28px;font-size:11px;line-height:1.6;color:#6d7285}
@media(max-width:760px){aside.side-nav{position:static;width:100%;padding:16px 16px 10px;overflow:visible}aside.side-nav .side-sub,aside.side-nav .side-foot{display:none}aside.side-nav nav{display:flex;overflow-x:auto;gap:4px;margin-top:12px}aside.side-nav nav a{white-space:nowrap;flex:none;padding:9px 15px;margin:0}}
'''

SCRIPT='''<script>
(()=>{const nav=document.querySelector('aside.side-nav nav');if(!nav)return;const links=[...nav.querySelectorAll('a[data-nav]')];function mark(name){for(const a of links){a.classList.remove('active','current');if(a.dataset.nav===name)a.setAttribute('aria-current',name==='inicio'||name==='perfil'||name==='ingresos'||name==='empresas'||name==='configuracion'?'page':'location');else a.removeAttribute('aria-current')}}const dashboard=location.pathname==='/';function fromLocation(){if(dashboard){const part=location.hash.slice(1);mark(['oportunidades','fuentes'].includes(part)?part:'inicio')}else if(location.pathname==='/ingresos')mark('ingresos');else if(location.pathname==='/empresas')mark('empresas');else if(location.pathname==='/configuracion')mark('configuracion');else mark('perfil')}fromLocation();window.addEventListener('hashchange',fromLocation);if(dashboard){let ticking=false;window.addEventListener('scroll',()=>{if(ticking)return;ticking=true;requestAnimationFrame(()=>{let section='inicio';for(const id of ['oportunidades','fuentes']){const el=document.getElementById(id);if(el&&el.getBoundingClientRect().top<=180)section=id}mark(section);ticking=false})},{passive:true})}})();
</script>'''

def render(raw):
    text=raw.decode('utf-8') if isinstance(raw,bytes) else raw
    text,count=re.subn(r'<aside class="(?:side-nav|side)">.*?</aside>',lambda _:NAV,text,count=1,flags=re.S)
    if count!=1:raise ValueError('No se encontró el menú de navegación')
    text=text.replace('</style>',CSS+'</style>',1)
    if '</body>' in text:text=text.replace('</body>',SCRIPT+'</body>',1)
    else:text=text.replace('</html>',SCRIPT+'</html>',1)
    return text.encode('utf-8')
