# Índice de Manuales — GGTO (Fase 5)

Documentación completa del sistema GGTO (CANTV C.A., Central Francisco Salias).

> **Actualización 2026-11-27:** revisión del conjunto completo tras el ciclo
> `F3-TG-1/2/3` (asistente con IA en el grupo de Telegram) y el despliegue
> `ggto-web:v111`. Los manuales de implantación, despliegue, operación,
> diccionario, diagrama relacional y APK reflejan la autorización por `from.id`,
> los nuevos endpoints `/api/v1/asistente/grupos`, las 4 tablas v2 y la APK
> `1.15.26+51` publicada en `/apk/`. La edición HTML/PDF se regenera desde
> `docs/Manuales/` con `docs/Manuales/_build/` (25 HTML y 25 PDF, 419 páginas,
> verificación sin hallazgos) y se sincronizó en `app/web/public/manual/`.
>
> **Pendiente de publicación (30/11/2026):** la imagen `ggto-web:v110` con esta
> Ayuda actualizada está construida en Artifact Registry, pero `gcloud run
> services replace` fue rechazado con `BILLING_DISABLED` en el proyecto
> `ggto-prod-txblvento2` (695669822281). Producción sigue sirviendo `v111`.
> Para publicar: habilitar facturación en ese proyecto y repetir el replace.

- **Manuales técnicos** (`RepoTecnico/Manuales/`): fieles al código real, con
  referencias `ruta:línea`, para el equipo de desarrollo y operación.
- **Manuales literales** (`docs/Manuales/`): el mismo árbol, en lenguaje sencillo,
  para técnicos de campo, supervisores y administradores.
- **Imágenes** (`docs/imagenes/`): diagramas e infografías (SVG + PNG).
- **PDF descargables** (`docs/Manuales/pdf/`): versión imprimible de cada manual.
- **Ayuda en la plataforma**: sección **AYUDA** de la SPA (`/ayuda`).

---

## 1. Manuales técnicos

| Tema | Manual | Título |
|---|---|---|
| `00-General` | `01-aviso-legal.md` | Aviso legal del proyecto |
| `01-Tecnologia` | `01-plataforma.md` | Plataforma GGTO — Visión general y arquitectura |
| `01-Tecnologia` | `02-stack-backend.md` | Stack del backend GGTO |
| `01-Tecnologia` | `03-stack-frontend.md` | Stack del frontend GGTO (SPA React) |
| `02-Dependencias` | `01-backend.md` | Dependencias del backend GGTO |
| `02-Dependencias` | `02-frontend.md` | Dependencias del frontend GGTO |
| `03-Implementacion` | `01-autenticacion-y-rbac.md` | Manual de implementación: autenticación y RBAC |
| `03-Implementacion` | `02-configuracion.md` | Manual de implementación: módulo CONFIGURACIÓN |
| `03-Implementacion` | `03-ingesta-csv.md` | Manual técnico — Ingesta del archivo diario de averías (CSV) |
| `03-Implementacion` | `04-panel-y-casos.md` | Manual técnico — Panel y gestión de casos |
| `03-Implementacion` | `05-despacho.md` | 05 — Despacho diario (módulo DESPACHO) |
| `03-Implementacion` | `06-seguimiento-especiales-agenda.md` | 06 — Seguimiento, casos especiales y agenda |
| `03-Implementacion` | `07-monitoreo-y-reportes.md` | Manual técnico — Monitoreo y reportes (GGTO, Ciclo 7) |
| `03-Implementacion` | `08-alertas-telegram-mcp.md` | Manual técnico — Alertas, Telegram y MCP (GGTO, Ciclo 9) |
| `03-Implementacion` | `09-api-endpoints.md` | API de GGTO — Inventario de Endpoints |
| `03-Implementacion` | `10-sincronizacion-mensajeria-panel.md` | Sincronización, mensajería interna y panel de gestión diaria (D-81) |
| `03-Implementacion` | `11-apk-tecnico-campo.md` | La APK del técnico: contenido local, progreso de sincronización, sección Usuario y falla masiva de campo (D-82) |
| `04-Despliegue` | `01-entornos-y-variables.md` | Manual de Entornos y Variables — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `02-cloud-run-y-cloud-sql.md` | Manual de Cloud Run y Cloud SQL — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `03-scripts-gcp.md` | Manual de scripts de aprovisionamiento GCP — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `04-pruebas-y-ci.md` | Manual de pruebas y CI — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `05-Diccionario-de-Datos` | `01-entidades.md` | Diccionario de Datos — Entidades de la base GGTO |
| `06-Diagrama-Relacional` | `01-diagrama-er.md` | Diagrama Entidad-Relación — Modelo de datos GGTO |
| `07-Operacion` | `01-operacion-y-mantenimiento.md` | Manual de Operación y Mantenimiento — GGTO |
| `07-Operacion` | `02-seguridad-y-privacidad.md` | Manual de Seguridad y Privacidad — GGTO |

---

## 2. Manuales literales

| Tema | Manual | Título |
|---|---|---|
| `00-General` | `01-aviso-legal.md` | Aviso legal del proyecto |
| `01-Tecnologia` | `01-plataforma.md` | Plataforma GGTO — Visión general y arquitectura |
| `01-Tecnologia` | `02-stack-backend.md` | Stack del backend GGTO |
| `01-Tecnologia` | `03-stack-frontend.md` | Stack del frontend GGTO (SPA React) |
| `02-Dependencias` | `01-backend.md` | Dependencias del backend GGTO |
| `02-Dependencias` | `02-frontend.md` | Dependencias del frontend GGTO |
| `03-Implementacion` | `01-autenticacion-y-rbac.md` | Manual de implementación: autenticación y RBAC |
| `03-Implementacion` | `02-configuracion.md` | Manual de implementación: módulo CONFIGURACIÓN |
| `03-Implementacion` | `03-ingesta-csv.md` | Manual técnico — Ingesta del archivo diario de averías (CSV) |
| `03-Implementacion` | `04-panel-y-casos.md` | Manual técnico — Panel y gestión de casos |
| `03-Implementacion` | `05-despacho.md` | 05 — Despacho diario (módulo DESPACHO) |
| `03-Implementacion` | `06-seguimiento-especiales-agenda.md` | 06 — Seguimiento, casos especiales y agenda |
| `03-Implementacion` | `07-monitoreo-y-reportes.md` | Manual técnico — Monitoreo y reportes (GGTO, Ciclo 7) |
| `03-Implementacion` | `08-alertas-telegram-mcp.md` | Manual técnico — Alertas, Telegram y MCP (GGTO, Ciclo 9) |
| `03-Implementacion` | `09-api-endpoints.md` | API de GGTO — Inventario de Endpoints |
| `03-Implementacion` | `10-sincronizacion-mensajeria-panel.md` | Sincronización, mensajería interna y panel de gestión diaria (D-81) |
| `03-Implementacion` | `11-apk-tecnico-campo.md` | La app del técnico: lo que cambió (D-82) |
| `04-Despliegue` | `01-entornos-y-variables.md` | Manual de Entornos y Variables — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `02-cloud-run-y-cloud-sql.md` | Manual de Cloud Run y Cloud SQL — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `03-scripts-gcp.md` | Manual de scripts de aprovisionamiento GCP — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `04-Despliegue` | `04-pruebas-y-ci.md` | Manual de pruebas y CI — GGTO (CANTV, Central Francisco Salias / Área 4) |
| `05-Diccionario-de-Datos` | `01-entidades.md` | Diccionario de Datos — Entidades de la base GGTO |
| `06-Diagrama-Relacional` | `01-diagrama-er.md` | Diagrama Entidad-Relación — Modelo de datos GGTO |
| `07-Operacion` | `01-operacion-y-mantenimiento.md` | Manual de Operación y Mantenimiento — GGTO |
| `07-Operacion` | `02-seguridad-y-privacidad.md` | Manual de Seguridad y Privacidad — GGTO |

---

## 3. Cómo regenerar

```bash
cd docs/Manuales/_build
python3 generar.py            # Markdown -> HTML estilizado
node exportar_pdf.mjs         # HTML -> PDF (Playwright/Chromium)
python3 verificar_pdf.py      # comprueba páginas, índice y anclas
./sincronizar_manual.sh       # copia HTML/PDF/imágenes a app/web/public/manual
cd ../../../app/web && npm run build
```

El índice de la sección AYUDA (`app/web/src/pages/Ayuda.tsx`) se deriva de los
encabezados de `docs/Manuales/**`; si se agregan o renombran manuales hay que
regenerarlo.
