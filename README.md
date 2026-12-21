# Job Hunter

Aplicación personal autoalojada que reúne oportunidades de tecnología, permite explorar empresas, comparar avisos con un CV y consultar referencias de ingresos. Incluye conectores para portales y proyectos freelance, SQLite y análisis bajo demanda con un servidor Ollama configurable.

## Empezar

Necesitás Docker y Docker Compose. Cloná este repositorio y ejecutá:

```bash
git clone https://github.com/leonmsaia/agency-job-hunter.git
cd agency-job-hunter
docker compose up -d --build
```

Abrí **http://localhost:8080**. Al iniciar se crea una base vacía y un volumen persistente. En **Configuración** seleccioná las fuentes que querés usar y configurá el endpoint y el modelo de Ollama. La aplicación no inicia un modelo por sí misma.

Para reunir avisos ejecutá una pasada manual:

```bash
docker compose exec job-hunter ./collect.sh
```

La primera pasada puede demorar. El dashboard muestra los registros encontrados; las fuentes pueden fallar de forma independiente. Para actualizar las referencias salariales, usá el botón de actualización en **Ingresos y cotizaciones**.

Para cambiar el puerto local, por ejemplo:

```bash
JOB_HUNTER_PORT=9090 docker compose up -d
```

La aplicación escucha únicamente en `127.0.0.1` del equipo anfitrión. No tiene usuarios ni contraseñas, y utiliza HTTP local: cualquier persona con acceso al navegador o al puerto puede consultar y modificar los datos. No la publiques en Internet ni la abras a una red compartida sin agregar autenticación, HTTPS y controles adecuados. El servidor de desarrollo incluido no está pensado para operar como servicio público.

## Qué ofrece

- Búsqueda, filtros y paginación de avisos de tecnología, con enlaces a la fuente original y contexto cuando está disponible.
- CV en Markdown y comparación bajo demanda con Ollama. El CV y la descripción se envían al endpoint que configures: elegí un servicio confiable.
- Directorio de empresas detectadas en los avisos, con notas y sitios agregados manualmente. El modelo puede resumir sus publicaciones; no investiga en la web ni verifica asociaciones.
- Referencias de la encuesta pública de Sysarmy y calculadora de proyectos. Son orientativas, no garantizan remuneraciones ni reemplazan una cotización profesional.
- Panel para habilitar fuentes, configurar búsquedas y credenciales, y cambiar el endpoint y modelo LLM.

Los avisos pueden estar vencidos, repetidos entre fuentes o incompletos. Los filtros por términos pueden omitir resultados; una consultora puede publicar para otra empresa y nombres idénticos pueden referirse a entidades distintas. Verificá siempre la fuente original y las conclusiones del modelo.

## Fuentes

Conectores implementados: Ashby, Greenhouse y Lever para bolsas seleccionadas; Get on Board, Himalayas, Remotive, Jobicy, Remote Backend Jobs, Findjobit, Empleos IT, We Work Remotely y Freelancer. La cobertura es parcial. Indeed, Workana y ZonaJobs figuran como enlaces, sin ingesta automática.

Freelancer viene deshabilitado. Para activarlo cargá tu token en Configuración, habilitá la fuente y creá una clave de caché **solo en una instalación nueva**, antes de recolectar:

```bash
docker compose exec job-hunter python -c "from cryptography.fernet import Fernet; from pathlib import Path; p=Path('/data/freelancer-key'); p.write_bytes(Fernet.generate_key()) if not p.exists() else None; p.chmod(0o600)"
```

Conservá la clave junto a la copia de seguridad: una clave distinta no puede leer la caché existente. La clave y el token se almacenan en el mismo volumen que la aplicación, por lo que el cifrado no protege de quien accede a ese volumen.

Cada proveedor tiene sus propios términos, restricciones de uso, retención y límites. Revisalos antes de automatizar, usar datos con modelos o redistribuirlos. Get on Board e Himalayas se ocultan si no fueron detectados durante las últimas 24 horas; Freelancer usa una caché de 24 horas. Los contextos tienen retención limitada; otros avisos pueden permanecer como históricos. La descarga, el procesamiento de encuestas y la cobertura dependen de servicios externos y pueden fallar si estos cambian.

## Ollama y configuración

La pantalla **Configuración** permite establecer la URL de generación compatible con Ollama (por ejemplo `http://host.docker.internal:11434/api/generate` si Ollama está disponible desde el contenedor), el nombre de un modelo instalado y una clave opcional. La URL por defecto es solo un ejemplo: según el sistema operativo y la red puede ser necesario cambiarla y configurar Ollama para aceptar conexiones desde Docker. No uses `localhost` para referirte al host desde dentro del contenedor.

En esa pantalla también se administran fuentes, búsquedas de Freelancer y tableros Ashby. Las claves se guardan en el volumen local y no se devuelven a la interfaz una vez cargadas. Los análisis requieren un modelo que devuelva JSON válido; una respuesta inválida, un modelo inexistente o falta de conectividad generan un error visible.

## Operación

```bash
docker compose ps
docker compose logs --tail=100 job-hunter
docker compose exec job-hunter ./collect.sh
docker compose restart job-hunter
docker compose stop
```

La recolección **no se programa automáticamente**. Para automatizarla, ejecutá `docker compose exec -T job-hunter ./collect.sh` desde el programador del equipo con el directorio del proyecto como directorio de trabajo. Ajustá frecuencia y permisos a las condiciones de cada fuente. `flock` evita pasadas simultáneas. Consultá los logs de cada pasada; el resultado global del script no resume necesariamente todos los fallos parciales.

## Persistencia y respaldos

El volumen Docker `job-data` contiene `jobs.sqlite3` (avisos y contexto), `private.sqlite3` (CV, resultados y notas), `freelancer.sqlite3` (caché cifrada), configuración, claves, exportaciones y el agregado salarial. Una reinstalación de contenedor conserva el volumen; eliminarlo borra los datos.

Antes de respaldar, detené la aplicación y cualquier recolección activa para obtener copias consistentes de SQLite. Hacé una copia privada del volumen completo y probá su restauración en un entorno aislado. No subas bases, certificados, CV, tokens ni claves al repositorio. Las referencias agregadas de Sysarmy se descargan bajo demanda; revisá la licencia de la encuesta antes de redistribuirlas.

## Arquitectura

`app.py` sirve el dashboard y las vistas de perfil, empresas, ingresos y configuración bajo un mismo origen. `dashboard.py` y `private.py` implementan las rutas; los recolectores alimentan SQLite; `settings.py` gestiona preferencias y credenciales; `companies.py` agrupa nombres; `sysarmy_data.py` genera los agregados. La imagen incluye Python y `cryptography`; no monta librerías del host. La configuración y los datos residen en `/data` dentro del contenedor.

No hay todavía una suite completa, CI, migraciones, detección fiable de avisos cerrados ni deduplicación entre fuentes. La encuesta implementada corresponde a una edición específica y no cambia automáticamente a la siguiente. El repositorio no declara aún una licencia de código.
