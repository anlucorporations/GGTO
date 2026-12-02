# Manual de Cloud Run y Cloud SQL — GGTO (CANTV, Central Francisco Salias / Área 4)
> **DESPLIEGUE VIGENTE (verificado 27/11/2026):** Cloud Run `ggto-web` en `ggto-prod-txblvento2` (europe-west1), <https://ggto-web-695669822281.europe-west1.run.app>, imagen `ggto-web:v111` (verificado en vivo 02/12/2026 con `gcloud run services describe`; revisión `ggto-web-00021-7gp`; `v108` documentado en `asistente-ggto/DESPLIEGUE.md:139`); BD `ggtov2` en PostgreSQL 16.15 de `vm-databases` (10.140.0.2:5432) vía conector VPC `ggto-connector`, **51 tablas** informadas por `/ready` (verificado en vivo 02/12/2026); Cloud SQL `ggto-db` = respaldo. 5 jobs de Scheduler `ENABLED` (`RepoTecnico/scripts/11_desplegar_ggto_web.sh:180-185`); la mención a un job `ggto-sql-check` en versiones anteriores era **incorrecta**: no existe en GCP (verificado 01/12/2026 con `gcloud scheduler jobs list` en los tres proyectos). Asistente `asistente-ggto` recreado en `vm-preview` con los secretos de Secret Manager `ggto-telegram-bot-token` y `ggto-telegram-webhook-secret`; webhook `https://vm-preview.tailb951ba.ts.net/telegram` activo, fail-closed y con 0 pendientes (`asistente-ggto/DESPLIEGUE.md:109-130`); grupo `GGTOv3-PDE` operativo (`:132-152`). APK `1.15.26+51` (`app_movil/pubspec.yaml:5`). **El resto de este archivo es histórico/previsto y no describe el despliegue actual.**

Este manual documenta el despliegue real de la plataforma **GGTO** en Google Cloud: el servicio
Cloud Run que sirve la API y la SPA, la instancia Cloud SQL que aloja la base `ggtov2`, la imagen
de contenedor, la forma en que la aplicación se conecta y los riesgos vigentes. Cada afirmación
se respalda con referencias `ruta:línea` verificadas; lo no comprobable se declara como
**pendiente de confirmar**.

## Estado real del despliegue

El despliegue definitivo no vive en el proyecto previsto `ggtov2`. La facturación de `ggtov2`
está **bloqueada** porque el cupo de cinco proyectos de la cuenta de facturación está agotado
(`RepoTecnico/entornos_globales.md:364`, `RepoTecnico/entornos_globales.md:57`). Por esa razón, el
servicio se aloja temporalmente en el proyecto **`ggto-prod-txblvento2`**, que sí tiene facturación
activa, apuntando a la base `ggtov2` de la instancia compartida
(`RepoTecnico/entornos_globales.md:313-314`).

| Elemento | Valor verificado | Referencia |
|---|---|---|
| Proyecto actual | `ggto-prod-txblvento2` | `RepoTecnico/entornos_globales.md:318` |
| Servicio | Cloud Run `ggto-web` | `RepoTecnico/entornos_globales.md:318` |
| Región | `europe-west1` | `RepoTecnico/entornos_globales.md:318` |
| URL principal | `https://ggto-web-695669822281.europe-west1.run.app` | `RepoTecnico/entornos_globales.md:319` |
| URL alternativa | `https://ggto-web-m33mjctj4a-ew.a.run.app` | `RepoTecnico/entornos_globales.md:319` |
| Acceso | Público (`allUsers` → `roles/run.invoker`) | `RepoTecnico/entornos_globales.md:325` |
| Proyecto previsto a futuro | `ggtov2` (projectNumber `905974355709`) | `RepoTecnico/entornos_globales.md:55` |

El despliegue corresponde a la decisión **D-43** del registro de decisiones: "servicio Cloud Run
`ggto-web` en `ggto-prod-txblvento2`/`europe-west1`, con SA propia `ggto-web-sa`, conectado a `ggtov2`
por el conector de Cloud SQL", con la advertencia explícita de que el acceso público es un *smoke
test* que debe restringirse antes de producción
(`RepoTecnico/estado_proyecto.md:107`).

### Cloud Run ggto-web en ggto-prod-txblvento2/europe-west1

Cloud Run ejecuta el contenedor que contiene tanto la API FastAPI como la SPA React compilada. El
punto de entrada del contenedor es
`uvicorn app.main:app --host 0.0.0.0 --port 8080` (`app/Dockerfile:29`), y la aplicación monta la
SPA al final del enrutador para no tapar la API: `SPAStaticFiles` sirve `app/web/dist` y responde
`index.html` ante rutas del cliente (`app/main.py:91-105`). Es decir, la misma URL sirve
`GET /`, los *deep links* de React Router y todo `/api/v1/*`.

La configuración de ejecución verificada en el servicio incluye:

- Cuenta de servicio de ejecución `ggto-web-sa@ggto-prod-txblvento2.iam.gserviceaccount.com`, con los
  roles `roles/cloudsql.client` y `roles/secretmanager.secretAccessor` sobre los secretos
  `ggtov2-db-password` y `ggto-secret-key` (`RepoTecnico/entornos_globales.md:322`).
- La instancia Cloud SQL montada
  `ggto-prod-txblvento2:europe-west1:ggto-db`
  (`RepoTecnico/entornos_globales.md:323`).
- El código desplegado es `app/` (FastAPI + SQLAlchemy + Argon2id + JWT) y `app/web/`
  (React + Vite + TypeScript) (`RepoTecnico/entornos_globales.md:324`).

### URL y revisión (imagen v109)

La versión vigente de la imagen y el hito funcional son los siguientes:

| Dato | Valor | Referencia |
|---|---|---|
| Imagen vigente | `europe-west1-docker.pkg.dev/ggto-prod-txblvento2/ggto/ggto-web:v111` | Verificado en vivo 27/11/2026 con `gcloud run services describe` |
| Revisión vigente | `ggto-web-00021-7gp` (Última revisión lista; URL `https://ggto-web-depapaeivq-ew.a.run.app`) | Verificado en vivo 27/11/2026 |
| Versión funcional | Asistente en grupo `GGTOv3-PDE`: autorización por `from.id`, dedupe, respuestas sin PII y turnos `TELEGRAM_GRUPO` | `asistente-ggto/DESPLIEGUE.md:132-152` |
| Pruebas del motor | 49/49 `node --test` (5 nuevas de grupo, con rechazo de PII en respuestas y vistas previas) | `asistente-ggto/DESPLIEGUE.md:151-152` |
| Hito documentado anteriormente | `v14` / revisión `ggto-web-00014-zqx` (ciclo 9: ALERTAS, Telegram y MCP; 152/152 pytest) | `RepoTecnico/estado_proyecto.md:159` |

La secuencia histórica de revisiones por ciclo es `ggto-web-00002-rbl` (v2), `00003-6zb` (v3),
`00004-cj9` (v4), `00005-rxm` (v5), `00006-htl` (v6), `00007-vsr` (v7), `00008-vr5` (v8),
`00009-fvc` (v9), `00011-ksr` (v11), `00012-lbl` (v12), `00013-9pf` (v13) y `00014-zqx` (v14)
(`RepoTecnico/estado_proyecto.md:143-159`; `00013-9pf` también en
`RepoTecnico/entornos_globales.md:320-321`). Las imágenes intermedias `v100`/`v106` quedan
registradas como hitos ya retirados en `RepoTecnico/estado_proyecto.md:7,13`.

> La imagen `v108` quedó documentada con el despliegue del grupo
> (`asistente-ggto/DESPLIEGUE.md:139`), pero la última entrega verificada en vivo es `v111`,
> revisión `ggto-web-00021-7gp`, comprobada con `gcloud run services describe ggto-web`.

### SA de ejecucion

La cuenta de servicio de ejecución es la identidad con la que el contenedor accede a Cloud SQL y
a Secret Manager. Además de `ggto-web-sa@ggto-prod-txblvento2.iam.gserviceaccount.com`
(`RepoTecnico/entornos_globales.md:322`), el proyecto mantiene dos cuentas planificadas en el
diseño original de `ggtov2`:

| Cuenta | Rol previsto | Referencia |
|---|---|---|
| `ggtov2-app@ggtov2.iam.gserviceaccount.com` | SA de *runtime* del proyecto GGTOv2 | `RepoTecnico/entornos_globales.md:60` |
| `ggtov2-deploy@ggtov2.iam.gserviceaccount.com` | SA de despliegue | `RepoTecnico/entornos_globales.md:61` |
| `ggto-web-sa@ggto-prod-txblvento2.iam.gserviceaccount.com` | SA de ejecución real del servicio | `RepoTecnico/entornos_globales.md:322` |

`ggtov2-app@ggtov2` conserva un permiso IAM **cruzado** hacia `ggto-prod-txblvento2`:
`roles/cloudsql.client` (`RepoTecnico/entornos_globales.md:77`,
`RepoTecnico/scripts/10_usar_instancia_truekeate.sh:72-88`). Ese permiso se otorgó mediante
`getIamPolicy`/`setIamPolicy` sobre `ggto-prod-txblvento2`, añadiendo el binding con la cuenta de GGTOv2
(`RepoTecnico/scripts/10_usar_instancia_truekeate.sh:84`).

## Cloud SQL

### Base viva en vm-databases (PostgreSQL 16.15)

La base operativa de GGTO es la base `ggtov2` de PostgreSQL 16.15 en la VM `vm-databases`, no la
instancia Cloud SQL `ggto-db`, que queda como respaldo
(`RepoTecnico/estado_proyecto.md:7,13`). Cloud Run la alcanza por TCP al conector VPC
`ggto-connector` (`RepoTecnico/scripts/11_desplegar_ggto_web.sh:7-8,28-32`).

| Dato | Valor | Referencia |
|---|---|---|
| Host / puerto | `10.140.0.2:5432` | `RepoTecnico/estado_proyecto.md:13` |
| Motor | PostgreSQL 16.15 | `RepoTecnico/estado_proyecto.md:13` |
| Base / usuario | `ggtov2` / `ggtov2_app` | `RepoTecnico/estado_proyecto.md:13` |
| Conectividad | Conector VPC `ggto-connector`, SSL desactivado en el tramo | `RepoTecnico/estado_proyecto.md:13` |
| Tablas informadas por `/ready` | 51 | Verificado en vivo 27/11/2026 |
| Cloud SQL `ggto-db` | Instancia de respaldo del proyecto | `RepoTecnico/estado_proyecto.md:7,13` |
| Backups / PITR / protección de borrado | ❌ / ❌ / ❌ | `RepoTecnico/GGTOv2_GCP.md:348` |

El DDL local (`RepoTecnico/db/schema.sql`) reúne 50 sentencias `CREATE TABLE IF NOT EXISTS`
(verificado 27/11/2026; desde `:64` hasta `:1395`). La comprobación histórica de 2026-09 sobre
`ggto-prod-txblvento2:europe-west1:ggto-db` (PostgreSQL 15.18, 35 tablas, `pgcrypto 1.3`,
`pg_trgm 1.6`, RLS en `caso` y `despacho`, 14 triggers `actualizado_en`, 2 índices trigram y las
semillas originales, `RepoTecnico/entornos_globales.md:297-309`) **ya no describe el despliegue
vigente**.

### base ggtov2 y usuario ggtov2_app

| Recurso | Valor | Referencia |
|---|---|---|
| Base de datos | `ggtov2` (charset UTF8) | `RepoTecnico/entornos_globales.md:72`, `RepoTecnico/scripts/10_usar_instancia_truekeate.sh:60` |
| Usuario | `ggtov2_app` (contraseña aleatoria de 32 caracteres, host `%`) | `RepoTecnico/entornos_globales.md:73`, `RepoTecnico/scripts/10_usar_instancia_truekeate.sh:68` |
| Contraseña | Secret Manager `projects/ggto-prod-txblvento2/secrets/ggtov2-db-password` | `RepoTecnico/entornos_globales.md:74` |
| Secreto de conexión | `projects/ggto-prod-txblvento2/secrets/ggtov2-db-connection` | `RepoTecnico/entornos_globales.md:75` |

La base y el usuario se crearon con `RepoTecnico/scripts/10_usar_instancia_truekeate.sh`, que es
idempotente: si la base ya existe no la recrea (`:56-62`) y si el usuario existe **no cambia la
contraseña** (`:64-70`). El script genera la contraseña con `openssl rand -base64 36`, filtra a
alfanuméricos y recorta a 32 caracteres sin imprimirla
(`RepoTecnico/scripts/10_usar_instancia_truekeate.sh:23`), y publica una versión nueva del secreto
en cada ejecución (`:33-35`).

### conexion TCP por el conector VPC

`build_url()` reconoce el socket Unix de Cloud SQL cuando `DB_HOST` empieza por `/` y omite el
puerto (`app/core/db.py:26-29`). Ese modo corresponde al diseño histórico; el despliegue vigente usa
la IP privada de `vm-databases` a través del conector VPC `ggto-connector`
(`RepoTecnico/estado_proyecto.md:13`; `RepoTecnico/scripts/11_desplegar_ggto_web.sh:7-8,28-32`):

```dotenv
DB_HOST=10.140.0.2
DB_PORT=5432
DB_NAME=ggtov2
DB_USER=ggtov2_app
DB_SSLMODE=disable
DB_PASSWORD=<Secret Manager: ggto-prod-txblvento2/ggtov2-db-password>
```

El script de despliegue fija `VPC_CONNECTOR=ggto-connector` y mantiene `ggto-db` como instancia de
respaldo (`RepoTecnico/scripts/11_desplegar_ggto_web.sh:28-32`). La explicación anterior sobre
`--add-cloudsql-instances` (`RepoTecnico/entornos_globales.md:382-384`) es histórica: el conector VPC
evita abrir redes públicas y la SA `ggto-web-sa` conserva `roles/cloudsql.client`.

> El script planificado `07_cloudrun_web.sh` **no** incluye `--add-cloudsql-instances` ni el
> `DB_HOST` del socket; su cuerpo declara
> `DB_HOST=/cloudsql/ggto-prod-txblvento2:europe-west1:ggtov2-pg`
> (`RepoTecnico/scripts/07_cloudrun_web.sh:19`), apuntando a la instancia **planificada** de `ggtov2`.
> El despliegue operativo lo hace `RepoTecnico/scripts/11_desplegar_ggto_web.sh`, con `gcloud builds
> submit` y `gcloud run deploy` (`:77-78,126,129`) y `TAG` por defecto `v106` (`:26`); la imagen
> vigente es `v111`, con revisión `ggto-web-00021-7gp` (verificado en vivo 02/12/2026); el `TAG`
> exacto empleado en el despliegue de `v108` (documentado en `asistente-ggto/DESPLIEGUE.md:139`)
> es **pendiente de confirmar**.

### SSL y roles endurecidos (entornos_globales.md:83-106)

El endurecimiento del rol `ggtov2_app` se aplicó el 2026-09-25 y está verificado
(`RepoTecnico/entornos_globales.md:85-98`):

| Cambio | Estado | Evidencia |
|---|---|---|
| `CREATEROLE` revocado | ✅ | `rolcreaterole = false` |
| `CREATEDB` revocado | ✅ | `rolcreatedb = false` |
| `NOINHERIT` aplicado (neutraliza `cloudsqlsuperuser`) | ✅ | `rolinherit = false` |
| Membresía `cloudsqlsuperuser` revocada | ⚠️ No posible vía SQL | Cloud SQL no otorga `ADMIN OPTION`; la pertenencia persiste pero no se hereda |
| `CONNECT/TEMPORARY/CREATE` de `PUBLIC` revocados en `truekeate`, `postgres` y `template1` | ✅ | `ggtov2_app → truekeate`: `permission denied for database` |
| `CONNECT` re-otorgado a `app` y `postgres` | ✅ | TrueKeate sigue operando (39 tablas) |
| `CONNECT` + `CREATE` en la base `ggtov2` y el esquema `public` | ✅ | DDL de prueba correcto |
| `truekeate-app-sa` sin acceso a los secretos de GGTO | ✅ | Solo `ggtov2-app@ggtov2` en el IAM de ambos secretos |

El estado original (antes del endurecimiento) estaba documentado con `createrole=True`,
`createdb=True`, `cloudsqlsuperuser=True` y `CREATE_on_public=True`
(`RepoTecnico/GGTOv2_GCP.md:364-366`), confirmando que la corrección fue efectiva.

Sobre el SSL: la instancia permanece con `sslMode: ALLOW_UNENCRYPTED_AND_ENCRYPTED`
(`RepoTecnico/GGTOv2_GCP.md:347`) porque cambiarla a `ENCRYPTED_ONLY` afecta a la aplicación
TrueKeate que la comparte; la recomendación documentada es fijar `ENCRYPTED_ONLY`, dado que el
conector de Cloud SQL siempre cifra y la app coexistente no debería romperse, pero **no se cambió
sin autorización** por tratarse de una instancia en uso
(`RepoTecnico/GGTOv2_GCP.md:387-389`).

## Imagen de contenedor

### multi-etapa Node+Python

La imagen se construye con `app/Dockerfile` y contexto de build en el directorio `app/`
(`app/Dockerfile:2`). Es una construcción de dos etapas:

| Etapa | Base | Acciones | Referencia |
|---|---|---|---|
| 1 — `web` | `node:20-slim` | `npm ci` con `web/package*.json` y `npm run build` | `app/Dockerfile:6-11` |
| 2 — *runtime* | `python:3.12-slim` | Instala `requirements.txt` y copia el código | `app/Dockerfile:13-25` |

La segunda etapa fija `PYTHONDONTWRITEBYTECODE=1`, `PYTHONUNBUFFERED=1` y `PORT=8080`
(`app/Dockerfile:15-17`), instala las dependencias sin caché (`app/Dockerfile:21-22`), copia el
código a `/srv/app` (`:24`) y superpone el resultado de la etapa Node en
`/srv/app/web/dist` (`:25`). El `CMD` final es el arranque de Uvicorn en el puerto 8080
(`app/Dockerfile:29`). El contexto de build usa `app/.dockerignore`.

Esta arquitectura multi-etapa es la que se verificó en el despliegue del Ciclo 2: "build
multi-etapa Node+Python" (`RepoTecnico/estado_proyecto.md:109`). El requisito **RNF-25** exige
precisamente "imagen Docker reproducible" y configuración solo por variables de entorno
(`RepoTecnico/requerimientos.md:204`).

### Artifact Registry ggto

Las imágenes se publican en el repositorio:

```
europe-west1-docker.pkg.dev/ggto-prod-txblvento2/ggto/ggto-web:v111
```

(`asistente-ggto/DESPLIEGUE.md:139`; `RepoTecnico/plan_desarrollo_telegram_grupo_v2.md:8`). El nombre de imagen sigue el patrón
`<región>-docker.pkg.dev/<proyecto>/<repositorio>/<servicio>:<tag>`; en el diseño original de
`ggtov2` el repositorio sería `europe-west1-docker.pkg.dev/ggtov2/ggtov2-web`
(`RepoTecnico/entornos_globales.md:63`) y el script de despliegue usa por defecto
`$REGION-docker.pkg.dev/$PROJECT_ID/ggtov2-web/app:latest`
(`RepoTecnico/scripts/07_cloudrun_web.sh:7`). El repositorio realmente empleado es
`ggto` en la región `europe-west1`, coherente con la ubicación de la instancia
Cloud SQL.

> No hay un `cloudbuild.yaml` en el repositorio: el script operativo
> `RepoTecnico/scripts/11_desplegar_ggto_web.sh` construye con `gcloud builds submit "$RAIZ/app"`
> y despliega con `gcloud run deploy` (`:77-78,126,129`), usando `TAG` (por defecto `v106`, `:26`).
> La máquina de desarrollo no tiene `docker` instalado (`RepoTecnico/entornos_globales.md:25`), pero
> **Cloud Build sí funciona** en `ggto-prod-txblvento2`: la imagen `v111` se publicó el 02/12/2026 con
> `gcloud builds submit .\app --project ggto-prod-txblvento2 --tag <repo>/ggto-web:v111` (build
> `3af178e7-ac32-4a0f-8a04-920c111a605d`) y se activó con `gcloud run services update ggto-web
> --image <repo>/ggto-web:v111`, que conserva la configuración del servicio.

## Conexion de la aplicacion

### socket vs proxy local 127.0.0.1:5433

GGTO se conecta a PostgreSQL de dos maneras según el entorno, y ambas convergen en el mismo
`build_url()`:

| Entorno | `DB_HOST` | `DB_PORT` | `DB_SSLMODE` | Referencia |
|---|---|---|---|---|
| Cloud Run (producción) | `10.140.0.2` (conector `ggto-connector`) | `5432` | `disable` | `RepoTecnico/estado_proyecto.md:13` |
| Desarrollo / E2E local | `127.0.0.1` (proxy) | `5433` | `disable` | `RepoTecnico/pruebas/run_e2e.sh:17-20` |

El proxy local se levanta con:

```bash
nohup /home/dsh/tools/cloud-sql-proxy \
  --project ggto-prod-txblvento2 --address 127.0.0.1 --port 5433 \
  ggto-prod-txblvento2:europe-west1:ggto-db &
```

(`RepoTecnico/entornos_globales.md:224-226`). El puerto `5433` evita el choque con un PostgreSQL
local en `5432`. La conectividad desde la máquina de desarrollo también admite conexión directa
por IP pública `34.39.180.101:5432` con SSL y la red autorizada `35.232.138.181/32`
(`RepoTecnico/entornos_globales.md:296`).

### app/core/db.py:26-36

La lógica de conexión es la siguiente: si el host empieza por `/` se emite la URL sin puerto y se
añade el parámetro `host=` (`app/core/db.py:26-29`); en caso contrario se construye una URL TCP
con `host:puerto` y se añade `sslmode` (`app/core/db.py:30-32`); finalmente, si `DB_SCHEMA` tiene
valor se agrega `options=-csearch_path=<esquema>,public` (`app/core/db.py:33-35`). El motor se
crea con `pool_pre_ping=True`, `pool_size=5` y `max_overflow=5` (`app/core/db.py:39`), de modo que
las conexiones muertas se detectan antes de usarse —importante en Cloud Run, donde la instancia
puede reciclarse. La sesión por petición se entrega con `get_db()` y se cierra siempre
(`app/core/db.py:43-49`).

> `DB_PASSWORD` no aparece en el bloque de variables de Cloud Run de este manual por política de
> secretos; se inyecta desde Secret Manager y su nombre (`ggtov2-db-password`) sí está
> documentado.

## Asistente `asistente-ggto` en vm-preview

El asistente es una aplicación Node desplegada por separado de la API, en la VM `vm-preview`
(`100.113.94.52:3004`), con `docker compose up -d --build` y un contenedor `asistente-ggto`
(`asistente-ggto/docker-compose.yml:10-13,38`; `asistente-ggto/DESPLIEGUE.md:3-5,59-64`). El
*runtime* declarado es Node.js 22 (DEC-TG-17, `RepoTecnico/estado_proyecto.md:9`).

| Dato | Valor | Referencia |
|---|---|---|
| URL de la API que consume | `https://ggto-web-depapaeivq-ew.a.run.app` (producción vigente) | `asistente-ggto/docker-compose.yml:23` |
| Usuario de servicio | `GGTOAST001`, rol SUPERVISOR/ADMIN, central 2324X | `asistente-ggto/DESPLIEGUE.md:13-14`; `asistente-ggto/docker-compose.yml:24-25` |
| Secretos | `/etc/secure/asistente-ggto.env` (0400) y *docker secrets*: `ggto-telegram-bot-token`, `ggto-telegram-webhook-secret`, `openrouter-key-2`, `opcode-gateway-api-key` | `asistente-ggto/DESPLIEGUE.md:3-7,33-56`; `asistente-ggto/docker-compose.yml:2,14-36` |
| Webhook | `https://vm-preview.tailb951ba.ts.net/telegram` (Tailscale Funnel solo en `/telegram`) | `asistente-ggto/DESPLIEGUE.md:66-95` |
| Estado del webhook (27/11/2026) | Recreado con token y `secret_token` vigentes; `getWebhookInfo` con `last_error=null` y `pending_update_count=0`; 403 sin cabecera, 200 con cabecera válida | `asistente-ggto/DESPLIEGUE.md:109-130` |
| Bot y grupo | `@GGTOv2Testbot` (`9052843256`); grupo `GGTOv3-PDE` (`-5561202916`) | `asistente-ggto/DESPLIEGUE.md:87,132-145` |
| Pruebas | 49/49 `node --test` (5 nuevas de grupo) | `asistente-ggto/DESPLIEGUE.md:151-152`; `RepoTecnico/plan_desarrollo_telegram_grupo_v2.md:7-11` |

La rama de grupo usa autorización por `from.id` contra `asistente_grupo_miembro`, dedupe por
`update_id`, plantillas de solo referencias (sin nombre, teléfono ni dirección) y `/confirmar
<id_pending>` (`asistente-ggto/server.js:383-401,442-496,499-544`; `app/api/routes_asistente.py:192-227`).
El alta real verificada es `telegram_user_id=8589760242` → P00 `155541` (SUPERVISOR) en el grupo 1
(`asistente-ggto/DESPLIEGUE.md:145-152`). Los pendientes de `/confirmar` siguen **en memoria** del
proceso (TTL 10 min) y faltan las alertas al grupo y la integración web (F3-TG-4 parcial,
F3-TG-5/6 pendientes, `asistente-ggto/DESPLIEGUE.md:154-156`;
`RepoTecnico/plan_desarrollo_telegram_grupo_v2.md:60-96`).

## Despliegue a ggto-web

El despliegue real se ejecuta con pasos equivalentes a los que describe
`RepoTecnico/scripts/07_cloudrun_web.sh`. Ese script escribe el cuerpo JSON del servicio y lo crea
o reemplaza mediante la API regional de Cloud Run
(`RepoTecnico/scripts/07_cloudrun_web.sh:10-29`), usando el ayudante `api()` de
`RepoTecnico/scripts/lib_gcp.sh:38-45`, que obtiene un token por `$GOOGLE_ACCESS_TOKEN`, `gcloud`,
credenciales de usuario o el servidor de metadatos
(`RepoTecnico/scripts/lib_gcp.sh:5-35`).

Los elementos del despliegue que el script fija son:

| Elemento | Valor | Referencia |
|---|---|---|
| Servicio | `ggtov2-web` (variable `SERVICE`) | `RepoTecnico/scripts/07_cloudrun_web.sh:6` |
| Imagen | `$IMAGE` o `$REGION-docker.pkg.dev/$PROJECT_ID/ggtov2-web/app:latest` | `RepoTecnico/scripts/07_cloudrun_web.sh:7` |
| Puerto del contenedor | `8080` | `RepoTecnico/scripts/07_cloudrun_web.sh:15` |
| Variables de entorno | `DB_USER`, `DB_NAME`, `DB_HOST`, `SECRET_KEY` | `RepoTecnico/scripts/07_cloudrun_web.sh:16-21` |
| Recursos | CPU `1`, memoria `512Mi` | `RepoTecnico/scripts/07_cloudrun_web.sh:22` |
| Escalado | mínimo `0`, máximo `10` | `RepoTecnico/scripts/07_cloudrun_web.sh:24` |
| Tiempo de espera | `300s` | `RepoTecnico/scripts/07_cloudrun_web.sh:25` |
| Acceso | `roles/run.invoker` para `allUsers` | `RepoTecnico/scripts/07_cloudrun_web.sh:31-34` |

`SECRET_KEY` no se escribe en claro: se inyecta por referencia al secreto
`ggtov2-app-secret-key` con versión `latest` (`RepoTecnico/scripts/07_cloudrun_web.sh:20`). El
nombre del secreto efectivamente usado por el servicio desplegado es `ggto-secret-key`
(`RepoTecnico/entornos_globales.md:322`).

### Pasos operativos

Los pasos siguientes reflejan el patrón del script y la configuración verificada del servicio
real. El servicio desplegado se llama **`ggto-web`** en **`ggto-prod-txblvento2`**; los marcadores entre
ángulos deben sustituirse por valores reales sin escribir secretos en la línea de comandos.

1. **Autenticarse y fijar el proyecto destino.**

   ```bash
   gcloud auth login
   gcloud config set project ggto-prod-txblvento2
   gcloud config set run/region europe-west1
   ```

   El script equivalente obtiene el token con el ayudante `gcp_token()`
   (`RepoTecnico/scripts/lib_gcp.sh:5-35`).

2. **Construir y publicar la imagen** en Artifact Registry
   (`europe-west1-docker.pkg.dev/ggto-prod-txblvento2/ggto/ggto-web:<tag>`),
   siguiendo la construcción multi-etapa de `app/Dockerfile:6-25`.

3. **Crear o actualizar el servicio** montando Cloud SQL y declarando los secretos. La forma
   canónica en `gcloud` es:

   ```bash
   gcloud run deploy ggto-web \
     --project ggto-prod-txblvento2 \
     --region europe-west1 \
     --image europe-west1-docker.pkg.dev/ggto-prod-txblvento2/ggto/ggto-web:<tag> \
     --port 8080 \
     --cpu 1 --memory 512Mi \
     --min-instances 0 --max-instances 10 \
     --timeout 300 \
     --add-cloudsql-instances ggto-prod-txblvento2:europe-west1:ggto-db \
     --set-env-vars DB_HOST=/cloudsql/ggto-prod-txblvento2:europe-west1:ggto-db,DB_PORT=5432,DB_NAME=ggtov2,DB_USER=ggtov2_app,DB_SSLMODE=require \
     --set-secrets SECRET_KEY=ggto-secret-key:latest,DB_PASSWORD=ggtov2-db-password:latest \
     --service-account ggto-web-sa@ggto-prod-txblvento2.iam.gserviceaccount.com
   ```

   Las variables y recursos de este comando reproducen `RepoTecnico/scripts/07_cloudrun_web.sh:15-25`
   (puerto, CPU, memoria, escalado, tiempo de espera) y el montaje del socket documentado en
   `RepoTecnico/entornos_globales.md:371-384`. El `--add-cloudsql-instances` con la instancia
   compartida es el paso que **no** está en el script del repositorio y que debe ejecutarse de
   forma explícita (ver la observación de la sección *socket /cloudsql/...*).

4. **Permitir la invocación.** El script publica el servicio con `allUsers`
   (`RepoTecnico/scripts/07_cloudrun_web.sh:31-34`). Esto es un *smoke test* y **debe
   restringirse antes de producción** (`RepoTecnico/estado_proyecto.md:107`); la alternativa
   recomendada es IAP o invocación autenticada (`RepoTecnico/entornos_globales.md:356-358`).

5. **Verificar** la revisión, la URL y los endpoints de salud (ver la sección *Verificación*).

### Alternativa por API REST

El script del repositorio no usa `gcloud run deploy`, sino la API v2 directamente: construye el
cuerpo JSON con `python3` (`RepoTecnico/scripts/07_cloudrun_web.sh:10-27`) y hace
`POST https://run.googleapis.com/v2/projects/$PROJECT_ID/locations/$REGION/services?serviceId=$SERVICE`
(`RepoTecnico/scripts/07_cloudrun_web.sh:28-29`). El IAM se fija después con
`services/$SERVICE:setIamPolicy` (`RepoTecnico/scripts/07_cloudrun_web.sh:32-34`). Una ventaja de
esta vía es que el cuerpo JSON admite el bloque `vpcAccess` con la red `ggtov2-vpc` y la subred
`ggtov2-subnet` (`RepoTecnico/scripts/07_cloudrun_web.sh:23`), pensado para la salida VPC directa
del diseño original.

## Bloqueo de ggtov2 y plan de migracion (entornos_globales.md:360-369)

El proyecto `ggtov2` no puede alojar todavía el servicio. El estado del bloqueo es
(`RepoTecnico/entornos_globales.md:360-366`):

| Requisito | Estado |
|---|---|
| Facturación en `ggtov2` | ❌ `billingEnabled: false` (cupo de 5 proyectos agotado) |
| APIs de despliegue en `ggtov2` | ❌ `run`, `artifactregistry`, `cloudbuild` y `secretmanager` no habilitables sin facturación |
| Cloud Run / Artifact Registry en `ggtov2` | ❌ No existen |

El plan de migración, cuando se desbloquee la facturación, es
(`RepoTecnico/entornos_globales.md:368-369`):

1. Ejecutar `RepoTecnico/scripts/07_cloudrun_web.sh` para crear el servicio en `ggtov2` con su
   propia imagen en `europe-west1-docker.pkg.dev/ggtov2/ggtov2-web`
   (`RepoTecnico/entornos_globales.md:63`, `RepoTecnico/scripts/07_cloudrun_web.sh:7`).
2. Crear y migrar a un Cloud SQL propio `ggtov2-pg` (PostgreSQL 16) con `TIER` `db-custom-2-7680`,
   `HA=REGIONAL`, SSL `ENCRYPTED_ONLY`, backups y PITR
   (`RepoTecnico/entornos_globales.md:65,369`; `RepoTecnico/scripts/06_cloudsql_postgres.sh:1-66`).
3. Migrar los datos de `ggtov2` (instancia compartida) al Cloud SQL propio y reapuntar
   `DB_HOST` al nuevo socket.

La migración cierra el riesgo aceptado **D-26** y cumple **RNF-16** (backup, RPO ≤ 24 h,
RTO ≤ 4 h) y **RNF-17** (disponibilidad ≥ 99 %) (`RepoTecnico/requerimientos.md:195-196`,
`RepoTecnico/estado_proyecto.md:90`). Hay un requisito previo de negocio: **liberar cupo o
solicitar aumento de cuota** para habilitar `compute`, `run`, `secretmanager`, `cloudkms`,
`storage`, `artifactregistry` y Cloud SQL propio
(`RepoTecnico/entornos_globales.md:277-278`).

> El plan de corte (ventana, herramienta de volcado/restauración y validación de integridad) es
> **pendiente de confirmar**. La máquina de desarrollo no tiene `psql` ni `docker`
> (`RepoTecnico/entornos_globales.md:25`), por lo que la ejecución del traslado requiere
> habilitar herramientas adicionales.

## Riesgos

### D-26 sin backups/PITR

El riesgo **D-26** está registrado y aceptado formalmente: no se modifican backups, PITR ni SSL de
`vm-databases` por ser una instancia compartida de TrueKeate. El dueño es la Dirección del
proyecto, la fecha de registro es 2026-09-25 y el cierre previsto es migrar a `ggtov2-pg` con
backups, PITR y SSL al desbloquear la facturación. Incluye la instrucción explícita de **no cargar
datos reales hasta entonces** (`RepoTecnico/estado_proyecto.md:90`).

El estado técnico que sustenta el riesgo es: backups ❌, PITR ❌, protección de borrado ❌ y SSL no
obligatorio (`RepoTecnico/GGTOv2_GCP.md:347-348`). Los requisitos **RNF-16** y **RNF-17** definen
el objetivo a cumplir, y el documento de requerimientos advierte que la base provisional "**no**
cumple RNF-16/SSL" (`RepoTecnico/requerimientos.md:195-196,206`).

**Consecuencia operativa:** ante una pérdida o corrupción de la base `ggtov2`, no existe
restauración a un punto en el tiempo. Cualquier dato de producción cargado en esta instancia
queda sin respaldo.

### servicio publico con PII real (debe restringirse)

El servicio `ggto-web` es accesible por `allUsers` (`RepoTecnico/entornos_globales.md:325`) y
contiene **PII de suscriptores**: 42 casos reales cargados desde
`detalle_averias_gpon 15_09_2026.csv` por el Super Usuario
(`RepoTecnico/estado_proyecto.md:121`). La propia documentación advierte que "conviene restringir
el acceso y evaluar el traslado a una instancia con respaldo (RNF-16) antes de seguir cargando
información" (`RepoTecnico/entornos_globales.md:351-354`).

Este riesgo figura como pendiente externo de primer orden en el estado del proyecto: "Restringir
el acceso público (ya hay PII real)" (`RepoTecnico/estado_proyecto.md:13,134`). La mitigación
recomendada es IAP o invocación autenticada
(`RepoTecnico/entornos_globales.md:356-358`). Adicionalmente, `CORS_ORIGINS` por defecto es `*`
(`app/core/config.py:38`), lo que refuerza la necesidad de endurecer el acceso.

### roles de BD (NOINHERIT, riesgo residual)

El rol `ggtov2_app` conserva la membresía `cloudsqlsuperuser` porque Cloud SQL no otorga
`ADMIN OPTION` y no es posible revocarla por SQL. Con `NOINHERIT` la pertenencia **no se hereda**,
pero un `SET ROLE cloudsqlsuperuser` explícito podría recuperar privilegios. La corrección
definitiva exige **recrear el rol**, algo inviable con los privilegios actuales: `DROP ROLE` exige
ser miembro o superusuario, y el usuario `postgres` no es `rolsuper`. La decisión adoptada fue
aceptar el residual con `NOINHERIT` y documentarlo
(`RepoTecnico/entornos_globales.md:98`, `RepoTecnico/estado_proyecto.md:89`).

El estado verificado del rol es: `CREATEROLE` revocado, `CREATEDB` revocado, `NOINHERIT` aplicado
y sin acceso a las bases `truekeate`, `postgres` y `template1`
(`RepoTecnico/entornos_globales.md:87-96`).

## Verificacion

La verificación de un despliegue se apoya en tres endpoints de diagnóstico más el de metadatos.
Todos están definidos en `app/api/routes_health.py`:

| Endpoint | Tipo | Autenticación | Línea |
|---|---|---|---|
| `GET /health` | Liveness — no toca la base | Público | `app/api/routes_health.py:28-31` |
| `GET /ready` | Readiness — consulta la base | Público | `app/api/routes_health.py:34-57` |
| `GET /api/v1/info` | Metadatos del servicio | Público | `app/api/routes_health.py:17-25` |
| `GET /api/v1/resumen` | Conteos del esquema | Requiere token | `app/api/routes_health.py:60-80` |

`/health` devuelve `{"status":"ok"}` sin acceso a datos (`app/api/routes_health.py:29-31`).
`/ready` ejecuta una consulta que devuelve versión de PostgreSQL, base actual, usuario y número de
tablas de `public`; si falla, responde **503** con el tipo de excepción
(`app/api/routes_health.py:38-57`). `/api/v1/info` devuelve `servicio`, `version`, `entorno` y la
ruta de `documentacion` (`app/api/routes_health.py:19-25`). `/api/v1/resumen` cuenta tablas,
centrales, roles, cuadrillas, causas y parámetros, y también responde 503 si la base no está
disponible (`app/api/routes_health.py:60-80`).

Comandos de verificación posteriores a un despliegue:

```bash
# Revisión y URL del servicio
gcloud run services describe ggto-web \
  --project ggto-prod-txblvento2 --region europe-west1 \
  --format='value(status.latestReadyRevisionName,status.url)'

# Salud (públicos)
curl -sf https://ggto-web-695669822281.europe-west1.run.app/health
curl -sf https://ggto-web-695669822281.europe-west1.run.app/ready
curl -sf https://ggto-web-695669822281.europe-west1.run.app/api/v1/info

# Asistente en vm-preview (health del contenedor; el Funnel expone solo /telegram)
curl -sf http://100.113.94.52:3004/health
```

Respuestas de producción (valor vigente verificado en vivo 02/12/2026; detalle histórico en
`RepoTecnico/entornos_globales.md:327-345`):

| Endpoint | Respuesta |
|---|---|
| `GET /` | SPA React (`index.html` + `/assets/*`); *deep links* vía `SPAStaticFiles` |
| `GET /api/v1/info` | `{"servicio":"GGTO API","version":"0.2.0","entorno":"production",...}` (documentado; `APP_VERSION` real pendiente de confirmar) |
| `GET /health` | `{"status":"ok"}` |
| `GET /ready` | Base `ggtov2`, PostgreSQL **16.15**, **51 tablas** (verificado 27/11/2026; la respuesta documentada con `"tablas":35` y `PostgreSQL 15.18` en `entornos_globales.md:334` es histórica) |
| `GET /api/v1/resumen` | 🔒 requiere token |
| `GET /apk/apk.json` | APK **`1.15.26+51`**, **25 346 466 bytes**, SHA-256 `06a15dd2045b52d642446b313a8cdc8ba49d3a6a8d4fd5b35e5258a23188e0eb` (`app/web/public/apk/apk.json:5-9`; verificado en el servicio desplegado 27/11/2026) |

> Discrepancia entre documentos: la respuesta de `/api/v1/info` consignada en
> `RepoTecnico/entornos_globales.md:332` muestra `"version":"0.2.0"`, mientras que `APP_VERSION` por defecto
> en el código es `0.9.0` (`app/core/config.py:14`) y el informe de Fase 4 evalúa `app/` como
> v0.9.0 (`RepoTecnico/pruebas/informe_fase4.md:6`). El valor real en la revisión desplegada está
> **pendiente de confirmar**, leyendo el endpoint o la variable `APP_VERSION` del servicio.

Comprobaciones adicionales recomendadas tras cualquier despliegue:

#### Lista de comprobacion posterior al despliegue

1. **Logs sin errores de autenticación** contra Cloud SQL: la aplicación registra cada petición
   con `request_id`, método, ruta, código y duración vía `ObservabilidadMiddleware`
   (`app/main.py:49-65`), y el formato de logging incluye marca de tiempo, nivel y nombre del
   logger (`app/main.py:32-34`).
2. **Estado de los datos**: que `/ready` reporte **51 tablas** y PostgreSQL **16.15**, coherentes
   con el esquema desplegado (verificado en vivo 02/12/2026; el valor documentado `tablas: 35` /
   `15.18` en `RepoTecnico/entornos_globales.md:334` es histórico).
3. **Prueba de escritura**: un alta manual de caso debe generar `REF-<CENTRAL>-<NNNNNN>` mediante
   la función `generar_id_averia_ref`
   (`RepoTecnico/entornos_globales.md:309`).
4. **Revisión de estado** con `gcloud run revisions list` para confirmar que la nueva revisión
   recibe el 100 % del tráfico, procedimiento empleado al rotar la contraseña de TrueKeate
   (`RepoTecnico/entornos_globales.md:104`).

Finalmente, el `ready` público no expone secretos, pero **sí revela** el nombre de la base, el
usuario y la versión del motor (`app/api/routes_health.py:49-55`). En un servicio con PII y acceso
abierto, esa exposición es un argumento adicional para restringir el invocador y evaluar la
restricción de `/ready` en producción; el endurecimiento concreto está **pendiente de confirmar**.
