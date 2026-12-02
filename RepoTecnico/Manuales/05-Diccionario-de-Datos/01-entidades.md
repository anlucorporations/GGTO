# Diccionario de Datos — Entidades de la base GGTO
> **DESPLIEGUE VIGENTE (verificado 27/11/2026):** Cloud Run `ggto-web` en `ggto-prod-txblvento2` (europe-west1), <https://ggto-web-695669822281.europe-west1.run.app>, imagen `ggto-web:v111`; BD `ggtov2` en PostgreSQL 16.15 de `vm-databases` (10.140.0.2:5432) vía conector VPC `ggto-connector`; Cloud SQL `ggto-db` = respaldo. 5 jobs de Scheduler `ENABLED`. El inventario histórico se conserva más abajo y se amplía con las 4 tablas de F3-TG-1 (sección «Asistente (v2 — grupo de Telegram)»). **Salvo esa sección, el resto de este archivo es histórico/previsto y no describe el despliegue actual.**

| Dato | Valor |
|---|---|
| Proyecto | **GGTO** — Sistema de administración de reportes de avería y construcción de puntos ópticos |
| Cliente | CANTV C.A. — Central Francisco Salias (Área 4) |
| Motor | PostgreSQL 15 (instancia compartida `ggto-prod-txblvento2:europe-west1:ggto-db`) |
| Base | `ggtov2` · usuario de aplicación `ggtov2_app` |
| DDL de referencia | `RepoTecnico/db/schema.sql` (**41 tablas del baseline documentado + 4 tablas de F3-TG-1**: `asistente_grupo`, `asistente_grupo_miembro`, `asistente_pending_confirm`, `asistente_evento_tipo` — `RepoTecnico/db/schema.sql:1346,1359,1371,1395`) |
| Mapeo ORM | `app/models/*.py` (SQLAlchemy 2.x declarativo) |
| Diccionario de origen | `RepoTecnico/diccionario_datos.md` (Borrador v0.2, «sujeto a validación») |
| Esquema de pruebas | `DB_SCHEMA` añade `options=-csearch_path=<esquema>,public` (`app/core/db.py:33-36`) |

> Este manual describe el DDL local y los modelos ORM inspeccionados el 2026-10-12. La instancia
> desplegada está activa, pero su esquema no se consultó en esta auditoría. Cuando el diccionario de origen (`diccionario_datos.md`)
> y el DDL difieren, la divergencia se señala de forma explícita en la sección
> **Fuentes → Divergencias detectadas**. Lo no verificable se marca como
> «pendiente de confirmar».

## Visión general

### Las 41 tablas del baseline y las 4 tablas nuevas de F3-TG-1

El baseline documentado contiene **41 sentencias `CREATE TABLE`** (conteo
directo sobre `RepoTecnico/db/schema.sql`, revisado en el cierre de
**D-89…D-94**). F3-TG-1 añade cuatro tablas al final del DDL
(`RepoTecnico/db/schema.sql:1343-1403`), con lo que el inventario de este
diccionario pasa a **45**. El DDL vigente incluye además tablas de ciclos
posteriores no detalladas en este inventario (`estado_transicion`,
`falla_masiva_caso`, `despacho_metrica_diaria`, `asistente_sesion` y
`asistente_remitente` — `RepoTecnico/db/schema.sql:102,1139,1211,1310,1328`).
Las tablas documentadas se agrupan en ocho dominios funcionales.

| Dominio | Tablas | Nº |
|---|---|---|
| Seguridad y acceso | `rol`, `usuario`, `dispositivo_seguridad`, `auditoria` | 4 |
| Configuración | `central`, `sector`, `sector_direccion`, `tecnico`, `flota`, `herramienta`, `cuadrilla`, `cuadrilla_tecnico`, `cuadrilla_herramienta`, `causa`, `catalogo_metodo`, `configuracion` | 12 |
| Operación | `ingesta_lote`, **`identificador_pago`**, `caso`, `caso_estado_hist`, `actividad`, `evidencia`, `incidente`, `sincronizacion` | 8 |
| Especiales | `solicitante`, `caso_especial`, `seguimiento`, `cita` | 4 |
| Despacho | `despacho`, `despacho_caso`, `cuadrilla_sector_dia`, `falla_masiva` | 4 |
| Insumos (v2) | `insumo`, `orden_material`, `orden_material_detalle`, `inventario_movimiento` | 4 |
| Notificaciones | `notificacion` | 1 |
| Mensajería y sincronización | `sync_log`, `sync_check`, `mensaje`, `mensaje_destino` | 4 |
| Asistente (v2, F3-TG-1) | `asistente_grupo`, `asistente_grupo_miembro`, `asistente_pending_confirm`, `asistente_evento_tipo` | 4 |
| **Total documentado** | | **45** (41 + 4) |

> **Cambios de F3-TG-1 en el esquema.** Las cuatro tablas de asistente en grupo
> se crean con `CREATE TABLE IF NOT EXISTS` y se siembran de forma idempotente
> (`RepoTecnico/db/schema.sql:1346-1408`; migración
> `scripts/migrar_tg_grupo.py:40-106`). La migración es **simulación por
> defecto**, escribe solo con `--aplicar` (y confirmación o `--si`), en una sola
> transacción, y deja constancia en
> `RepoTecnico/BaseOperaciones/migracion_tg_grupo.log`
> (`scripts/migrar_tg_grupo.py:15-26,123-179`). Se documentan en la sección
> **Entidades por dominio → Asistente (v2 — grupo de Telegram)**.

> **Cambios de D-89…D-94 en el esquema.** `identificador_pago` es la tabla nueva
> del incremento D-89 (`RepoTecnico/db/schema.sql:292-304`); `caso` suma
> `id_pago` (`:324-325`) y el enumerado de `tipo_caso` incorpora `REFERIDO`
> (`:315-316`). Las cuatro tablas de **Mensajería y sincronización** provienen de
> D-73/D-81 y se documentan en
> [`10-sincronizacion-mensajeria-panel.md`](../03-Implementacion/10-sincronizacion-mensajeria-panel.md);
> quedan **pendientes de confirmar** en este diccionario sus columnas una a una.

Tablas de catálogo sembradas con datos iniciales idempotentes:
`rol` (4 filas: SUPER, ADMIN, SUPERVISOR, TECNICO). COORDINADOR aparece en código
V2, pero no en el seed ni en una migración local; su presencia en producción no se
verificó. También se siembran `catalogo_metodo` (10 filas),
`central` (1 fila: `2324X` FRANCISCO SALIAS), `cuadrilla` (1 fila: `C-00`) y
`configuracion` (32 parámetros, entre ellos `pago.serie_regex`,
`pago.reincidencia_dias` y `referido.reclasificar_en_proximo_cambio`) —
`RepoTecnico/db/schema.sql:868-947`.
El catálogo `causa` **no** se puebla desde el CSV: es administrable y su
mantenimiento corresponde al administrador de catálogos (`RepoTecnico/diccionario_datos.md:499-501`).

### Convenciones de nombres y tipos

Convenciones observadas en el DDL (`RepoTecnico/db/schema.sql:64-669`):

| Convención | Regla | Ejemplo |
|---|---|---|
| Nombre de tabla | singular, `snake_case`, sin prefijos | `caso`, `sector_direccion` |
| Clave primaria | `id_<entidad>` | `id_caso`, `id_sector` |
| Clave foránea | `id_<entidad_referenciada>` | `id_central`, `id_cuadrilla` |
| Marcas de tiempo | sufijo `_en` o nombre explícito | `creado_en`, `asignada_en`, `fecha_hora` |
| Banderas | `boolean` con nombre afirmativo | `activo`, `activa`, `bloqueado`, `es_supervisor` |
| Constantes de dominio | `varchar(20)` con `CHECK` enumerado, no `ENUM` | `estado_actual`, `tipo_caso` |
| JSON | `jsonb` con `DEFAULT '{}'` o `'[]'` | `rol.permisos`, `caso.ayudantes` |

Correspondencia de tipos entre el DDL, el ORM SQLAlchemy y la notación Mermaid
de `RepoTecnico/modelo_er.md:15-26`:

| PostgreSQL (DDL) | SQLAlchemy (`app/models/`) | Mermaid (`modelo_er.md`) |
|---|---|---|
| `serial` | `Integer, primary_key=True` | `serial` |
| `bigserial` | `BigInteger, primary_key=True` | `bigserial` |
| `varchar(n)` | `String(n)` | `varchar` |
| `text` | `Text` | (omitido) |
| `timestamptz` | `DateTime(timezone=True)` | `timestamp` |
| `boolean` | `Boolean` | `bool` |
| `jsonb` | `JSONB` (dialecto PostgreSQL) | `json` |
| `numeric(12,2)` | (no usado en ORM) | `numeric` |
| `inet` | (no usado en ORM) | (omitido) |

Notas de tipado verificadas:

- Los identificadores largos (`caso`, `ingesta_lote`, `despacho`, …) son
  `bigserial`; los catálogos pequeños (`central`, `tecnico`, `sector`) son
  `serial` (`RepoTecnico/db/schema.sql:111,160,285,442`).
- `actividad.latitud/longitud` y `evidencia.latitud/longitud` usan
  `numeric(10,7)` (precisión GPS de ~1 cm) — `RepoTecnico/db/schema.sql:526-527,540-541`.
- `auditoria.ip` es del tipo PostgreSQL `inet` (no `varchar`) —
  `RepoTecnico/db/schema.sql:667`.
- `dispositivo_seguridad.palabras_hash` es `jsonb` con `DEFAULT '[]'`
  (`RepoTecnico/db/schema.sql:565`); el modelo lo expone como `list`
  (`app/models/entities.py:92`).
- El ORM mapea **36 de las 41 tablas del baseline**. Las cinco tablas sin clase
  declarativa son `incidente`, `insumo`, `inventario_movimiento`,
  `orden_material_detalle` y `sincronizacion` (ver **Fuentes → Cobertura del
  ORM**). F3-TG-1 añade modelos para `asistente_sesion`, `asistente_remitente`,
  `asistente_grupo` y `asistente_grupo_miembro`
  (`app/models/asistente_entities.py:19-99`); `asistente_pending_confirm` y
  `asistente_evento_tipo` siguen **sin clase ORM**.

### Campos de auditoría (creado_en, actualizado_en)

Todas las tablas relevantes registran su creación con `creado_en timestamptz NOT NULL DEFAULT now()`.
Quince tablas añaden además `actualizado_en`:

| Tabla | `actualizado_en` | Disparador `trg_*_actualizado` |
|---|---|---|
| `central` | `RepoTecnico/db/schema.sql:125` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `sector` | `RepoTecnico/db/schema.sql:138` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `tecnico` | `RepoTecnico/db/schema.sql:173` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `usuario` | `RepoTecnico/db/schema.sql:192` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `flota` | `RepoTecnico/db/schema.sql:211` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `herramienta` | `RepoTecnico/db/schema.sql:224` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `cuadrilla` | `RepoTecnico/db/schema.sql:237` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `caso` | `RepoTecnico/db/schema.sql:363` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `caso_especial` | `RepoTecnico/db/schema.sql:392` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `despacho` | `RepoTecnico/db/schema.sql:454` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `falla_masiva` | `RepoTecnico/db/schema.sql:506` | Sí (`RepoTecnico/db/schema.sql:735`) |
| `insumo` | `RepoTecnico/db/schema.sql:602` | Sí (`RepoTecnico/db/schema.sql:736`) |
| `orden_material` | `RepoTecnico/db/schema.sql:615` | Sí (`RepoTecnico/db/schema.sql:736`) |
| `configuracion` | `RepoTecnico/db/schema.sql:103` | Sí (`RepoTecnico/db/schema.sql:736`) |
| `dispositivo_seguridad` | `RepoTecnico/db/schema.sql:570` | **No** (ausente del arreglo `tablas`) |

La función `set_actualizado_en()` asigna `NEW.actualizado_en := now()` en cada
`UPDATE` (`RepoTecnico/db/schema.sql:27-34`) y el bloque `DO` crea un disparador
`BEFORE UPDATE ... FOR EACH ROW` sobre las 14 tablas editables del arreglo
`tablas` (`RepoTecnico/db/schema.sql:731-746`). La tabla
`dispositivo_seguridad` declara la columna `actualizado_en` pero **no** aparece
en ese arreglo (`RepoTecnico/db/schema.sql:734-737`), por lo que su marca de
actualización **no se refresca automáticamente**: se recomienda confirmar si es
intencional o añadirla al arreglo. Las tablas transaccionales
(`caso_estado_hist`, `actividad`, `evidencia`, `cita`, `seguimiento`,
`notificacion`, `auditoria`) son de solo inserción y no llevan `actualizado_en`.

### Extensiones pgcrypto/pg_trgm

El DDL crea dos extensiones al inicio de la transacción
(`RepoTecnico/db/schema.sql:23-24`):

| Extensión | Uso declarado en el código | Versión |
|---|---|---|
| `pgcrypto` | `gen_random_uuid()` y `digest()` (`RepoTecnico/db/schema.sql:23`) | 1.3 (verificado en la instancia; hoja de hechos de verificación) |
| `pg_trgm` | Búsqueda difusa por dirección para la sectorización (RF-23 / D-33) — índices GIN `gin_trgm_ops` (`schema.sql:24,691-692`) | 1.6 (verificado en la instancia; hoja de hechos de verificación) |

Como las extensiones viven en `public`, la cadena de conexión conserva ese
esquema en el `search_path` cuando se usa `DB_SCHEMA`:
`options=-csearch_path=<esquema>,public` (`app/core/db.py:33-36`). Esto permite
que los esquemas aislados de prueba resuelvan `gin_trgm_ops` y las funciones de
`pgcrypto` sin reinstalar las extensiones. Las versiones exactas de las
extensiones no están fijadas en el repositorio: **pendiente de confirmar** en
cada entorno si se requiere paridad estricta.

## Entidades por dominio

### Seguridad y acceso

#### `rol` — catálogo de roles

Propósito: catálogo de roles del sistema con su bolsa de permisos en `jsonb`
(`RepoTecnico/db/schema.sql:64-72`; ORM `app/models/entities.py:14-23`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_rol` | `serial` | PK, NN | Identificador del rol. |
| `codigo` | `varchar(30)` | UQ, NN | `SUPER`, `ADMIN`, `SUPERVISOR`, `TECNICO` (`RepoTecnico/db/schema.sql:753-758`). |
| `nombre` | `varchar(80)` | NN | Nombre visible. |
| `descripcion` | `text` | — | Alcance funcional resumido. |
| `permisos` | `jsonb` | NN, `'{}'` | Permisos adicionales; el rol `SUPER` no depende de esta bolsa porque `require_roles` le concede bypass total (`app/api/deps.py:20,65`). |
| `activo` | `boolean` | NN, `true` | Rol habilitado. |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría de creación. |

#### `usuario` — credenciales de acceso

Propósito: cuentas de acceso con login por `P00`, hash de clave y alcance por
central (`RepoTecnico/db/schema.sql:177-193`; ORM `app/models/entities.py:62-82`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_usuario` | `serial` | PK, NN | Identificador. |
| `p00` | `varchar(20)` | UQ, NN | Identificador laboral usado como login y como `sub` del JWT. |
| `correo` | `varchar(120)` | UQ | Correo del usuario. |
| `clave_hash` | `varchar(255)` | NN | Hash **Argon2id** (`app/core/security.py:16-25`). |
| `id_rol` | `integer` | FK→`rol`, NN | Rol asignado. |
| `id_tecnico` | `integer` | FK→`tecnico` | Vínculo con el trabajador (opcional). |
| `id_central` | `integer` | FK→`central` | **Alcance por central (D-36)**; refuerza RLS. |
| `intentos_fallidos` | `smallint` | NN, `0` | Bloqueo a los 3 intentos (`app/core/config.py:31`). |
| `bloqueado` | `boolean` | NN, `false` | Cuenta bloqueada por intentos. |
| `bloqueo_cliente` | `boolean` | NN, `false` | Bandera prevista para ocultar datos del cliente (RNF-05). |
| `requiere_cambio_clave` | `boolean` | NN, `false` | Fuerza cambio de clave. |
| `activo` | `boolean` | NN, `true` | Cuenta habilitada. |
| `ultimo_acceso` | `timestamptz` | — | Último ingreso exitoso. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `dispositivo_seguridad` — recuperación y documento cifrado

Propósito: 12 palabras de recuperación y documento cifrado por usuario
(`RepoTecnico/db/schema.sql:562-571`; ORM `app/models/entities.py:85-97`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_dispositivo` | `bigserial` | PK, NN | Identificador. |
| `p00` | `varchar(20)` | UQ, NN, FK→`usuario.p00` `ON DELETE CASCADE` | Usuario propietario. |
| `palabras_hash` | `jsonb` | NN, `'[]'` | Hashes de las 12 palabras (`app/core/config.py:32-33`). |
| `clave_privada_ref` | `varchar(255)` | — | Referencia al secreto de la clave privada (no la clave). |
| `documento_cifrado` | `text` | — | Documento de recuperación cifrado. |
| `bloqueado` | `boolean` | NN, `false` | Dispositivo bloqueado. |
| `version` | `integer` | NN, `1` | Versión del documento. |
| `actualizado_en` | `timestamptz` | NN | Sin disparador automático (ver hallazgo arriba). |

#### `auditoria` — bitácora de acciones

Propósito: bitácora de acciones con valores antes/después en `jsonb`
(`RepoTecnico/db/schema.sql:659-669`; ORM `app/models/entities.py:100-116`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_auditoria` | `bigserial` | PK, NN | Identificador. |
| `usuario` | `varchar(20)` | — | P00 que ejecutó la acción. |
| `accion` | `varchar(60)` | NN | Acción registrada. |
| `entidad` | `varchar(60)` | — | Tabla o entidad afectada. |
| `id_entidad` | `varchar(40)` | — | Identificador del registro afectado. |
| `datos_antes` | `jsonb` | — | Estado previo. |
| `datos_despues` | `jsonb` | — | Estado posterior. |
| `ip` | `inet` | — | Dirección de origen. |
| `fecha_hora` | `timestamptz` | NN, `now()` | Momento del evento. |

Índice de apoyo: `ix_auditoria_fecha ON auditoria (fecha_hora)`
(`RepoTecnico/db/schema.sql:694`). El modelo ORM `Auditoria`
(`app/models/entities.py:100-116`) se incorporó en el ciclo **D-67** y el router de
autenticación es quien escribe en la tabla: `ALTA_PRIMER_ACCESO` en `POST /auth/setup`
(`app/api/routes_auth.py:206-214`) y `REGENERAR_PALABRAS` en
`POST /auth/palabras/{p00}/regenerar` (`app/api/routes_auth.py:315-325`).

### Configuración

#### `central` — dirección operativa

Propósito: base del filtro de ingesta; la central sembrada es `2324X`
FRANCISCO SALIAS (`RepoTecnico/db/schema.sql:111-126,774-778`;
ORM `app/models/entities.py:26-42`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_central` | `serial` | PK, NN | Identificador. |
| `region` | `varchar(80)` | NN | Ej. `CAPITAL`. |
| `estado_geografico` | `varchar(80)` | NN | Ej. `BOLIVARIANO MIRANDA`. |
| `capital_estado` | `varchar(80)` | — | Ej. `LOS TEQUES`. |
| `municipio` | `varchar(80)` | NN | Ej. `BARUTA`. |
| `parroquia` | `varchar(80)` | NN | Ej. `BARUTA`. |
| `estado_operativo` | `varchar(80)` | — | Ej. `MIRANDA-2`. |
| `distrito` | `varchar(40)` | — | Ej. `10204`. |
| `area` | `varchar(20)` | NN | Ej. `AREA 4`. |
| `codigo_central` | `varchar(20)` | UQ, NN | Ej. `2324X`; base de `generar_id_averia_ref`. |
| `nombre_central` | `varchar(120)` | NN | Ej. `FRANCISCO SALIAS`. |
| `activa` | `boolean` | NN, `true` | Central operativa. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `sector` — agrupación geográfica de trabajo

Propósito: sectores definidos por el supervisor (Norte 1, Sur 2…) para rutas y
despacho (`RepoTecnico/db/schema.sql:129-140`; ORM `app/models/config_entities.py:26-43`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_sector` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central` `ON DELETE CASCADE`, NN | Central propietaria. |
| `nombre` | `varchar(120)` | NN | Nombre visible. |
| `codigo` | `varchar(20)` | NN | Código corto. |
| `descripcion` | `text` | — | Notas del supervisor. |
| `prioridad` | `smallint` | NN, `100` | Orden de atención. |
| `activo` | `boolean` | NN, `true` | Sector vigente. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

Restricción única compuesta `UNIQUE (id_central, codigo)`
(`RepoTecnico/db/schema.sql:139`; ORM `app/models/config_entities.py:39`).

#### `sector_direccion` — patrones de dirección del sector

Propósito: alias/patrones de dirección que pertenecen a un sector; base de la
sectorización por coincidencia de texto (`RepoTecnico/db/schema.sql:143-153`;
ORM `app/models/config_entities.py:46-63`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_sector_direccion` | `serial` | PK, NN | Identificador. |
| `id_sector` | `integer` | FK→`sector` `ON DELETE CASCADE`, NN | Sector destino. |
| `patron` | `varchar(160)` | NN | Texto a buscar en `caso.direccion`. |
| `tipo_coincidencia` | `varchar(20)` | NN, `CONTIENE` | `CONTIENE` / `EXACTO` / `REGEX`. |
| `normalizar` | `boolean` | NN, `true` | Sin acentos ni mayúsculas antes de comparar. |
| `activo` | `boolean` | NN, `true` | Patrón vigente. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Restricción `UNIQUE (id_sector, patron)` (`RepoTecnico/db/schema.sql:152`) e índice trigram
`ix_sector_patron_trgm` (`RepoTecnico/db/schema.sql:692`).

#### `tecnico` — trabajador de la central

Propósito: datos del personal técnico (`RepoTecnico/db/schema.sql:160-174`;
ORM `app/models/entities.py:45-59`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_tecnico` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central que lo emplea. |
| `nombre` | `varchar(80)` | NN | Nombre. |
| `apellido` | `varchar(80)` | — | Apellido. |
| `cedula` | `varchar(20)` | UQ | Cédula. |
| `p00` | `varchar(20)` | UQ, NN | Identificador laboral. |
| `telefono` | `varchar(30)` | — | Contacto (PII). |
| `correo` | `varchar(120)` | — | Correo (PII). |
| `especialidad` | `varchar(80)` | — | Especialidad. |
| `status` | `varchar(20)` | NN, `ACTIVO` | `ACTIVO`/`INACTIVO`/`VACACIONES`/`SUSPENDIDO`. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `flota` — vehículos de la central

Propósito: parque automotor asignable a cuadrillas (`RepoTecnico/db/schema.sql:196-212`;
ORM `app/models/config_entities.py:66-82`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_flota` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central propietaria. |
| `can` | `varchar(20)` | UQ, NN | Código CAN. |
| `tipo` / `marca` / `modelo` | `varchar(40)` | — | Características. |
| `placa` | `varchar(20)` | UQ | Placa. |
| `combustible` | `varchar(20)` | — | Tipo de combustible. |
| `status` | `varchar(20)` | NN, `DISPONIBLE` | `DISPONIBLE`/`EN_RUTA`/`MANTENIMIENTO`/`FUERA_SERVICIO`. |
| `estado_cauchos` / `estado_fluidos` / `estado_general` | `varchar(30)` | — | Chequeo operativo. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `herramienta` — inventario de herramientas

Propósito: herramientas asignables a cuadrillas (`RepoTecnico/db/schema.sql:215-225`;
ORM `app/models/config_entities.py:85-95`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_herramienta` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central propietaria. |
| `nombre` | `varchar(120)` | NN | Nombre. |
| `codigo` | `varchar(40)` | UQ, NN | Código de inventario. |
| `estado` | `varchar(20)` | NN, `DISPONIBLE` | `DISPONIBLE`/`ASIGNADA`/`AVERIADA`/`PERDIDA`. |
| `observacion` | `text` | — | Notas. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `cuadrilla` — equipo de trabajo

Propósito: cuadrilla = técnicos + flota + herramientas; la cuadrilla de
supervisor es la «cuadrilla 0» (`RepoTecnico/db/schema.sql:228-242`;
ORM `app/models/config_entities.py:98-120`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_cuadrilla` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central que la organiza. |
| `codigo` | `varchar(20)` | NN | Código corto (ej. `C-00`). |
| `nombre` | `varchar(80)` | NN | Nombre. |
| `id_flota` | `integer` | FK→`flota` | Vehículo asignado. |
| `es_supervisor` | `boolean` | NN, `false` | Marca la cuadrilla 0. |
| `activa` | `boolean` | NN, `true` | Cuadrilla vigente. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

Restricciones: `UNIQUE (id_central, codigo)` (`RepoTecnico/db/schema.sql:238`) e índice único
parcial `ux_cuadrilla_supervisor ON cuadrilla (id_central) WHERE es_supervisor`
que garantiza **una sola cuadrilla 0 por central** (`RepoTecnico/db/schema.sql:241-242`).

#### `cuadrilla_tecnico` — pertenencia N:M con vigencia

Propósito: integración de técnicos en cuadrillas con rol y rango de fechas
(`RepoTecnico/db/schema.sql:244-252`; ORM `app/models/config_entities.py:123-140`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_cuadrilla` | `integer` | PK, FK→`cuadrilla` `ON DELETE CASCADE`, NN | Cuadrilla. |
| `id_tecnico` | `integer` | PK, FK→`tecnico` `ON DELETE CASCADE`, NN | Técnico. |
| `desde` | `date` | PK, NN, `CURRENT_DATE` | Inicio de la pertenencia. |
| `rol_cuadrilla` | `varchar(30)` | NN, `REPARADOR_PRINCIPAL` | `REPARADOR_PRINCIPAL`/`AYUDANTE`/`SUPERVISOR`. |
| `hasta` | `date` | — | Fin de la pertenencia (nulo = vigente). |

PK compuesta `(id_cuadrilla, id_tecnico, desde)` (`RepoTecnico/db/schema.sql:251`).

#### `cuadrilla_herramienta` — asignación de herramientas

Propósito: historial de asignación/devolución de herramientas
(`RepoTecnico/db/schema.sql:254-260`; ORM `app/models/config_entities.py:143-161`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_cuadrilla` | `integer` | PK, FK→`cuadrilla` `ON DELETE CASCADE`, NN | Cuadrilla. |
| `id_herramienta` | `integer` | PK, FK→`herramienta` `ON DELETE CASCADE`, NN | Herramienta. |
| `asignada_en` | `timestamptz` | PK, NN, `now()` | Momento de la asignación. |
| `devuelta_en` | `timestamptz` | — | Momento de la devolución. |

PK compuesta `(id_cuadrilla, id_herramienta, asignada_en)` (`RepoTecnico/db/schema.sql:259`).

#### `causa` — catálogo de causas

Propósito: catálogo administrable de causas (código/subcódigo) usado por
`caso.id_causa` y `actividad.id_causa` (`RepoTecnico/db/schema.sql:75-85`;
ORM `app/models/config_entities.py:164-178`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_causa` | `serial` | PK, NN | Identificador. |
| `codigo_causa` | `varchar(20)` | NN | Código principal. |
| `subcodigo_causa` | `varchar(20)` | NN, `''` | Subcódigo (vacío si no aplica). |
| `descripcion` | `varchar(255)` | — | Descripción del código. |
| `descripcion_subcodigo` | `varchar(255)` | — | Descripción del subcódigo. |
| `tipo` | `varchar(20)` | — | Clasificación libre. |
| `activo` | `boolean` | NN, `true` | Causa vigente. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Restricción `UNIQUE (codigo_causa, subcodigo_causa)` (`RepoTecnico/db/schema.sql:84`).
Semilla actual: **0 causas** (el catálogo se administra, no se carga del CSV).

#### `catalogo_metodo` — métodos de cierre/enrutado/contacto

Propósito: métodos normalizados usados por `actividad.id_metodo`
(`RepoTecnico/db/schema.sql:88-96`; ORM `app/models/config_entities.py:181-192`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_metodo` | `serial` | PK, NN | Identificador. |
| `dominio` | `varchar(20)` | NN | `CIERRE`/`ENRUTE`/`DIFERIDO`/`CONTACTO`. |
| `codigo` | `varchar(30)` | NN | Código (ej. `IVR`, `COS`, `SACAS`). |
| `nombre` | `varchar(120)` | NN | Nombre visible. |
| `activo` | `boolean` | NN, `true` | Método vigente. |

Restricción `UNIQUE (dominio, codigo)` (`RepoTecnico/db/schema.sql:95`); semilla de 9 métodos
(`RepoTecnico/db/schema.sql:761-771`).

#### `configuracion` — parámetros del sistema

Propósito: parámetros configurables en `jsonb` (`RepoTecnico/db/schema.sql:99-104`;
ORM `app/models/config_entities.py:195-201`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `clave` | `varchar(80)` | PK, NN | Clave del parámetro (ej. `fallas.umbral_casos`). |
| `valor` | `jsonb` | NN | Valor tipado en JSON. |
| `descripcion` | `text` | — | Explicación del parámetro. |
| `actualizado_en` | `timestamptz` | NN, `now()` | Refrescado por disparador. |

Los parámetros relacionados con secretos solo se nombran, nunca se transcriben:
`telegram.webhook_secret` y `mcp.api_key` se siembran vacíos
(`RepoTecnico/db/schema.sql:952-953`); sin credencial los endpoints correspondientes
responden **503** (fail-closed, D-149). El resto de claves sembradas
(`ingesta.*`, `despacho.*`, `fallas.*`, `outbox.max_intentos`,
`seguridad.*`) consta en `RepoTecnico/db/schema.sql:930-960`.

### Operación

#### `ingesta_lote` — carga del CSV diario

Propósito: cabecera y métricas de cada carga del archivo
`detalle_averias_gpon_*.csv` (`RepoTecnico/db/schema.sql:267-286`;
ORM `app/models/caso_entities.py:23-38`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_lote` | `bigserial` | PK, NN | Identificador del lote. |
| `archivo` | `varchar(255)` | NN | Nombre del archivo cargado. |
| `fecha_archivo` | `date` | — | Fecha declarada del archivo (en el ORM se mapea como `DateTime`; ver divergencias). |
| `id_central` | `integer` | FK→`central` | Central del lote. |
| `filas_leidas` / `filas_central` | `integer` | NN, `0` | Filas totales y filas de la central. |
| `casos_nuevos` / `casos_duplicados` / `casos_descartados` | `integer` | NN, `0` | Resultado de la deduplicación por `id_averia`. |
| `filas_sin_identificador_pago` | `integer` | NN, `0` | **D-89 (RF-56):** filas del archivo sin ningún número que cumpla el patrón `70*`. |
| `filas_con_contacto` | `integer` | NN, `0` | **D-89 (RF-56):** filas con al menos un número de contacto (cualquier otro número). |
| `avisos` | `jsonb` | NN, `'[]'` | Detalle estructurado de los avisos de la carga (`app/api/routes_ingesta.py:272`). |
| `estado` | `varchar(20)` | NN, `PROCESANDO` | `PROCESANDO`/`OK`/`ERROR`; un encabezado inválido deja el lote en `ERROR` con 422 (RT-20, `app/api/routes_ingesta.py:200-216`). |
| `detalle_error` | `text` | — | Mensaje de error del lote. |
| `usuario` | `varchar(20)` | — | P00 que ejecutó la carga. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

#### `identificador_pago` — ficha única del 70\* (D-89)

Propósito: **eje del histórico de casos**. El *identificador de pago* es el
número telefónico `70\*` que enlaza al usuario con la institución (CANTV). Es
una **ficha única global** por número: un mismo identificador acumula **N
reportes** (casos con su propio `id_averia`), de modo que los históricos y la
reincidencia se construyen a su alrededor y no alrededor del caso
(`RepoTecnico/db/schema.sql:288-304`; ORM `app/models/pago_entities.py:25-43`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_pago` | `bigserial` | PK, NN | Identificador interno de la ficha. |
| `numero` | `varchar(15)` | NN, `UNIQUE` (`uq_ip_numero`) | Número normalizado (solo dígitos, sin prefijo internacional ni `0` inicial: `app/services/pagos.py:65-78`). |
| `id_central` | `integer` | FK→`central(id_central)`, NN | **Central de origen**: la primera que vio el número. |
| `nombre_titular` | `varchar(160)` | — | Titular del servicio (PII; el TÉCNICO lo ve enmascarado). |
| `direccion_principal` | `text` | — | Dirección principal asociada (PII). |
| `estado` | `varchar(12)` | NN, `ACTIVO` | Ciclo de vida: `ACTIVO`/`SUSPENDIDO`/`BAJA` (`app/models/pago_entities.py:22`). |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría. |
| `actualizado_en` | `timestamptz` | NN, `now()` | Auditoría; refrescado por `trg_identificador_pago_actualizado` (`RepoTecnico/db/schema.sql:854,860-861`). |

Restricciones y políticas verificadas:

| Objeto | Regla | Referencia |
|---|---|---|
| `uq_ip_numero` | `UNIQUE (numero)` — una sola ficha por número (DEC-IP-6) | `RepoTecnico/db/schema.sql:302` |
| `ck_ip_serie` | `CHECK (numero ~ '^[0-9]{7,15}$')` — solo formato; el patrón **de negocio** (`^70[0-9]{8}$`) vive en `configuracion.pago.serie_regex` y lo valida `app/services/pagos.py:37-50` | `RepoTecnico/db/schema.sql:303` |
| `p_ip_central` (RLS) | `USING`: la ve la central de origen **o** cualquiera con casos enlazados; `WITH CHECK`: solo la central de origen | `RepoTecnico/db/schema.sql:796-805` |
| Alta idempotente | `INSERT … ON CONFLICT (numero) DO NOTHING` + `SELECT` (tolerante a concurrencia) | `app/services/pagos.py:157-193` |
| Índices relacionados | `ix_caso_id_pago` y `ix_caso_id_pago_fecha` (sobre `caso`) | `RepoTecnico/db/schema.sql:738-739` |

> **Nota de alcance.** El identificador **no** tiene endpoint propio de CRUD en
> la v1: se consume desde los casos (alta/edición con `id_pago`), la búsqueda y
> las métricas de MONITOREO. La matriz RBAC lo declara como módulo
> («IDENTIFICADOR DE PAGO — histórico, reincidencia y ciclo de vida») en
> `RepoTecnico/requerimientos.md:250`; su materialización como API dedicada queda
> **pendiente de confirmar**.

#### `caso` — entidad central de averías

Propósito: tabla central del sistema; mapea el CSV (80 columnas depuradas) más
los campos propios del sistema. La deduplicación global se apoya en
`id_averia` (`RepoTecnico/db/schema.sql:307-388`; ORM `app/models/caso_entities.py:47-128`).

| Grupo | Campos (tipo) | Nulo | Descripción |
|---|---|---|---|
| Identidad | `id_caso` (`bigserial` PK), `id_central` (FK, NN) | — | Identificador interno y central propietaria. |
| Clasificación | `id_averia` `varchar(30)` UQ NN; `origen` NN `INGESTA_CSV`; `tipo_caso` NN `AVERIA`; `categoria` NN `RESIDENCIAL` | Solo `id_averia`/`origen`/`tipo_caso`/`categoria` son NN | Enumerados con `CHECK`: origen `INGESTA_CSV`/`MANUAL`/`TELEGRAM`/`MCP_IA`; tipo `AVERIA`/`REPARACION`/`CONSTRUCCION`/**`REFERIDO`** `RepoTecnico/db/schema.sql:315-316`; categoría `RESIDENCIAL`/`EMPRESA`/`REFERIDO`/`GOBIERNO`. |
| Estado | `estado_actual` `varchar(20)` NN `NUEVO` | NN | `NUEVO`/`ASIGNADO`/`CONTACTADO`/`CITADO`/`DIFERIDO`/`EN_GESTION`/`ENRUTADO`/`CERRADO`/`CANCELADO` (`RepoTecnico/db/schema.sql:319-321`). |
| Enlaces | `id_sector` FK, `id_causa` FK, **`id_pago`** FK, `id_lote_ingesta` FK | Sí | **`id_pago` (D-89)** → `identificador_pago(id_pago)` con `ON DELETE RESTRICT` y cardinalidad **1 → N** (un identificador, varios reportes) (`RepoTecnico/db/schema.sql:324-325`). Sectorización, causa y lote de origen. |
| Banderas | `en_gestion_supervisor` NN `false`, `es_falla_masiva` NN `false`, `creado_por` FK→`usuario.p00` | `creado_por` sí | Gestión por cuadrilla 0 y agregación a falla masiva. |
| Geografía | `region`, `estado_geografico`, `capital_estado`, `municipio`, `parroquia`, `estado_operativo`, `distrito`, `area`, `codigo_central`, `nombre_central` (`varchar`) | Sí | Copia denormalizada usada como filtro de central. |
| Contacto | `telefono` `varchar(30)`, `fecha_reporte`, `persona_reporta` `varchar(120)`, `contacto_cliente` `varchar(60)`, `fecha_compromiso`, `fecha_cita`, `ultimo_comentario` `text`, `results` `text`, `asignado_a` `varchar(60)`, `cuadrilla_externa` `varchar(40)`, `estatus_origen` `varchar(20)`, `problema_reporte` `text`, `informacion` `text`, `nombre_cliente` `varchar(160)`, `direccion` `text` | Sí | `informacion` unifica las columnas 31, 32 y 52 del CSV (D-27, `RepoTecnico/db/schema.sql:356`); `direccion` es la base de la sectorización. |
| Identificador y contactos (D-89) | `telefono` `varchar(30)` — **alias legado** del identificador; `contacto_cliente` `varchar(60)` — **número de contacto**; `informacion` `text` — refleja los contactos como `[CONTACTO] <numero>` | Sí | `telefono` **solo** contiene un `70\*` (el `numero` del identificador enlazado en `id_pago`); cualquier otro número va a `contacto_cliente` y se suma a `informacion` con la marca `[CONTACTO]` (`app/services/pagos.py:100-151,208-226`). El alias **no** sustituye a la FK: la relación de negocio es `id_pago`. |
| Técnico/lógico | `olt` `varchar(40)`, `plan` `varchar(60)`, `slot` `varchar(10)`, `puerto` `varchar(10)`, `fat` `varchar(80)`, `serial` `varchar(60)`, `extra`, `area_trabajo`, `tipo_servicio`, `tipo_problema`, `dias_area_resolutoria` `integer`, `unidad_negocio`, `ups`, `codigos_gestionados_venapp`, `codigos_sin_gestion_venapp` | Sí | Datos de red y gestión VENAPP. |
| Asignación origen | `reparador_principal` `varchar(20)`, `ayudantes` `jsonb` NN `'[]'`, `flota_can`, `despacho_nombre`, `despacho_apellido`, `telefono_oficina`, `telefono_movil`, `fecha_hora_asignacion` | `ayudantes` NN; el resto sí | Hasta 9 ayudantes en el arreglo JSON. |
| Auditoría | `creado_en` NN, `actualizado_en` NN | NN | Refrescado por disparador. |

El comentario del modelo indica **63 columnas** (`app/models/caso_entities.py:48`),
pero el conteo sobre el DDL da **64** definiciones de columna en
`RepoTecnico/db/schema.sql:308-387`: la diferencia es **`id_pago`**, añadida por
D-89 sin actualizar el docstring del ORM (`app/models/caso_entities.py:63-65`) —
queda **pendiente de confirmar** si se corrige el comentario o se documenta la
divergencia. El diccionario de origen habla de **49 campos destino**
del CSV (`diccionario_datos.md:8,238`): corresponde al mapeo de columnas del
archivo, no al total físico de la tabla (ver **Divergencias detectadas**).

**Reglas de negocio asociadas a `caso` (D-89/D-90).** Además de las columnas,
el esquema instala dos garantías que no son columnas:

| Objeto | Qué hace | Referencia |
|---|---|---|
| `trg_caso_reparacion_a_referido` | `BEFORE INSERT OR UPDATE`: si `tipo_caso='REPARACION'` y falta `id_pago` o `id_averia` empieza por `REF-`, pasa el caso a `REFERIDO` (y `categoria` a `REFERIDO` si era `RESIDENCIAL`/`REFERIDO`). | `RepoTecnico/db/schema.sql:812-830` |
| `ck_reparacion_con_ip` | `CHECK` **NOT VALID**: `tipo_caso <> 'REPARACION' OR (id_pago IS NOT NULL AND id_averia NOT LIKE 'REF-%')`. Rige toda escritura nueva. | `RepoTecnico/db/schema.sql:834-843` |
| marca derivada | `marcado_reclasificar` / `motivo_marca` **no** son columnas: los calcula `app/api/routes_casos.py:83-153` con `app/services/clasificacion.py:47-66`. | `app/schemas/casos.py:49-52` |
| `caso_especial` | La ficha del caso especial es **idempotente (1:1)**: `asegurar_caso_especial()` crea o actualiza la única fila del caso. | `app/services/clasificacion.py:77-105` |

#### `caso_estado_hist` — bitácora de estados

Propósito: historial de transiciones de estado de un caso
(`RepoTecnico/db/schema.sql:396-404`; ORM `app/models/caso_entities.py:121-136`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_hist` | `bigserial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE`, NN | Caso afectado. |
| `estado_anterior` | `varchar(20)` | — | Estado previo (nulo en el alta). |
| `estado_nuevo` | `varchar(20)` | NN | Estado nuevo. |
| `motivo` | `text` | — | Justificación del cambio. |
| `usuario` | `varchar(20)` | FK→`usuario.p00` | Autor del cambio. |
| `fecha_hora` | `timestamptz` | NN, `now()` | Momento del cambio. |

#### `actividad` — reporte corto de gestión

Propósito: registrar contacto, cierre, enrute, diferido, incidente o falla
masiva sobre un caso, con GPS y marca de sincronización
(`RepoTecnico/db/schema.sql:513-530`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_actividad` | `bigserial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE`, NN | Caso gestionado. |
| `id_usuario` | `integer` | FK→`usuario` | Técnico que reporta. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla` | Cuadrilla ejecutora. |
| `tipo` | `varchar(20)` | NN | `CONTACTO`/`CIERRE`/`ENRUTE`/`DIFERIDO`/`INCIDENTE`/`FALLA_MASIVA`. |
| `resultado` | `varchar(20)` | — | `CONTACTADO`/`CERRADO`/`ENRUTADO`/`DIFERIDO`. |
| `reporte_corto` | `text` | — | Descripción/justificación. |
| `id_metodo` | `integer` | FK→`catalogo_metodo` | Método de cierre/enrutado/contacto. |
| `id_causa` | `integer` | FK→`causa` | Causa para enrute/diferido. |
| `fecha_hora` | `timestamptz` | NN, `now()` | Momento reportado por el dispositivo. |
| `latitud` / `longitud` | `numeric(10,7)` | — | Coordenadas GPS. |
| `sincronizado` | `boolean` | NN, `false` | Origen offline pendiente de subida. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Índices: `ix_actividad_caso`, `ix_actividad_usuario` (`RepoTecnico/db/schema.sql:684-685`).
Ninguna ruta de la API ni servicio referencia esta tabla: **pendiente de
confirmar** dónde se persisten las actividades en la v1.

#### `evidencia` — registro fotográfico

Propósito: respaldo fotográfico de una actividad con GPS y marca temporal
(`RepoTecnico/db/schema.sql:532-545`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_evidencia` | `bigserial` | PK, NN | Identificador. |
| `id_actividad` | `bigint` | FK→`actividad` `ON DELETE CASCADE`, NN | Actividad respaldada. |
| `tipo` | `varchar(20)` | NN | `POTENCIA`/`NAVEGACION`/`DEMO`. |
| `serial_imagen` | `varchar(160)` | UQ, NN | Clave lógica: caso + avería + tipo + fecha/hora. |
| `ruta_local` / `ruta_remota` | `varchar(255)` | — | Ruta en el dispositivo y objeto remoto. |
| `latitud` / `longitud` | `numeric(10,7)` | — | Coordenadas de la captura. |
| `fecha_hora` | `timestamptz` | NN | Marca de la captura. |
| `origen_camara` | `boolean` | NN, `true` | `false` = galería, considerado inválido. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Índice `ix_evidencia_actividad` (`RepoTecnico/db/schema.sql:686`). La única mención en el
código es un docstring de `app/api/routes_health.py:62`, que cita la
«evidencia del esquema desplegado» al contar entidades: **pendiente de
confirmar** el flujo de carga de imágenes.

#### `incidente` — novedades de flota o herramienta

Propósito: reportar incidentes de flota o herramienta asociados a una actividad
(`RepoTecnico/db/schema.sql:547-559`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_incidente` | `bigserial` | PK, NN | Identificador. |
| `tipo` | `varchar(20)` | NN | `FLOTA`/`HERRAMIENTA`. |
| `id_flota` | `integer` | FK→`flota` | Vehículo afectado. |
| `id_herramienta` | `integer` | FK→`herramienta` | Herramienta afectada. |
| `descripcion` | `text` | — | Detalle del incidente. |
| `id_actividad` | `bigint` | FK→`actividad` `ON DELETE SET NULL` | Actividad que lo reporta. |
| `estado` | `varchar(20)` | NN, `REPORTADO` | `REPORTADO`/`EN_REVISION`/`RESUELTO`. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Restricción `ck_incidente_referencia`: debe existir `id_flota` o
`id_herramienta` (`RepoTecnico/db/schema.sql:557-558`).

#### `sincronizacion` — paquetes ZIP del dispositivo

Propósito: historial de sincronizaciones con conteos y archivo ZIP
(`RepoTecnico/db/schema.sql:574-587`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_sync` | `bigserial` | PK, NN | Identificador. |
| `id_dispositivo` | `bigint` | FK→`dispositivo_seguridad` `ON DELETE SET NULL` | Dispositivo. |
| `id_tecnico` | `integer` | FK→`tecnico` | Técnico. |
| `inicio` / `fin` | `timestamptz` | `inicio` NN | Ventana de sincronización. |
| `casos_descargados` / `actividades_subidas` / `evidencias_subidas` | `integer` | NN, `0` | Conteos del intercambio. |
| `archivo_zip` | `varchar(160)` | — | Nombre `central+cuadrilla+fecha`. |
| `estado` | `varchar(20)` | NN, `EN_PROCESO` | `EN_PROCESO`/`OK`/`ERROR`. |
| `detalle_json` | `jsonb` | — | Detalle por caso. |

### Especiales

#### `solicitante` — personal externo

Propósito: unidad, nombre y contacto de quien reporta un caso especial
(`RepoTecnico/db/schema.sql:367-374`; ORM `app/models/especiales_entities.py:22-32`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_solicitante` | `serial` | PK, NN | Identificador. |
| `unidad` | `varchar(120)` | NN | Unidad/área de la empresa. |
| `nombre` | `varchar(120)` | NN | Nombre del contacto (PII). |
| `contacto` | `varchar(60)` | NN | Teléfono/correo (PII). |
| `canal` | `varchar(20)` | — | `TELEGRAM`/`MCP_IA`/`MANUAL`/`CORREO`. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

#### `caso_especial` — referidos, empresas y gobiernos

Propósito: ficha de los casos **especiales** (referidos, empresas y gobiernos).
Desde D-90 es además el destino de toda **REPARACIÓN que no acredita sus claves**
(`70*` + `id_averia` real), y su relación con `caso` es **1:1 idempotente**
(`RepoTecnico/db/schema.sql:400-417`; ORM `app/models/especiales_entities.py:35-51`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_caso_especial` | `serial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE` | Caso vinculado. `asegurar_caso_especial()` garantiza **como máximo una fila por caso** (`app/services/clasificacion.py:88-105`), de modo que la relación efectiva es **1:1**. |
| `id_solicitante` | `integer` | FK→`solicitante` | Quién lo reporta. |
| `clasificacion` | `varchar(20)` | NN | `REFERIDO`/`EMPRESA`/`GOBIERNO`. |
| `tipo_actividad` | `varchar(20)` | NN | `REPARACION`/`CONSTRUCCION`. |
| `prioridad` | `varchar(20)` | NN, `MEDIA` | `ALTA`/`MEDIA`/`BAJA`. |
| `tiene_id_averia` | `boolean` | NN, `false` | Indica si dispone de avería de origen. |
| `descripcion` | `text` | — | Detalle de la solicitud. |
| `requiere_informe` | `boolean` | NN, `true` | Exige informe de atención. |
| `estado` | `varchar(20)` | NN, `ABIERTO` | `ABIERTO`/`EN_PROCESO`/`ATENDIDO`/`CERRADO`. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

Relación con la regla REPARACIÓN/REFERIDO (D-90, `app/services/clasificacion.py`):

- La ficha nace con `clasificacion = REFERIDO` y, si el caso trae
  `categoria` `EMPRESA`/`GOBIERNO`, se conserva esa clasificación de negocio
  (`app/services/clasificacion.py:69-71`).
- `tipo_actividad = REPARACION`, `prioridad = MEDIA` y `estado = ABIERTO` son los
  valores del alta; `tiene_id_averia` refleja si el `id_averia` es real o
  sintético (`REF-…`) (`app/services/clasificacion.py:91-99`).
- El solicitante (`id_solicitante`) es opcional y se resuelve en el alta de
  ESPECIALES (`app/api/routes_especiales.py:71-100`).
- La **marca** que motiva la reclasificación (`marcado_reclasificar`,
  `motivo_marca`) **no** se persiste en esta tabla ni en `caso`: es derivada de
  `tipo_caso`, `id_pago` e `id_averia` (`app/services/clasificacion.py:47-66`).

#### `seguimiento` — derivación a otras instancias

Propósito: registrar el paso de un caso a otra cola/instancia y su retorno
(`RepoTecnico/db/schema.sql:407-418`; ORM `app/models/especiales_entities.py:73-90`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_seguimiento` | `bigserial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE`, NN | Caso derivado. |
| `instancia_destino` | `varchar(120)` | NN | Cola o área destino. |
| `motivo` | `text` | — | Motivo de la derivación. |
| `fecha_envio` | `timestamptz` | NN, `now()` | Fecha de envío. |
| `fecha_retorno` | `timestamptz` | — | Fecha de retorno. |
| `estado` | `varchar(20)` | NN, `EN_COLA` | `EN_COLA`/`RESUELTO`/`DEVUELTO`. |
| `observacion` | `text` | — | Notas. |
| `usuario` | `varchar(20)` | FK→`usuario.p00` | Autor. |

Índice `ix_seguimiento_caso` (`RepoTecnico/db/schema.sql:688`).

#### `cita` — agenda de contacto/atención

Propósito: citas por caso o caso especial, **sin solapamiento** por cuadrilla
(RF-12) (`RepoTecnico/db/schema.sql:421-435`; ORM `app/models/especiales_entities.py:54-70`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_cita` | `bigserial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE` | Caso citado. |
| `id_caso_especial` | `integer` | FK→`caso_especial` `ON DELETE CASCADE` | Caso especial citado. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla` | Cuadrilla que atiende. |
| `fecha_hora` | `timestamptz` | NN | Fecha y hora de la cita. |
| `tipo` | `varchar(20)` | NN, `CONTACTO` | `CONTACTO`/`ATENCION`. |
| `estado` | `varchar(20)` | NN, `PROPUESTA` | `PROPUESTA`/`CONFIRMADA`/`CUMPLIDA`/`REPROGRAMADA`/`DIFERIDA`/`CANCELADA`. |
| `observacion` | `text` | — | Notas. |
| `creado_por` | `varchar(20)` | FK→`usuario.p00` | Autor. |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Restricción `ck_cita_referencia`: debe existir `id_caso` o `id_caso_especial`
(`RepoTecnico/db/schema.sql:434`). Índice `ix_cita_cuadrilla_fecha ON cita (id_cuadrilla, fecha_hora)`
(`RepoTecnico/db/schema.sql:687`).

### Despacho

#### `despacho` — cabecera diaria por cuadrilla

Propósito: despacho de un día para una cuadrilla, con canal y hora de reporte
(`RepoTecnico/db/schema.sql:441-456`; ORM `app/models/despacho_entities.py:24-44`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_despacho` | `bigserial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central que lo genera. |
| `fecha` | `date` | NN | Día del despacho. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla`, NN | Cuadrilla destino. |
| `estado` | `varchar(20)` | NN, `BORRADOR` | `BORRADOR`/`PUBLICADO`/`CERRADO`. |
| `generado_auto` | `boolean` | NN, `false` | Propuesto automáticamente. |
| `enviado_canal` | `varchar(20)` | — | `TELEGRAM`/`CORREO`. |
| `enviado_en` | `timestamptz` | — | Momento del envío. |
| `reporte_produccion_en` | `timestamptz` | — | Cierre 04:00 p.m. (RF-27). |
| `usuario_crea` | `varchar(20)` | FK→`usuario.p00` | Autor. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

Restricción `UNIQUE (fecha, id_cuadrilla)`: un despacho por cuadrilla y día
(`RepoTecnico/db/schema.sql:455`). Tabla sujeta a RLS (`RepoTecnico/db/schema.sql:721-726`).

#### `despacho_caso` — detalle de casos asignados

Propósito: casos incluidos en un despacho con orden de visita y tipo de
asignación (`RepoTecnico/db/schema.sql:458-471`; ORM `app/models/despacho_entities.py:47-65`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_despacho_caso` | `bigserial` | PK, NN | Identificador. |
| `id_despacho` | `bigint` | FK→`despacho` `ON DELETE CASCADE`, NN | Despacho. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE CASCADE`, NN | Caso asignado. |
| `id_sector` | `integer` | FK→`sector` | Sector que agrupa la visita. |
| `orden_visita` | `smallint` | — | Orden de recorrido. |
| `tipo_asignacion` | `varchar(20)` | — | `REPARACION`/`CONSTRUCCION`/`REFERIDO`/`EMPRESA`/`FALLA_MASIVA`. |
| `estado` | `varchar(20)` | NN, `ASIGNADO` | `ASIGNADO`/`GESTIONADO`/`CERRADO`/`CITADO`/`DIFERIDO`/`DEVUELTO` (D-157: asignación anulada por el cierre de jornada). |
| `observacion` | `text` | — | Notas. |

Restricción `UNIQUE (id_despacho, id_caso)`: un caso una sola vez por despacho
(`RepoTecnico/db/schema.sql:470`). Índices `ix_despacho_caso_caso` e `ix_despacho_caso_despacho`
(`RepoTecnico/db/schema.sql:682-683`).

#### `cuadrilla_sector_dia` — asignación diaria de sectores a cuadrillas (D-66)

Propósito: registrar qué sectores atiende cada cuadrilla en una jornada; es la base del
reparto del despacho desde el ciclo **D-66**
(`RepoTecnico/db/schema.sql:477-488`; ORM `app/models/despacho_entities.py:68-92`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_asignacion` | `bigserial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central de la jornada. |
| `fecha` | `date` | NN | Día al que aplica la asignación. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla` `ON DELETE CASCADE`, NN | Cuadrilla que atiende. |
| `id_sector` | `integer` | FK→`sector` `ON DELETE CASCADE`, NN | Sector asignado. |
| `usuario` | `varchar(20)` | FK→`usuario.p00` | Supervisor que guardó la asignación. |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría. |

Restricción `UNIQUE (fecha, id_sector)`: **un sector pertenece como máximo a una cuadrilla
por día** (`RepoTecnico/db/schema.sql:485`); en el ORM corresponde a
`UniqueConstraint("fecha", "id_sector", ...)`
(`app/models/despacho_entities.py:90-92`). Índice
`ix_cuadrilla_sector_dia_fecha ON cuadrilla_sector_dia (fecha, id_cuadrilla)`
(`RepoTecnico/db/schema.sql:487-488`). Los servicios de despacho escriben y leen esta tabla
a través de `guardar_asignacion(...)`, `asignacion_guardada(...)` y
`asignacion_efectiva(...)` (`app/services/despacho.py:194-263`).

#### `falla_masiva` — evento de falla por concentración

Propósito: agrupar casos concentrados y documentar su planificación
(`RepoTecnico/db/schema.sql:490-507`; ORM `app/models/despacho_entities.py:112-130`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_falla` | `bigserial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central`, NN | Central que la registra. |
| `clave_concentracion` | `varchar(120)` | — | Clave del grupo (ej. `olt:pde-olt-00`) para detección idempotente. |
| `descripcion` | `text` | NN | Descripción del evento. |
| `fecha_deteccion` | `timestamptz` | NN, `now()` | Momento de la detección. |
| `origen` | `varchar(20)` | NN, `AUTOMATICA` | `AUTOMATICA`/`REPORTE_TECNICO`/`MCP`. |
| `id_sector` | `integer` | FK→`sector` | Sector afectado. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla` | Cuadrilla asignada. |
| `estado` | `varchar(20)` | NN, `DETECTADA` | `DETECTADA`/`PLANIFICADA`/`ATENDIDA`/`CERRADA`. |
| `planificacion` | `text` | — | Plan de atención. |
| `reporte_simple` | `text` | — | Reporte resumido. |
| `planificada_en` | `timestamptz` | — | Cuándo se documentó la planificación (RF-17). |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

Parámetros asociados en `configuracion`: `fallas.activo`, `fallas.umbral_casos`,
`fallas.ventana_horas` y `fallas.campo_concentracion`
(`RepoTecnico/db/schema.sql:805-808`).

### Insumos (v2)

#### `insumo` — catálogo de materiales

Propósito: catálogo de insumos por central (v2, RF-05)
(`RepoTecnico/db/schema.sql:593-603`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_insumo` | `serial` | PK, NN | Identificador. |
| `id_central` | `integer` | FK→`central` | Central que lo cataloga. |
| `codigo` | `varchar(40)` | UQ, NN | Código del insumo. |
| `nombre` | `varchar(120)` | NN | Nombre. |
| `unidad_medida` | `varchar(20)` | NN, `UNIDAD` | Unidad de medida. |
| `stock_minimo` | `numeric(12,2)` | NN, `0` | Umbral de reposición. |
| `activo` | `boolean` | NN, `true` | Insumo vigente. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `orden_material` — solicitud de material

Propósito: cabecera de una orden de material (RF-18)
(`RepoTecnico/db/schema.sql:605-616`; ORM mínimo `app/models/insumos_entities.py:13-24`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_orden` | `bigserial` | PK, NN | Identificador. |
| `id_caso` | `bigint` | FK→`caso` | Caso que la origina. |
| `id_cuadrilla` | `integer` | FK→`cuadrilla` | Cuadrilla solicitante. |
| `solicitante_usuario` | `varchar(20)` | FK→`usuario.p00` | Usuario solicitante. |
| `estado` | `varchar(20)` | NN, `SOLICITADA` | `SOLICITADA`/`APROBADA`/`ENTREGADA`/`RECHAZADA`. |
| `fecha` | `timestamptz` | NN, `now()` | Fecha de la solicitud. |
| `observacion` | `text` | — | Notas. |
| `creado_en` / `actualizado_en` | `timestamptz` | NN | Auditoría. |

#### `orden_material_detalle` — renglones de la orden

Propósito: insumos y cantidades de cada orden
(`RepoTecnico/db/schema.sql:618-625`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_orden_detalle` | `bigserial` | PK, NN | Identificador. |
| `id_orden` | `bigint` | FK→`orden_material` `ON DELETE CASCADE`, NN | Orden padre. |
| `id_insumo` | `integer` | FK→`insumo`, NN | Insumo. |
| `cantidad_solicitada` | `numeric(12,2)` | NN, `CHECK > 0` | Cantidad pedida. |
| `cantidad_entregada` | `numeric(12,2)` | NN, `0` | Cantidad entregada. |

Restricción `UNIQUE (id_orden, id_insumo)` (`RepoTecnico/db/schema.sql:624`).

#### `inventario_movimiento` — ingresos, egresos y ajustes

Propósito: kardex de movimientos de inventario
(`RepoTecnico/db/schema.sql:627-637`; **sin modelo ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_mov` | `bigserial` | PK, NN | Identificador. |
| `id_insumo` | `integer` | FK→`insumo`, NN | Insumo movido. |
| `tipo` | `varchar(20)` | NN | `INGRESO`/`EGRESO`/`AJUSTE`. |
| `cantidad` | `numeric(12,2)` | NN, `CHECK > 0` | Cantidad del movimiento. |
| `id_orden` | `bigint` | FK→`orden_material` | Orden que lo genera. |
| `id_tecnico` | `integer` | FK→`tecnico` | Técnico que recibe. |
| `fecha` | `timestamptz` | NN, `now()` | Fecha del movimiento. |
| `usuario` | `varchar(20)` | FK→`usuario.p00` | Usuario que registra. |
| `observacion` | `text` | — | Notas. |

El módulo de insumos corresponde a la **v2** (`app/models/insumos_entities.py:1`):
no se encontraron rutas ni servicios que operen estas cuatro tablas en la v1.

### Notificaciones

#### `notificacion` — bandeja de salida (outbox)

Propósito: mensajes por Telegram, correo o MCP con reintentos y backoff
(patrón *outbox*, RNF-20) (`RepoTecnico/db/schema.sql:643-657`;
ORM `app/models/despacho_entities.py:95-109`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_notificacion` | `bigserial` | PK, NN | Identificador. |
| `canal` | `varchar(20)` | NN | `TELEGRAM`/`CORREO`/`MCP_IA`/`MANUAL` (D-156). |
| `destinatario` | `varchar(160)` | — | Destino (PII cuando es correo). |
| `asunto` | `varchar(200)` | — | Asunto. |
| `cuerpo` | `text` | — | Cuerpo del mensaje. |
| `id_caso` | `bigint` | FK→`caso` `ON DELETE SET NULL` | Caso notificado. |
| `estado` | `varchar(20)` | NN, `PENDIENTE` | `PENDIENTE`/`ENVIADO`/`FALLIDO`. |
| `error` | `text` | — | Último error de envío. |
| `enviado_en` | `timestamptz` | — | Momento del envío efectivo. |
| `intentos` | `smallint` | NN, `0` | Reintentos consumidos. |
| `proximo_intento` | `timestamptz` | — | Próximo intento (backoff). |
| `creado_en` | `timestamptz` | NN | Auditoría. |

Índice `ix_notificacion_caso` (`RepoTecnico/db/schema.sql:693`). El procesamiento de la
bandeja se apoya en `app/services/outbox.py` y el límite de reintentos en el
parámetro `outbox.max_intentos` (`RepoTecnico/db/schema.sql:809`). En producción,
Telegram y correo **aún no tienen credenciales**: las notificaciones quedan en
estado `PENDIENTE` (hoja de hechos de verificación).

### Asistente (v2 — grupo de Telegram, F3-TG-1)

> Incremento **F3-TG-1 / DEC-TG-01…17**: el DDL añade cuatro tablas al final
> del esquema (`RepoTecnico/db/schema.sql:1343-1408`); la migración idempotente
> `scripts/migrar_tg_grupo.py:40-106` aplica el mismo DDL y siembra el grupo.
> La autorización en el grupo es **por `from.id`** (`telegram_user_id`) contra
> `asistente_grupo_miembro`, única fuente de autorización; `asistente_remitente`
> queda como registro histórico del chat privado
> (`scripts/migrar_tg_grupo.py:8-9`, `app/models/asistente_entities.py:63-99`).
> Los esquemas de entrada/salida del asistente están en
> `app/schemas/asistente.py:10-72`.

#### `asistente_grupo` — grupo de Telegram dado de alta

Propósito: identificar el grupo atendido por el bot, su central, su política de
PII y los eventos habilitados (`RepoTecnico/db/schema.sql:1346-1357`; ORM
`app/models/asistente_entities.py:47-60`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_grupo` | `bigserial` | PK, NN | Identificador interno del grupo. |
| `chat_id` | `bigint` | UQ, NN | `chat.id` de Telegram (negativo en grupos). Semilla `-5561202916` (`RepoTecnico/db/schema.sql:1348,1405-1407`). |
| `titulo` | `varchar(160)` | NN | Nombre visible. Semilla `GGTOv3-PDE` (`:1349,1406`). |
| `topic_id` | `bigint` | — | `message_thread_id` si se usa un tema del grupo (`:1350`). |
| `activo` | `boolean` | NN, `true` | El bot atiende el grupo (`:1351`). |
| `id_central` | `integer` | FK→`central(id_central)` | Central del grupo; **nullable** en el DDL (`:1352`). |
| `politica_pii` | `varchar(20)` | NN, `REFERENCIAS` | `CHECK (politica_pii IN ('NONE','REFERENCIAS'))`; la semilla elige `REFERENCIAS`, es decir **solo referencias** en el grupo (`:1353-1354,1406`). |
| `eventos_config` | `jsonb` | NN, `'{}'` | Mapa de eventos habilitados (`:1355`); la semilla siembra los cinco códigos y deja `FALLA:false` (`:1407`). |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría de alta (`:1356`). |

Semilla idempotente: `INSERT … ON CONFLICT (chat_id) DO NOTHING` con
`{"CIERRE":true,"CITA":true,"ENRUTADO":true,"DIFERIDO":true,"FALLA":false}`
(`RepoTecnico/db/schema.sql:1405-1408`).

#### `asistente_grupo_miembro` — miembro autorizado por `from.id`

Propósito: autorizar a cada usuario del grupo por su `telegram_user_id`, con
P00 propio y rol explícito (`RepoTecnico/db/schema.sql:1359-1369`; ORM
`app/models/asistente_entities.py:63-75`; salida `MiembroOut`,
`app/schemas/asistente.py:61-72`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_miembro` | `bigserial` | PK, NN | Identificador del miembro. |
| `id_grupo` | `integer` | FK→`asistente_grupo(id_grupo)`, NN | Grupo al que pertenece (`:1361`). |
| `telegram_user_id` | `bigint` | NN | `from.id` del usuario de Telegram; **no** es `chat.id` (`:1362`). |
| `p00` | `varchar(20)` | NN, `CHECK (p00 <> 'GGTOAST001')` | Operador GGTO nominado; el usuario de servicio de la auditoría **nunca** se mapea aquí (`:1363`). El DDL **no** declara FK a `usuario.p00`. |
| `rol` | `varchar(20)` | NN | Rol GGTO asignado explícitamente (`:1364`). |
| `puede_actualizar` | `boolean` | NN, `false` | Habilita escritura previa confirmación (`:1365`). |
| `activo` | `boolean` | NN, `true` | Membresía vigente (`:1366`). |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría de alta (`:1367`). |

Restricción `UNIQUE (id_grupo, telegram_user_id)`
(`RepoTecnico/db/schema.sql:1368`): un mismo `from.id` aparece una sola vez por
grupo.

#### `asistente_pending_confirm` — pendiente persistida de confirmación

Propósito: conservar la ficha en espera de `/confirmar` con vencimiento,
solicitante y confirmador (`RepoTecnico/db/schema.sql:1371-1384`; la tabla no
tiene clase ORM; la intención y la ficha se exponen en
`app/schemas/asistente.py:10-24`).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `id_pending` | `bigserial` | PK, NN | Identificador de la solicitud; se cita en `/confirmar <id_pending>`. |
| `id_grupo` | `integer` | FK→`asistente_grupo(id_grupo)`, NN | Grupo donde se solicitó (`:1373`). |
| `telegram_user_id` | `bigint` | NN | `from.id` del solicitante (`:1374`). |
| `intencion` | `varchar(20)` | NN | Intención del turno (`:1375`). |
| `ficha_json` | `jsonb` | NN, `'{}'` | Vista previa editable en espera de confirmación (`:1376`). |
| `estado` | `varchar(20)` | NN, `PENDIENTE` | `CHECK (estado IN ('PENDIENTE','CONSUMIDA','DESCARTADA','EXPIRADA'))` (`:1377-1378`). |
| `expira_en` | `timestamptz` | NN | Caducidad de la vista previa (`:1379`). |
| `solicitado_por` | `bigint` | — | `from.id` de quien pide la confirmación (`:1380`). |
| `confirmado_por` | `bigint` | — | `from.id` de quien ejecuta `/confirmar` (`:1381`). |
| `id_mensaje_preview` | `bigint` | — | `message_id` del mensaje de vista previa (`:1382`). |
| `creado_en` | `timestamptz` | NN, `now()` | Auditoría de alta (`:1383`). |

Índice único parcial
`uq_tg_pending_activa ON asistente_pending_confirm (id_grupo, telegram_user_id)
WHERE estado = 'PENDIENTE'` (`RepoTecnico/db/schema.sql:1386-1388`; verificación
en `scripts/migrar_tg_grupo.py:113`): garantiza **una sola pendiente activa por
miembro y grupo**; las filas `CONSUMIDA`/`DESCARTADA`/`EXPIRADA` no bloquean una
nueva solicitud.

#### `asistente_evento_tipo` — catálogo de eventos publicables

Propósito: catálogo de los cinco tipos de evento que `eventos_config` puede
habilitar por grupo (`RepoTecnico/db/schema.sql:1395-1403`; semilla también en
`scripts/migrar_tg_grupo.py:90-100`; **sin clase ORM**).

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `codigo` | `varchar(40)` | PK, NN | Código del evento, usado como clave de `asistente_grupo.eventos_config` (`:1396,1405-1407`). |
| `descripcion` | `varchar(160)` | — | Etiqueta legible del evento (`:1397`). |

Catálogo sembrado con `INSERT … ON CONFLICT (codigo) DO NOTHING`
(`RepoTecnico/db/schema.sql:1399-1403`):

| `codigo` | `descripcion` |
|---|---|
| `CIERRE` | Caso cerrado |
| `CITA` | Cita agendada |
| `ENRUTADO` | Caso enrutado |
| `DIFERIDO` | Caso diferido |
| `FALLA` | Falla masiva |

No hay FK desde `asistente_grupo.eventos_config`: la pertenencia se resuelve
por clave JSON, no por integridad referencial (`RepoTecnico/db/schema.sql:1355,1395-1407`).

#### `asistente_sesion` — extensión del historial de turnos

La tabla existente (`RepoTecnico/db/schema.sql:1310-1324`; ORM
`app/models/asistente_entities.py:19-44`) conserva su columna
`canal varchar(20) NOT NULL DEFAULT 'PANEL'` (`:1313`). F3-TG-1 amplía el
dominio de ese canal y añade tres columnas de trazabilidad:

| Campo | Tipo | Clave / Nulo | Descripción |
|---|---|---|---|
| `canal` | `varchar(20)` | NN, `PANEL` | Acepta **`PANEL`, `TELEGRAM` y `TELEGRAM_GRUPO`**; el DDL no impone `CHECK`, pero el ORM lo documenta y el esquema Pydantic lo valida con el patrón `^(PANEL\|TELEGRAM\|TELEGRAM_GRUPO)$` (`:1313`, `app/models/asistente_entities.py:26`, `app/schemas/asistente.py:14`). |
| `id_grupo` | `integer` | FK→`asistente_grupo(id_grupo)` | Grupo del turno (`:1390-1391`; `app/schemas/asistente.py:22,42`). |
| `mensaje_id` | `bigint` | — | `message_id` del mensaje de Telegram que originó el turno (`:1392`; `app/schemas/asistente.py:23,43`). |
| `telegram_user_id` | `bigint` | — | `from.id` del remitente en el grupo (`:1393`; `app/schemas/asistente.py:24,44`). |

`TurnoEntrada`/`TurnoOut` exponen las tres columnas nuevas y el canal ampliado
(`app/schemas/asistente.py:10-44`), y `GET /api/v1/asistente/sesiones` filtra
`canal` por los tres valores (`app/api/routes_asistente.py:93`).

## Campos PII

### inventario y clasificación (RNF-18)

RNF-18 exige «inventario y clasificación de PII; minimización; retención por
entidad; enmascaramiento de teléfono, dirección y serial para roles no
autorizados» (`RepoTecnico/requerimientos.md:197`). El inventario verificado
sobre el DDL es:

| Tabla | Campos con PII | Clasificación propuesta |
|---|---|---|
| `caso` | `telefono`, `nombre_cliente`, `direccion`, `persona_reporta`, `contacto_cliente`, `telefono_oficina`, `telefono_movil`, `serial`, `informacion` (texto libre) | Confidencial |
| `identificador_pago` | `numero` (70\*), `nombre_titular`, `direccion_principal` **(D-89)** | Confidencial; el TÉCNICO ve el titular **enmascarado** (`RepoTecnico/requerimientos.md:250`) |
| `tecnico` | `cedula`, `telefono`, `correo`, `nombre`, `apellido` | Confidencial (personal interno) |
| `usuario` | `correo`, `clave_hash` (secreto de autenticación) | Restringido |
| `solicitante` | `nombre`, `contacto` | Confidencial |
| `actividad` | `reporte_corto` (texto libre), `latitud`, `longitud` | Confidencial (geolocalización) |
| `evidencia` | `ruta_local`, `ruta_remota`, `latitud`, `longitud`, `fecha_hora`, `serial_imagen` | Confidencial (imagen + ubicación) |
| `notificacion` | `destinatario`, `cuerpo` | Confidencial |
| `asistente_grupo` | `chat_id`, `titulo` (identificadores del grupo) | Interno; `politica_pii` restringe el contenido publicado a `NONE`/`REFERENCIAS` (`RepoTecnico/db/schema.sql:1348-1354`) |
| `asistente_grupo_miembro` | `telegram_user_id` (`from.id`), `p00` | Confidencial (identidad del operador en el grupo; `RepoTecnico/db/schema.sql:1362-1363`) |
| `asistente_pending_confirm` | `telegram_user_id`, `solicitado_por`, `confirmado_por`, `ficha_json` (texto libre) | Confidencial (`RepoTecnico/db/schema.sql:1374-1376,1380-1382`) |
| `asistente_sesion` | `telegram_user_id`, `texto_entrada`, `ficha_json`, `respuesta` | Confidencial (`RepoTecnico/db/schema.sql:1316,1319-1320,1393`) |
| `auditoria` | `datos_antes`, `datos_despues`, `ip`, `usuario` | Restringido |
| `dispositivo_seguridad` | `palabras_hash`, `clave_privada_ref`, `documento_cifrado` | Secreto (sin PII en claro) |
| `falla_masiva` | `descripcion`, `planificacion`, `reporte_simple` (pueden citar direcciones) | Interno |

Estado de la minimización y el enmascaramiento:
`schema.sql` no cifra columnas a nivel de base (el cifrado en reposo depende de
CMEK, pendiente según D-26); la bandera `usuario.bloqueo_cliente`
(`RepoTecnico/db/schema.sql:187`) está prevista para «ocultar datos del
cliente», pero **no se encontró código de enmascaramiento** en `app/`
(búsqueda de `mask`/`enmascar` sin resultados): **pendiente de confirmar** su
implementación. El diccionario de origen describe `clave_hash` como
«bcrypt/argon2» (`RepoTecnico/diccionario_datos.md:137`); el algoritmo real es **Argon2id**
(`app/core/security.py:16-25`).

### retención por entidad (requerimientos.md:212-225)

| Entidad | Contiene PII | Retención propuesta | Acción al vencer |
|---|---|---|---|
| `caso` | Sí | 5 años | Anonimizar y archivar |
| `actividad` | Sí | 5 años | Anonimizar |
| `evidencia` | Sí | 2 años | Eliminar imagen y metadatos |
| `auditoria` | Sí | 3 años | Archivar sin PII |
| `notificacion` | Sí | 1 año | Eliminar |
| `solicitante` | Sí | 5 años | Anonimizar |
| `identificador_pago` | Sí (`numero`, `nombre_titular`, `direccion_principal`) | Mientras existan casos enlazados (`ON DELETE RESTRICT`) | Revisar antes de dar de baja la ficha |
| `dispositivo_seguridad` | No (hashes) | Mientras la cuenta esté activa | Eliminar con la cuenta |
| `inventario_movimiento` / `orden_material` (v2) | No | 5 años | Archivar |

Los plazos son **propuesta** y deben validarse con CANTV y asesoría legal
(`RepoTecnico/requerimientos.md:225`). Para la v1, el riesgo aceptado D-26
indica que la instancia compartida no cumple RNF-16/SSL obligatorio y que **no
se cargan datos reales de producción** hasta que exista respaldo
(`RepoTecnico/requerimientos.md:206-210`).

## Fuentes

### `RepoTecnico/diccionario_datos.md`

Documento de Fase 1 (Borrador v0.2, «sujeto a validación») con 33 entidades
listadas en su inventario (`RepoTecnico/diccionario_datos.md:36-70`) y el mapeo posicional
del CSV de 80 columnas a 49 campos destino (`RepoTecnico/diccionario_datos.md:230-297`).
Aporta la justificación funcional de cada entidad, los códigos de requerimiento
asociados y la sección de dudas abiertas (`RepoTecnico/diccionario_datos.md:492-506`).

### `RepoTecnico/db/schema.sql`

Fuente normativa de la estructura física: 41 tablas del baseline documentado
más 4 tablas de F3-TG-1 (`RepoTecnico/db/schema.sql:1343-1408`), 2 extensiones,
4 funciones (`set_actualizado_en`, `generar_id_averia_ref`, `app_central_actual`
y `fn_caso_reparacion_a_referido`), 1 secuencia
(`seq_caso_ref`), 3 políticas RLS (`p_caso_central`, `p_despacho_central`,
`p_ip_central`), **15 tablas** con disparador `actualizado_en` más el disparador
`trg_caso_reparacion_a_referido` y las semillas idempotentes
(`RepoTecnico/db/schema.sql:18-1408`). Es el archivo que se aplica
con `psql "$DATABASE_URL" -v ON_ERROR_STOP=1 -f RepoTecnico/db/schema.sql`
(`RepoTecnico/db/schema.sql:12-15`).

### F3-TG-1 — asistente en grupo de Telegram

Fuentes de la extensión v2, además del DDL:

| Fuente | Qué aporta |
|---|---|
| `scripts/migrar_tg_grupo.py:1-26,40-106` | Migración idempotente (simulación por defecto, `--aplicar`/`--si`, transacción única, verificación y log). |
| `scripts/migrar_tg_grupo.py:108-120` | Consulta de verificación: tablas, `uq_tg_pending_activa`, columna `telegram_user_id`, 5 eventos y grupo semilla. |
| `app/models/asistente_entities.py:19-99` | Modelos SQLAlchemy de sesión, grupo, miembro y remitente; anotación de `canal` y las 3 columnas nuevas. |
| `app/schemas/asistente.py:10-72` | `TurnoEntrada`/`TurnoOut` (canal ampliado y trazabilidad), `GrupoOut`, `MiembroOut`. |

> **Aviso sobre las referencias de línea.** D-89 insertó `identificador_pago`
> (`:288-304`) y desplazó en ~22 líneas todo el DDL posterior; D-73/D-81 añadieron
> cuatro tablas. F3-TG-1 se añadió al final del archivo (`:1343-1408`) y **no**
> desplaza las referencias anteriores. Las referencias `:nnn` de este manual
> están actualizadas a la revisión D-89…D-94 salvo las de secciones no tocadas
> por estos ciclos, donde pueden apuntar a una línea anterior del mismo archivo.

### Cobertura del ORM (`app/models/`)

El ORM mapea **36 de las 41 tablas del baseline** mediante 9 módulos, a los que
F3-TG-1 añade un décimo (`app/models/__init__.py:1-6`):
`asistente_entities.py` (asistente_sesion, asistente_remitente, asistente_grupo,
asistente_grupo_miembro — `app/models/asistente_entities.py:19-99`; **sin modelo**
`asistente_pending_confirm` ni `asistente_evento_tipo`),
`entities.py` (rol, central, tecnico, usuario,
dispositivo_seguridad, **auditoria** —D-67—, **actividad** y **evidencia**),
`caso_entities.py` (ingesta_lote, caso, caso_estado_hist),
`config_entities.py` (sector, sector_direccion, flota, herramienta, cuadrilla,
cuadrilla_tecnico, cuadrilla_herramienta, causa, catalogo_metodo, configuracion),
`despacho_entities.py` (despacho, despacho_caso, cuadrilla_sector_dia,
notificacion, falla_masiva), `especiales_entities.py` (solicitante,
caso_especial, cita, seguimiento), `insumos_entities.py` (orden_material),
**`pago_entities.py` (`IdentificadorPago`, D-89 — `app/models/pago_entities.py:25-43`)**,
`mensaje_entities.py` (mensaje, mensaje_destino) y `sync_entities.py`
(sync_log, sync_check). Las **cinco tablas del baseline sin modelo ORM** son
`incidente`, `sincronizacion`, `insumo`, `orden_material_detalle` e
`inventario_movimiento`; se suman `asistente_pending_confirm` y
`asistente_evento_tipo`, que solo existen en el DDL. El DDL local las define,
pero no se consultó el esquema desplegado ni se verificó el uso de cada tabla en
producción.

### Divergencias detectadas

| # | Tema | `diccionario_datos.md` | Implementación real | Referencia |
|---|---|---|---|---|
| 1 | Tipo de `despacho.id_despacho` | `serial` | `bigserial` | `RepoTecnico/diccionario_datos.md:368` vs `RepoTecnico/db/schema.sql:466` |
| 2 | Tipo de `cita.id_cita` | `serial` | `bigserial` | `RepoTecnico/diccionario_datos.md:351` vs `RepoTecnico/db/schema.sql:446` |
| 3 | Hash de clave | «bcrypt/argon2» | Argon2id | `RepoTecnico/diccionario_datos.md:137` vs `app/core/security.py:16-25` |
| 4 | Dominios de `catalogo_metodo` | `CIERRE`/`ENRUTE`/`DIFERIDO` | Incluye `CONTACTO` | `RepoTecnico/diccionario_datos.md:456` vs `RepoTecnico/db/schema.sql:90-91` |
| 5 | Códigos de `rol` | `SUPERVISOR`, `TECNICO`, `ADMIN` | Además `SUPER` (bypass total) | `RepoTecnico/diccionario_datos.md:149` vs `RepoTecnico/db/schema.sql:872-877`, `app/api/deps.py:20,65` |
| 6 | Columna `actividad.metodo` | Listada como `varchar(20)` | No existe; el método se referencia con `id_metodo` (FK) | `RepoTecnico/diccionario_datos.md:417-418` vs `RepoTecnico/db/schema.sql:546-547` |
| 7 | `cita.estado` | Sin `CANCELADA` | Incluye `CANCELADA` | `RepoTecnico/diccionario_datos.md:356` vs `RepoTecnico/db/schema.sql:453-454` |
| 8 | `caso_especial.estado` | Sin enumerado | `CHECK` con 4 estados | `RepoTecnico/diccionario_datos.md:337` vs `RepoTecnico/db/schema.sql:413-414` |
| 9 | Nº de columnas de `caso` | «49 campos destino» (mapeo CSV) | **64** columnas físicas (63 antes de D-89) | `diccionario_datos.md:8,238` vs `RepoTecnico/db/schema.sql:308-387`, `app/models/caso_entities.py:48` |
| 10 | Tipo de `ingesta_lote.fecha_archivo` | No precisado | `date` en DDL; `DateTime` en el ORM | `RepoTecnico/db/schema.sql:270` vs `app/models/caso_entities.py:28` |
| 11 | Longitud de `caso.extra` | No precisada | `varchar(120)` en DDL; `String(40)` en el ORM | `RepoTecnico/db/schema.sql:367` vs `app/models/caso_entities.py:98` |
| 12 | Disparador de `dispositivo_seguridad` | No aplica | Tiene `actualizado_en` pero sin disparador | `RepoTecnico/db/schema.sql:594` vs `RepoTecnico/db/schema.sql:848-864` |
| 13 | `caso.telefono` | Teléfono del cliente | **Alias legado** del identificador de pago: solo contiene un `70\*`; el contacto vive en `contacto_cliente` | `RepoTecnico/diccionario_datos.md` vs `RepoTecnico/db/schema.sql:324-325,344` y `app/services/pagos.py:100-151` |
| 14 | `caso.tipo_caso` | `AVERIA`/`REPARACION`/`CONSTRUCCION` | Incorpora **`REFERIDO`** (D-89/D-90) | `RepoTecnico/diccionario_datos.md` vs `RepoTecnico/db/schema.sql:315-316` y `app/schemas/casos.py:22` |
| 15 | Nº de columnas de `caso` | «63 columnas» (docstring del ORM) | **64** físicas tras añadir `id_pago` (D-89) | `app/models/caso_entities.py:48` vs `RepoTecnico/db/schema.sql:308-387` |
| 16 | Clave del `PATCH /casos/{id}/contacto` | La APK D-93 envía **`contacto`** y espera que un `70\*` se registre como identificador del caso | El backend solo acepta `direccion` y `telefono`, y **mantiene** la validación de series `700/701/702` | `app_movil/lib/features/casos/operaciones_service.dart:352-378` vs `app/schemas/casos.py:244-264` |
| 17 | Columna de trazabilidad del turno en grupo | El diccionario v2 propone `id_grupo_mensaje` | La implementación usa **`mensaje_id`** | `RepoTecnico/diccionario_datos_v2_telegram_grupo.md:10` vs `RepoTecnico/db/schema.sql:1392` y `app/schemas/asistente.py:23` |
| 18 | Política de PII del grupo | Propuesta con tres valores (`NONE`, `REFERENCIAS`, `COMPLETO`) | El DDL solo admite **`NONE`** y **`REFERENCIAS`** | `RepoTecnico/diccionario_datos_v2_telegram_grupo.md:27` vs `RepoTecnico/db/schema.sql:1353-1354` |

Las divergencias 10 y 11 son de **mapeo ORM**, no del DDL: al no usar migraciones
Alembic en el baseline actual, un `DateTime` sobre una columna `date` puede
producir conversiones implícitas de zona horaria. Se recomienda alinear el
modelo con el DDL o versionar la migración correspondiente; queda **pendiente de
confirmar** cuál de los dos es la intención definitiva.
