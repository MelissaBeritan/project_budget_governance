# Decisiones de diseño (ADR)

## ADR-001 — Totales almacenados con refresco explícito

**Contexto:** los totales dependen de pedidos y facturas, que son modelos externos.
Odoo no puede inferir esa dependencia desde `project.budget.line`.

**Decisión:** almacenar los totales (`store=True`) y refrescarlos desde hooks de
compras/contabilidad, más un cron diario.

**Consecuencias:** se puede ordenar y agrupar por totales; el coste es mantener los
hooks y una migración que recalcule datos existentes. La alternativa (calcular al vuelo)
rompía el ordenamiento y podía dejar cifras obsoletas en el cockpit.

## ADR-002 — Comprometido y ejecutado disjuntos

**Contexto:** si el comprometido usa el total del pedido y el ejecutado la factura, el
mismo importe se cuenta dos veces.

**Decisión:** el comprometido es solo la parte pendiente de facturar. Al publicar la
factura, esa parte sale del comprometido y entra al ejecutado.

**Consecuencias:** `comprometido + ejecutado` representa el gasto real comprometido. Las
rectificativas devuelven cantidad al comprometido y restan del ejecutado.

## ADR-003 — Una sola regla de seguridad por modelo

**Contexto:** Odoo 18 combina reglas de grupo con `OR`.

**Decisión:** compañía y participante viven en la misma regla con `AND`. Los managers
tienen una regla de compañía completa.

**Consecuencias:** un participante de otra compañía no puede ver el presupuesto. Las
reglas antiguas de participante se dejan desactivadas para bases existentes.

## ADR-004 — Bloqueo configurable al alcanzar el umbral

**Contexto:** el bloqueo al 100 % es una política de negocio, no una verdad universal.

**Decisión:** el umbral de alerta, el de bloqueo y el flag de bloqueo se configuran por
compañía. Por defecto: alerta 80 %, bloqueo 100 %, bloqueo activo. Se bloquea al
**alcanzar** el umbral, no solo al superarlo.

**Consecuencias:** siempre debe quedar margen. Un manager puede desactivar el bloqueo o
bajarlo/sublirlo por compañía sin tocar código. Las pruebas cubren 99.99 %, 100 % y
sobregiro.

## ADR-005 — Las rectificativas no se bloquean

**Contexto:** bloquear una rectificativa impediría corregir una factura errónea o
devolver una compra, incluso con el presupuesto sobregirado.

**Decisión:** solo las facturas de proveedor (`in_invoice`) y las operaciones que
aumentan el compromiso validan el bloqueo. Las rectificativas se publican siempre y
refrescan los totales.

**Consecuencias:** el usuario siempre puede reducir el gasto. La validación se hace a
nivel de asiento y de línea.

## ADR-006 — Semántica analítica replicada y aislada

**Contexto:** una clave de distribución puede contener varias cuentas. Sumar el importe
a todas duplica el gasto.

**Decisión:** replicar el comportamiento de
`account.move.line._prepare_analytic_distribution_line` en `tools/analytic.py` y
cubrirlo con pruebas de integración.

**Consecuencias:** el comprometido coincide con lo que Odoo hará al facturar. Si Odoo
cambia el algoritmo, hay un único punto que ajustar y una prueba que lo detecta.

## ADR-007 — Migraciones versionadas

**Contexto:** hay bases con presupuestos y totales calculados por versiones anteriores.

**Decisión:** subir la versión del módulo con cada cambio de datos y añadir scripts
`post-migrate.py`:

- `18.0.1.1.0`: participantes existentes.
- `18.0.1.2.0`: recálculo de totales.
- `18.0.1.3.0`: defaults de configuración por compañía.

**Consecuencias:** actualizar no requiere intervención manual. Las migraciones se
prueban en una base existente y la instalación limpia se prueba en CI.

## ADR-008 — Cron como red de seguridad

**Contexto:** los hooks cubren el ORM, pero una importación SQL, un módulo externo o un
fallo pueden dejar totales obsoletos.

**Decisión:** un cron diario refresca todos los totales y genera actividades.

**Consecuencias:** coste diario acotado y recuperación automática. No sustituye a los
hooks: solo actúa como respaldo.
