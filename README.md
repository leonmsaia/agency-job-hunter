# Job Hunter

Aplicación personal autoalojada que reúne oportunidades de tecnología, permite explorar empresas, comparar avisos con un CV y consultar referencias de ingresos. Incluye conectores para portales y proyectos freelance, SQLite y análisis bajo demanda con un servidor Ollama configurable.

## Instalación paso a paso

### 1. Preparar el equipo

Instalá [Git](https://git-scm.com/install/) y [Docker con Compose](https://docs.docker.com/compose/install/). En Windows y macOS podés usar Docker Desktop; en Linux también podés instalar Docker Engine y el complemento Compose. Abrí Docker Desktop si corresponde, o comprobá que el servicio Docker esté iniciado.

En una terminal verificá:

```bash
git --version
docker --version
docker compose version
docker info
```

Si `docker info` falla, revisá que Docker esté iniciado y que tu usuario tenga permiso para usarlo. Hace falta conexión a Internet para descargar imágenes y consultar fuentes. Para los análisis también necesitás espacio y memoria para un modelo local; su consumo depende del modelo elegido.

### 2. Clonar y encender

```bash
git clone https://github.com/leonmsaia/agency-job-hunter.git
cd agency-job-hunter
docker compose up -d --build
docker compose ps
```

Abrí **http://localhost:8080** en el mismo equipo. El servicio debe figurar en ejecución. Al iniciar se crean una base vacía y un volumen persistente; no se copian avisos, CV ni credenciales de otras instalaciones. Si el repositorio es privado necesitás acceso autorizado para clonarlo.

El puerto local puede cambiarse, por ejemplo `JOB_HUNTER_PORT=9090 docker compose up -d` en macOS/Linux; en PowerShell usá `$env:JOB_HUNTER_PORT=9090` antes de `docker compose up -d`. Abrí luego `http://localhost:9090`.

### 3. Elegir fuentes y traer avisos

1. Entrá a **Configuración** y elegí qué fuentes activar. Ajustá los tableros Ashby y las búsquedas si querés.
2. Guardá los cambios y, en la terminal abierta dentro de la carpeta del proyecto, ejecutá:

   ```bash
   docker compose exec job-hunter ./collect.sh
   ```

3. Esperá a que termine y actualizá la página de oportunidades. La primera pasada puede demorar; cada fuente informa resultados o errores en la salida. Algunas pueden no devolver avisos o fallar de manera independiente.

Freelancer está deshabilitado al principio; requiere un token propio y la clave local descriptos en [Fuentes](#fuentes). Esta pasada es manual: consultá [Operación](#operación) para programarla.

### 4. Configurar un modelo local

El modelo es opcional para listar avisos, pero necesario para analizar CV y empresas. Una forma de ejecutarlo sin instalar Ollama en el equipo es agregar su contenedor a la misma red privada de Compose:

```bash
docker compose -f compose.yaml -f compose.local-ai.yaml up -d
docker compose -f compose.yaml -f compose.local-ai.yaml exec ollama ollama pull qwen3.5:4b
```

La descarga puede tardar y ocupar varios gigabytes. Este ejemplo usa CPU; la velocidad y los recursos dependen del equipo. Para aceleración por GPU consultá la [guía oficial de Ollama para Docker](https://docs.ollama.com/docker). El volumen `ollama-data` conserva el modelo. Si el modelo elegido no es compatible con tu equipo, elegí otro instalado que pueda generar JSON y escribí exactamente su nombre en Configuración.

En **Configuración → Modelo de análisis** cargá:

- Endpoint: `http://ollama:11434/api/generate`
- Modelo: `qwen3.5:4b` o el nombre exacto del modelo que descargaste.
- Clave: dejala vacía para esta instalación local de Ollama.

Guardá. El servicio Ollama de este ejemplo no publica ningún puerto al equipo anfitrión; Job Hunter lo alcanza por la red interna de Compose. Si ya tenés Ollama en otro servidor, omití estos comandos y usá su endpoint accesible desde el contenedor. Para administrar ambos servicios con el archivo opcional, usá siempre los dos `-f` del ejemplo; detenerlos no elimina sus volúmenes.

### 5. Cargar el CV y probar

1. Abrí **Perfil y match**, pegá el CV en Markdown o seleccioná el archivo y elegí **Guardar CV**.
2. Volvé a **Oportunidades**, elegí un aviso y pulsá **Analizar**. Si no hay suficiente contexto, pegá la descripción y los requisitos del aviso antes de iniciar el análisis.
3. Esperá el resultado y contrastá sus conclusiones con el aviso. Para preparar la candidatura, elegí el idioma, pulsá **Generar documentos**, revisá y editá los borradores y descargá cada archivo de texto. El formato simple ayuda a su lectura por ATS, pero no garantiza resultados. Si modificás el CV o el contexto, analizá otra vez. También podés usar **Empresas** para analizar sus publicaciones.
4. En **Ingresos y cotizaciones**, actualizá la encuesta para generar las referencias salariales disponibles.

La aplicación escucha únicamente en `127.0.0.1` del equipo anfitrión. No tiene usuarios ni contraseñas, y utiliza HTTP local: cualquier persona con acceso al navegador o al puerto puede consultar y modificar los datos. No la publiques en Internet ni la abras a una red compartida sin agregar autenticación, HTTPS y controles adecuados. El servidor incluido no está pensado para operar como servicio público.

## Qué ofrece

- Búsqueda, filtros y paginación de avisos de tecnología, con enlaces a la fuente original y contexto cuando está disponible.
- CV en Markdown y comparación bajo demanda con Ollama. Después del análisis podés generar, revisar, editar y descargar un CV en texto simple, una carta y un correo adaptados a la oportunidad. El idioma se detecta a partir del anuncio y también podés elegir español o inglés. El CV y la descripción se envían al endpoint que configures: elegí un servicio confiable.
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

## Problemas frecuentes

- **No abre la página:** ejecutá `docker compose ps` y `docker compose logs --tail=100 job-hunter`. Comprobá que el puerto no esté ocupado y que Docker esté iniciado.
- **No aparecen ofertas:** ejecutá una recolección, revisá los mensajes de cada fuente y verificá qué fuentes están habilitadas. La base inicial está vacía.
- **No conecta con Ollama:** comprobá que el servicio y el modelo estén disponibles. Con el ejemplo de contenedor usá `http://ollama:11434/api/generate`, no `localhost`, y revisá `docker compose -f compose.yaml -f compose.local-ai.yaml logs --tail=100 ollama`.
- **El análisis tarda o devuelve un formato inválido:** esperá a que el modelo cargue; probá un modelo compatible con tus recursos que produzca JSON válido y verificá la conectividad. La IA puede equivocarse.
- **Sin referencias salariales:** actualizá la encuesta desde la sección de ingresos. El formato o la disponibilidad de la fuente pueden cambiar.

## Persistencia y respaldos

El volumen Docker `job-data` contiene `jobs.sqlite3` (avisos y contexto), `private.sqlite3` (CV, resultados y notas), `freelancer.sqlite3` (caché cifrada), configuración, claves, exportaciones y el agregado salarial. Una reinstalación de contenedor conserva el volumen; eliminarlo borra los datos.

Antes de respaldar, detené la aplicación y cualquier recolección activa para obtener copias consistentes de SQLite. Hacé una copia privada del volumen completo y probá su restauración en un entorno aislado. No subas bases, certificados, CV, tokens ni claves al repositorio. Las referencias agregadas de Sysarmy se descargan bajo demanda; revisá la licencia de la encuesta antes de redistribuirlas.

## Arquitectura

`app.py` sirve el dashboard y las vistas de perfil, empresas, ingresos y configuración bajo un mismo origen. `dashboard.py` y `private.py` implementan las rutas; los recolectores alimentan SQLite; `settings.py` gestiona preferencias y credenciales; `companies.py` agrupa nombres; `sysarmy_data.py` genera los agregados. La imagen incluye Python y `cryptography`; no monta librerías del host. La configuración y los datos residen en `/data` dentro del contenedor.

Hay una prueba de integración local con modelo simulado (`python3 -m unittest discover -s tests -v`); todavía no hay una suite completa, CI, migraciones, detección fiable de avisos cerrados ni deduplicación entre fuentes. La encuesta implementada corresponde a una edición específica y no cambia automáticamente a la siguiente.

## Licencia

El código y la documentación propios se distribuyen bajo la [licencia MIT](LICENSE). Los modelos, dependencias, ofertas y datos de terceros mantienen sus propias licencias y condiciones.
