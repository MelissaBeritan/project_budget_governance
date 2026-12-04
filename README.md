# Budget Governance by Project

[![CI](https://github.com/MelissaBeritan/project_budget_governance/actions/workflows/ci.yml/badge.svg)](https://github.com/MelissaBeritan/project_budget_governance/actions/workflows/ci.yml)
[![Odoo](https://img.shields.io/badge/Odoo-18.0-875A7B)](https://www.odoo.com/)
[![License: AGPL-3](https://img.shields.io/badge/License-AGPL--3-blue.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-24%20passing-brightgreen)](project_budget_governance/tests/test_budget.py)

<img src="project_budget_governance/static/description/icon.png" alt="Budget Governance icon" width="96" align="right"/>

Módulo de Odoo 18 para **gobernar el presupuesto de cada proyecto**: planificar cuánto
se puede gastar, controlar lo comprometido y lo ejecutado, aprobar cambios y bloquear
operaciones cuando el presupuesto llega a su límite.

No es un CRUD de presupuestos: conecta compras, facturación de proveedor, contabilidad
analítica, seguridad multi-compañía, alertas y reportería en un solo flujo.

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
- **Migraciones** para bases existentes (`18.0.1.1.0`, `18.0.1.2.0`, `18.0.1.3.0`, `18.0.1.4.0`).

## Arquitectura

```mermaid
flowchart LR
    PO[Pedidos de compra] -->|confirmar / editar / borrar| Hooks[Modelos extendidos]
    AM[Facturas y rectificativas] -->|publicar / cancelar / editar| Hooks
    Hooks -->|recalcula solo cuentas afectadas| Budget[project.budget]
    Budget --> Cockpit[Cockpit OWL]
    Budget --> Report[Reporte PDF]
    Cron[Cron diario] -->|red de seguridad| Budget
    Cron --> Activities[Actividades]
    Settings[Ajustes por compañía] --> Budget
```

Los hooks viven en `purchase.order`, `purchase.order.line`, `account.move` y
`account.move.line`. Invalidan las líneas afectadas, recalculan los totales
almacenados y, cuando corresponde, validan el umbral de bloqueo.

## Modelo de datos

```mermaid
erDiagram
    PROJECT ||--o{ PROJECT_BUDGET : tiene
    PROJECT_BUDGET ||--o{ PROJECT_BUDGET_LINE : contiene
    PROJECT_BUDGET ||--o{ PROJECT_BUDGET_CHANGE_ORDER : solicita
    ACCOUNT_ANALYTIC_ACCOUNT ||--o{ PROJECT_BUDGET_LINE : clasifica
    RES_COMPANY ||--o{ PROJECT_BUDGET : posee

    PROJECT_BUDGET {
        char name
        date date_from
        date date_to
        selection state
        monetary total_planned
        monetary total_committed
        monetary total_actual
        monetary total_available
        float consumed_pct
    }
    PROJECT_BUDGET_LINE {
        char name
        monetary planned_amount
        monetary committed_amount
        monetary actual_amount
        monetary available_amount
    }
    PROJECT_BUDGET_CHANGE_ORDER {
        text description
        monetary amount
        selection state
    }
```

## Seguridad

| Rol | Alcance | Puede |
|---|---|---|
| **Budget User** | Su compañía **y** presupuestos donde es participante | Crear/editar presupuestos y órdenes; no borrar |
| **Budget Manager** | Toda su compañía | Todo lo anterior + aprobar, rechazar, cancelar y borrar |
| **Ajustes** | Administrador del sistema | Configurar umbrales y bloqueo por compañía |

La regla de compañía y participante está en una **sola** regla con `AND`. En Odoo 18
las reglas de grupo se combinan con `OR`; separarlas ampliaría el acceso en lugar de
restringirlo.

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

## Instalación rápida con Docker

```bash
git clone https://github.com/MelissaBeritan/project_budget_governance.git
cd project_budget_governance
cp .env.example .env   # opcional: cambia credenciales y puerto
docker compose up -d
```

Abrir <http://localhost:8069> (o el valor de `ODOO_PORT` en `.env`) y crear una base
de datos, o usar la base `odoo` que el servicio instala con el módulo y los datos demo.
Para ver los logs:

```bash
docker compose logs -f odoo
```

## Instalación desde código

```bash
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -i project_budget_governance --stop-after-init
```

En Odoo 18 los datos demo se cargan por defecto al instalar; usa
`--without-demo=project_budget_governance` si no los quieres.

Para actualizar un módulo ya instalado:

```bash
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -u project_budget_governance --stop-after-init
```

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

## Pruebas y CI

```bash
# Local
odoo-bin -d <base_de_datos> \
  --addons-path=<ruta_addons>,/ruta/a/project_budget_governance \
  -u project_budget_governance --test-enable \
  --test-tags /project_budget_governance --stop-after-init

# Docker, base limpia (los datos demo se cargan por defecto en Odoo 18)
make docker-test
```

Las 24 pruebas cubren:

- totales, orden de cambio aprobada y bloqueo de líneas;
- comprometido, factura y rectificativa;
- límites exactos (99.99 %, 100 %, sobregiro) en pedidos y facturas;
- edición de líneas confirmadas/publicadas;
- filtro por periodo;
- distribución analítica con cuentas del mismo plan y de planes distintos;
- reglas de participante, manager y multi-compañía;
- cron de actividades y render del reporte.

El workflow de GitHub Actions (`/.github/workflows/ci.yml`) se ejecuta en la rama
`18.0`, valida lint y traducción, hace una **instalación limpia sin datos demo** (el
escenario del App Store) y ejecuta las pruebas. Después valida una segunda instalación
con datos demo para comprobar `demo/budget_demo.xml`.

## Decisiones de diseño

- **Totales almacenados + hooks explícitos**, porque Odoo no puede inferir dependencias
  desde `purchase.order.line` o `account.move.line` hacia el presupuesto. El detalle
  está en [`docs/decisions.md`](docs/decisions.md).
- **Comprometido y ejecutado disjuntos**: lo facturado sale del comprometido y entra al
  ejecutado, sin doble conteo.
- **Rectificativas con signo**: restan del ejecutado.
- **Bloqueo al alcanzar el umbral**, no solo al superarlo.
- **Una sola regla de seguridad** para compañía + participante.
- **Semántica analítica replicada de Odoo** y aislada en `tools/analytic.py` para que
  sea testeable y fácil de ajustar si Odoo cambia.

## Estructura

```text
project_budget_governance/
├── models/              # Presupuesto, líneas, órdenes de cambio y hooks
├── security/            # Grupos, ACL y reglas de registro
├── views/               # Formularios, listas, cockpit y ajustes
├── report/              # Reporte PDF y paperformat
├── static/src/          # Componente OWL, template y estilos
├── data/                # Secuencias y cron
├── demo/                # Datos demo
├── migrations/          # Migraciones versionadas
├── i18n/es.po           # Traducción al español
└── tests/test_budget.py # 24 pruebas
```

## Odoo Apps Store

El repositorio está preparado para registrarse en Odoo Apps Store con la rama `18.0`:

- **URL del repositorio:** `ssh://git@github.com/MelissaBeritan/project_budget_governance.git#18.0`
- **Carpeta del módulo:** `project_budget_governance/`
- **Icono:** `project_budget_governance/static/description/icon.png` (256 × 256)
- **Ficha de la tienda:** `project_budget_governance/static/description/index.html`
- **Licencia:** AGPL-3
- **Versión:** `18.0.1.4.0`

El repositorio debe ser **público** para que Odoo pueda clonarlo. La guía de registro y
los metadatos listos para copiar están en
[`docs/appstore_submission.md`](docs/appstore_submission.md).

## Límites conocidos

- Cubre compras y facturas de proveedor; no incluye gastos, partes de horas ni
  compromisos de inventario.
- El bloqueo de sobregiro aplica a todos los usuarios, incluidos managers. Para seguir
  operando hay que aprobar una orden de cambio.
- Cancelar un presupuesto con órdenes de cambio aprobadas está bloqueado a propósito.
- El reporte muestra tabla y barra de desviaciones, no un gráfico histórico acumulado.

## Licencia

AGPL-3. Ver [`LICENSE`](LICENSE).
