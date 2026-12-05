# Changelog

Todas las versiones siguen el esquema de Odoo `18.0.x.y.z`.

## 18.0.1.7.0 — 2026-12-05

- **Motivo de rechazo obligatorio:** presupuestos y órdenes de cambio se rechazan desde
  un asistente (`project.budget.reject.wizard`). El motivo se guarda en
  `rejection_reason`, se publica en el chatter y se borra al restablecer a borrador.
- **Aprobadores por propuesta:** cada presupuesto define quién puede aprobarlo o
  rechazarlo. Solo los aprobadores asignados (o un administrador como válvula de
  seguridad) pueden hacerlo; nadie puede aprobar su propia propuesta.
- **Aprobadores por defecto por compañía** en Ajustes, heredados por las propuestas
  nuevas. La asignación de aprobadores es exclusiva del administrador.
- **Importe editable en la propuesta:** el total planificado se puede escribir mientras
  no haya líneas; al guardar se crea la línea **General**. Con líneas, se edita desde
  ellas.
- **Menús separados:** **Budget Proposals** (`draft`, `submitted`, `rejected`) y
  **Budgets** (`approved`, `canceled`), como en Compras. Las propuestas enviadas son de
  solo lectura y se editan tras **Reset to Draft**.
- Filtros **Awaiting my approval** en propuestas y órdenes de cambio.
- Configuración del módulo visible solo para el administrador.
- 38 pruebas automatizadas en verde, incluyendo motivo de rechazo, aprobadores,
  autoaprobación, importe editable y solo lectura.

## 18.0.1.6.0 — 2026-12-04

- Reporte PDF rediseñado: cabecera, tira de KPIs, barra de consumo, tabla de líneas
  con totales, análisis de desviación, órdenes de cambio, política de control y firmas.
- Campo calculado `approved_change_amount` para reconciliar líneas planificadas +
  órdenes de cambio aprobadas = total planificado, visible en el formulario y el reporte.
- El cockpit usa los umbrales de alerta y bloqueo de la compañía en sus KPIs y colores,
  en lugar de 80 % y 100 % fijos.
- Ficha de la tienda rediseñada con hero, tarjetas de features y capturas reales;
  las imágenes se declaran en `images` del manifest.
- Limpieza de vistas: etiquetas cortas en el listado, columna de moneda oculta y
  corrección del título **Change Orders**.
- Prueba del reporte actualizada a las nuevas secciones. 27 pruebas en verde.
- Sin script de migración: Odoo crea y calcula la nueva columna al actualizar.

## 18.0.1.5.0 — 2026-12-04

- Preparación para Odoo Apps Store: ficha `static/description/index.html`, licencia
  AGPL-3 alineada con `LICENSE`, categoría `Project`, `website` y CI en la rama `18.0`.
- Instalación limpia sin datos demo validada (escenario del App Store).
- Metadatos de tienda en el manifest: `price`, `currency` e `images`.
- Menú **Budget Governance → Configuration → Settings** para abrir la configuración
  del módulo sin pasar por Ajustes generales.
- Estado `rejected` en presupuestos: el rechazo ya no vuelve a borrador. El badge se
  muestra en rojo y solo quien envió el presupuesto (o un manager) puede restablecerlo.
- Las órdenes de cambio rechazadas también conservan `rejected`; solo su emisor o un
  manager pueden devolverlas a borrador.
- Banda roja **Rejected** en la esquina del formulario; desaparece al hacer
  **Reset to Draft**.
- 27 pruebas automatizadas, incluyendo rechazo/reset y el menú de configuración.

## 18.0.1.4.0 — 2026-12-03

- Scripts de migración `pre-migrate` y `post-migrate` para el release `18.0.1.4.0`.
- Backfill idempotente de los umbrales de política presupuestaria por compañía.
- Subida de versión desde `18.0.1.3.0`.

## 18.0.1.3.0 — 2026-12-03

- Umbrales de alerta y bloqueo configurables por compañía.
- Flag para activar/desactivar el bloqueo de sobregiro.
- Validación de umbrales (0–100 %, alerta ≤ bloqueo).
- Migración de defaults para compañías existentes.
- Reparto analítico extraído a `tools/analytic.py` y probado con varios planes.
- 21 pruebas: límites exactos, multi-compañía, cron, configuración y seguridad.
- CI con lint, validación de traducción e instalación limpia (demo por defecto).
- Docker Compose, Makefile, pre-commit y traducción al español.
- README y documentación de arquitectura, decisiones y seguridad.

## 18.0.1.2.0 — 2026-12-02

- Totales almacenados con hooks de compras/contabilidad y cron diario.
- Filtro por periodo para comprometido y ejecutado.
- Cockpit OWL con KPIs y barras de consumo.
- Reporte PDF con barras y análisis de desviaciones.
- Datos demo, icono y pruebas automatizadas.
- Migración de recálculo de totales.

## 18.0.1.1.0 — 2026-11-30

- Reglas de seguridad de compañía + participante.
- Participantes existentes migrados.
- Corrección de comprometido, ejecutado y rectificativas.
- Órdenes de cambio con chatter y bloqueo de edición aprobada.
- Líneas de presupuesto aprobado bloqueadas.

## 18.0.1.0.0 — 2026-11-11

- Versión inicial: presupuestos, líneas, órdenes de cambio y reporte.
