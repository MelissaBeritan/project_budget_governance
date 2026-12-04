# Budget Governance by Project

[![Odoo](https://img.shields.io/badge/Odoo-18.0-875A7B)](https://www.odoo.com/)
[![License: AGPL-3](https://img.shields.io/badge/License-AGPL--3-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-24%20passing-brightgreen)](project_budget_governance/tests/test_budget.py)

<img src="project_budget_governance/static/description/icon.png" alt="Budget Governance icon" width="96" align="right"/>

Módulo de Odoo 18 para **gobernar el presupuesto de cada proyecto**: planificar cuánto
se puede gastar, controlar lo comprometido y lo ejecutado, aprobar cambios y bloquear
operaciones cuando el presupuesto llega a su límite.

No es un CRUD de presupuestos: conecta compras, facturación de proveedor, contabilidad
analítica, seguridad multi-compañía, alertas y reportería en un solo flujo.

> **Rama `18.0`:** contiene únicamente el módulo y su documentación mínima, que es lo
> que necesita Odoo Apps Store. La documentación de arquitectura, decisiones, seguridad,
> CI, Docker y la guía de publicación están en la rama
> [`main`](https://github.com/MelissaBeritan/project_budget_governance/tree/main).

## Qué resuelve

| Problema | Solución |
|---|---|
| El presupuesto vive en una hoja de cálculo y nadie lo controla | Presupuesto por proyecto y periodo, con líneas por cuenta analítica |
| No se sabe cuánto está comprometido antes de facturar | Comprometido = pedidos confirmados pendientes de facturar |
| El ejecutado se duplica o se cuenta mal con rectificativas | Ejecutado = facturas y rectificativas publicadas, con signo |
| Cualquiera puede gastar sin límite | Bloqueo configurable al alcanzar el umbral de consumo |
| Los cambios de alcance se aprueban por correo | Órdenes de cambio con flujo de aprobación y trazabilidad |
| Los usuarios ven presupuestos de otras compañías | Regla de compañía **y** participante en una sola regla |
| No hay visibilidad global | Cockpit OWL, actividades y reporte PDF con desviaciones |

## Características

- **Presupuestos por proyecto y periodo** (`project.budget`) con estados
  `draft → submitted → approved → canceled`.
- **Líneas por cuenta analítica** (`project.budget.line`) con planificado,
  comprometido, ejecutado y disponible.
- **Totales almacenados** (`store=True`) para ordenar y agrupar, refrescados por hooks
  de compras y contabilidad, más un cron diario como red de seguridad.
- **Comprometido** desde pedidos de compra `purchase`/`done`, convertido a la moneda de
  la compañía, descontando la parte ya facturada.
- **Ejecutado** desde facturas de proveedor y rectificativas publicadas, usando el
  `balance` con signo.
- **Bloqueo de sobregiro configurable** al confirmar pedidos, publicar facturas o
  modificar líneas confirmadas/publicadas. Las rectificativas nunca se bloquean.
- **Órdenes de cambio** con aprobación, rechazo, reset y bloqueo de edición aprobada.
- **Seguridad multi-compañía**: usuario ve solo presupuestos de su compañía donde es
  participante; manager ve toda su compañía.
- **Cockpit OWL** con KPIs, listado y barras de consumo.
- **Reporte PDF** con líneas, barras, análisis de desviaciones, órdenes de cambio,
  totales y firmas.
- **Actividades** automáticas al superar el umbral de alerta y el de bloqueo.
- **Datos demo**, **traducción al español** y **24 pruebas automatizadas**.
- **Migraciones** para bases existentes (`18.0.1.1.0`, `18.0.1.2.0`, `18.0.1.3.0`,
  `18.0.1.4.0`).

## Requisitos

- Odoo 18.0.
- Módulos estándar: `project`, `purchase`, `account`, `analytic`, `mail` y `web`.
- Sin dependencias Python externas.

## Instalación

```bash
git clone --branch 18.0 https://github.com/MelissaBeritan/project_budget_governance.git
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -i project_budget_governance --stop-after-init
```

En Odoo 18 los datos demo se cargan por defecto al instalar; usa
`--without-demo=all` si no los quieres.

Para actualizar un módulo ya instalado:

```bash
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -u project_budget_governance --stop-after-init
```

## Configuración

**Ajustes → Presupuestos → Control de consumo** (por compañía):

| Ajuste | Campo | Default |
|---|---|---|
| Umbral de alerta | `budget_alert_threshold` | 80 % |
| Umbral de bloqueo | `budget_block_threshold` | 100 % |
| Bloquear sobregiro | `budget_block_overrun` | Sí |

El bloqueo se evalúa **después** de aplicar el cambio. Si el consumo queda en el
umbral (por defecto 100 %), la operación se bloquea: siempre debe quedar margen. Las
rectificativas de proveedor se permiten siempre porque reducen el ejecutado.

Para escribir la **distribución analítica** en las líneas de compra, el usuario necesita
el grupo estándar **Analytic Accounting** (`analytic.group_analytic_accounting`). El
campo lo aporta Odoo 18 y este módulo lo lee para actualizar el presupuesto.

## Uso

1. Ir a **Budget Governance → Project Budget** y crear un presupuesto.
2. Añadir líneas con importe planificado y cuenta analítica.
3. Enviar a aprobación; un **Budget Manager** aprueba o rechaza.
4. Con el presupuesto aprobado se pueden crear órdenes de cambio.
5. Consultar **Budget Governance → Cockpit** para ver KPIs y consumo.
6. El comprometido y el ejecutado se refrescan al confirmar pedidos, publicar facturas,
   cambiarlas de estado o modificar sus líneas.
7. Si el consumo llega al umbral de bloqueo, Odoo impide seguir operando hasta aprobar
   una orden de cambio que amplíe el presupuesto.

## Seguridad

| Rol | Alcance | Puede |
|---|---|---|
| **Budget User** | Su compañía **y** presupuestos donde es participante | Crear/editar presupuestos y órdenes; no borrar |
| **Budget Manager** | Toda su compañía | Todo lo anterior + aprobar, rechazar, cancelar y borrar |
| **Ajustes** | Administrador del sistema | Configurar umbrales y bloqueo por compañía |

La regla de compañía y participante está en una **sola** regla con `AND`. En Odoo 18
las reglas de grupo se combinan con `OR`; separarlas ampliaría el acceso en lugar de
restringirlo.

## Pruebas

```bash
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -u project_budget_governance --test-enable \
  --test-tags /project_budget_governance --stop-after-init
```

Las 24 pruebas cubren totales, órdenes de cambio, bloqueo de líneas, comprometido,
factura y rectificativa, límites exactos (99.99 %, 100 %, sobregiro), edición de líneas
confirmadas/publicadas, filtro por periodo, distribución analítica con cuentas del mismo
plan y de planes distintos, reglas de participante/manager/multi-compañía, cron de
actividades y render del reporte.

## Odoo Apps Store

- **URL para registrar:** `ssh://git@github.com/MelissaBeritan/project_budget_governance.git#18.0`
- **Carpeta del módulo:** `project_budget_governance/`
- **Icono:** `project_budget_governance/static/description/icon.png` (256 × 256)
- **Ficha de la tienda:** `project_budget_governance/static/description/index.html`
- **Licencia:** AGPL-3
- **Versión:** `18.0.1.4.0`

El repositorio debe ser **público**. La guía completa de publicación, con metadatos y
checklist, está en
[`main/docs/appstore_submission.md`](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/appstore_submission.md).

## Documentación completa

La rama [`main`](https://github.com/MelissaBeritan/project_budget_governance/tree/main)
conserva el portafolio completo:

- [Arquitectura](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/architecture.md)
- [Decisiones de diseño](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/decisions.md)
- [Seguridad](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/security.md)
- [Guía de Odoo Apps Store](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docs/appstore_submission.md)
- [CI](https://github.com/MelissaBeritan/project_budget_governance/blob/main/.github/workflows/ci.yml)
- [Docker Compose](https://github.com/MelissaBeritan/project_budget_governance/blob/main/docker-compose.yml)
- [Makefile](https://github.com/MelissaBeritan/project_budget_governance/blob/main/Makefile)

## Licencia

AGPL-3. Ver [`LICENSE`](LICENSE).
