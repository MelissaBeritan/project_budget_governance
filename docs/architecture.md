# Arquitectura

## Vista general

El módulo gira alrededor de tres modelos propios:

- `project.budget`: cabecera, periodo, estado, participantes y totales.
- `project.budget.line`: planificado por cuenta analítica y cálculos de comprometido,
  ejecutado y disponible.
- `project.budget.change.order`: cambios de alcance con aprobación.

Los modelos de compras y contabilidad se extienden para refrescar los totales y validar
el bloqueo cuando cambian datos externos.

```mermaid
flowchart TB
    subgraph Compras
        PO[purchase.order]
        POL[purchase.order.line]
    end
    subgraph Contabilidad
        AM[account.move]
        AML[account.move.line]
    end
    subgraph Presupuesto
        Budget[project.budget]
        Line[project.budget.line]
        CO[project.budget.change.order]
    end
    subgraph Salidas
        Cockpit[Cockpit OWL]
        PDF[Reporte QWeb]
        Activities[Actividades]
    end
    PO -->|confirmar, cancelar, cambiar fecha/moneda| Line
    POL -->|crear, editar, borrar| Line
    AM -->|publicar, cancelar, borrar| Line
    AML -->|crear, editar, borrar| Line
    Line -->|suma| Budget
    Budget --> Cockpit
    Budget --> PDF
    Budget --> Activities
```

## Flujo del comprometido

```mermaid
sequenceDiagram
    participant U as Usuario
    participant PO as Pedido de compra
    participant Hook as purchase.order / line
    participant B as project.budget
    U->>PO: Confirmar pedido
    PO->>Hook: write(state='purchase')
    Hook->>Hook: Refrescar líneas afectadas por cuenta analítica
    Hook->>B: _refresh_totals()
    B->>B: Recalcular total_committed
    Hook->>Hook: _check_overrun()
    alt Consumo >= umbral de bloqueo
        Hook-->>U: UserError y rollback
    else Dentro del presupuesto
        Hook-->>U: Pedido confirmado
    end
```

El comprometido de cada línea de pedido es su `price_subtotal` convertido a la moneda
de la compañía, multiplicado por la fracción pendiente de facturar. La cantidad
facturada se obtiene de las líneas de factura publicadas enlazadas por
`purchase_line_id`; las rectificativas restan cantidad.

## Flujo del ejecutado

El ejecutado se calcula desde líneas de asiento publicadas de facturas de proveedor y
rectificativas. Se usa `balance` (ya en moneda de compañía) con signo, por lo que una
rectificativa resta. No se usa `abs()`.

## Reparto analítico

Odoo representa una distribución como `{"cuenta_a,cuenta_b": 100}`. Al publicar, crea
una línea analítica con una cuenta por plan:

- varias cuentas del **mismo plan** → queda la última;
- cuentas de **planes distintos** → cada plan recibe el importe completo.

`tools/analytic.py` replica ese comportamiento para las líneas de pedido, que todavía
no tienen líneas analíticas. La implementación está aislada y cubierta por pruebas de
integración con cuentas del mismo plan y de planes distintos.

## Totales almacenados

`total_planned`, `total_committed`, `total_actual`, `total_available` y `consumed_pct`
son `store=True` para poder ordenar y agrupar en la lista y alimentar el cockpit. El
grafo de dependencias de Odoo no puede seguir relaciones inversas desde
`purchase.order.line` o `account.move.line` hasta el presupuesto, por eso los hooks
invalidan la caché y llaman a `_refresh_totals()`.

El cron diario recorre todos los presupuestos y refresca los totales como red de
seguridad, aunque los hooks fallen o haya datos importados por fuera del ORM.

## Periodo

- Comprometido: `order_id.date_order` dentro de `date_from`/`date_to`.
- Ejecutado: `date` del asiento dentro de `date_from`/`date_to`.

## Seguridad

La regla de usuario combina compañía y participante en una sola regla:

```python
[('company_id', 'in', company_ids),
 ('participant_ids', 'in', [user.partner_id.id])]
```

En Odoo 18 las reglas de grupo se combinan con `OR`. Tener dos reglas separadas
permitiría ver presupuestos de otra compañía si el usuario es participante. Los
managers tienen una regla adicional de compañía completa.

## Actividades

El cron `_activity_notification()`:

1. Refresca todos los totales.
2. Recorre presupuestos aprobados con responsable de proyecto.
3. Crea una actividad crítica si el consumo alcanza el umbral de bloqueo.
4. Si no, crea una advertencia si alcanza el umbral de alerta.
5. Evita duplicados por presupuesto y tipo de resumen.

## Rendimiento

- Los hooks filtran por las cuentas analíticas afectadas y por compañía, no por todos
  los presupuestos.
- Las líneas y asientos se consultan con dominios indexados (`parent_state`,
  `move_type`, `purchase_line_id`, `date`).
- El coste principal es el recálculo de totales en cada cambio relevante. Para volúmenes
  muy altos, la siguiente optimización sería cachear por cuenta/periodo o usar un job
  asíncrono para presupuestos con muchas líneas.
