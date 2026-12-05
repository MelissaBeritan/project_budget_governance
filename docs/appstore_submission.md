# Odoo Apps Store — guía de publicación

Este documento reúne los datos que pide Odoo Apps Store y el checklist previo a la
publicación. El módulo ya está preparado para registrarse desde la rama `18.0`.

## 1. Datos del repositorio

| Campo | Valor |
|---|---|
| Repositorio | `git@github.com:MelissaBeritan/project_budget_governance.git` |
| URL para Odoo Apps Store | `ssh://git@github.com/MelissaBeritan/project_budget_governance.git#18.0` |
| Rama | `18.0` |
| Carpeta del módulo | `project_budget_governance/` |
| Versión | `18.0.1.7.0` |
| Licencia | `AGPL-3` |
| Icono | `project_budget_governance/static/description/icon.png` (256 × 256) |
| Ficha de la tienda | `project_budget_governance/static/description/index.html` |

> **Importante:** el repositorio debe ser **público**. Si es privado, Odoo no puede
> clonarlo y la publicación falla. La rama debe llamarse exactamente `18.0` (la serie
> de Odoo), no `main`.

## 2. Metadatos para el formulario

- **Nombre:** Budget Governance by Project
- **Resumen:** Project budget control with change orders, approvals and overrun blocking
- **Categoría:** Project
- **Autor:** Melissa Ferrer
- **Sitio web:** https://github.com/MelissaBeritan/project_budget_governance
- **Licencia:** AGPL-3
- **Versión:** 18.0.1.7.0
- **Precio:** gratuito (`price` 0.0, `currency` EUR)

### Descripción corta (para el campo de descripción)

```text
Control project budgets from planning to vendor invoices. Budget Governance by Project
connects projects, analytic accounting, purchase orders and vendor bills into a single
flow: plan by analytic account, track committed and actual spending, approve change
orders, and block new spending when the configured limit is reached.
```

### Descripción larga

La ficha completa está en
`project_budget_governance/static/description/index.html`. Odoo Apps Store la muestra
automáticamente; no es necesario copiarla en el formulario si el archivo está en el
repositorio.

### Capturas de la ficha

Las capturas están en `project_budget_governance/static/description/screenshots/` y se
declaran en `images` del manifest:

| Archivo | Contenido |
|---|---|
| `cockpit.png` | Cockpit con KPIs, riesgo y barras de consumo |
| `budget-list.png` | Propuestas con estados **Proposal**, **Submitted** y **Rejected** |
| `budgets.png` | Listado de presupuestos aprobados (menú **Budgets**) |
| `menus.png` | Menús separados: propuestas, presupuestos, líneas, órdenes, cockpit y configuración |
| `rejected-budget.png` | Presupuesto rechazado con banda roja, motivo y **Reset to Draft** |
| `rejection-wizard.png` | Asistente **Reject Budget** con motivo obligatorio |
| `budget-form.png` | Formulario aprobado con aprobadores, líneas, totales y actividad de alerta |
| `proposal.png` | Propuesta enviada, de solo lectura, con aprobadores y actividades |
| `change-orders.png` | Órdenes de cambio aprobada y enviada |
| `settings.png` | Configuración por compañía y aprobadores por defecto |
| `report.png` | Reporte PDF rediseñado |

Se generaron desde una base demo (`bd_showcase`) con datos reales del módulo. No hay
capturas simuladas ni imágenes de funciones que el módulo no tenga.

## 3. Checklist previo a la publicación

- [x] Rama `18.0` en GitHub y repositorio con la carpeta del módulo en la raíz.
- [x] `__manifest__.py` con `version` que empieza por `18.0.` y `license` AGPL-3.
- [x] `static/description/icon.png` (256 × 256).
- [x] `static/description/index.html` con la ficha de la tienda.
- [x] Sin `__pycache__`, `.pyc`, `.idea`, `.vscode` ni notas internas en el índice de Git.
- [x] Instalación limpia sin datos demo (escenario del App Store).
- [x] Instalación con datos demo.
- [x] Pruebas automatizadas en verde (38).
- [x] Traducción `es.po` validada con `msgfmt`.
- [x] Migraciones `pre-migrate` y `post-migrate` para `18.0.1.4.0`; `18.0.1.5.0` y
  `18.0.1.6.0` solo añaden campos y vistas, que Odoo crea al actualizar. `18.0.1.7.0`
  añade `approver_ids`, `rejection_reason` y los aprobadores por defecto de la compañía;
  Odoo crea las columnas y tablas relacionales al actualizar el módulo, sin script de
  migración.
- [x] Capturas reales en `static/description/screenshots/` y declaradas en `images`.
- [x] Repositorio público en GitHub.
- [x] URL registrada en Odoo Apps Store.
- [ ] Completar la ficha y enviarla a revisión.
- [ ] Revisar la ficha generada y publicar.

## 4. Pasos en Odoo Apps Store

1. Entrar en <https://apps.odoo.com/apps> con la cuenta de vendedor.
2. Ir a **Submit your Apps & Themes** y elegir **Register your Git repository**.
3. Pegar la URL:
   ```text
   ssh://git@github.com/MelissaBeritan/project_budget_governance.git#18.0
   ```
4. Confirmar que Odoo detecta `project_budget_governance` y la versión `18.0.1.7.0`.
5. Completar nombre, resumen, categoría, licencia, precio y descripción.
6. Subir o revisar el icono y la ficha (`static/description/index.html`).
7. Enviar a revisión.
8. Esperar la revisión de Odoo; mientras tanto la ficha sigue en **Draft**.

## 5. Por qué la app aparece en **Draft**

Registrar el repositorio **no publica la app**. Odoo Apps Store crea una ficha en estado
`Draft` y espera que completes el formulario y la envíes a revisión. El `git push` no
cambia ese estado.

Para sacarla de `Draft`:

1. Entrar en <https://apps.odoo.com/web> o en **My Apps** con la cuenta de vendedor.
2. Abrir la app **Budget Governance by Project** (no el repositorio).
3. Completar los campos que falten: nombre, resumen, categoría, licencia, precio,
   descripción, icono e imágenes.
4. Pulsar **Submit** / **Send for review** / **Publish**, según el botón que muestre la
   ficha.
5. Esperar la revisión de Odoo. Hasta que la aprueben, la ficha sigue en `Draft`.

Si el repositorio ya está registrado pero la app no aparece o sigue con datos viejos:

- Pulsar **Scan** / **Refresh** en el repositorio.
- Subir la versión del manifest (`18.0.1.7.0`) para forzar un nuevo escaneo. Odoo a veces
  no re-escanea si el número de versión no cambia.
- Confirmar que la rama escaneada es `18.0` y que el repositorio es público.

## 6. Notas

- Las capturas de `static/description/screenshots/` provienen de una base demo y no
  prometen funciones que el módulo no tenga. No hay capturas simuladas.
- Si en el futuro se publica una nueva versión, subir el número de versión en
  `__manifest__.py` (por ejemplo `18.0.1.7.0`) y añadir la migración correspondiente si
  cambia el esquema o los datos.
- La rama `main` puede mantenerse para desarrollo, pero la URL de la tienda debe apuntar
  a `#18.0`.
