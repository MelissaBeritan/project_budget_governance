# Seguridad

## Grupos

| Grupo | Descripción |
|---|---|
| `group_budget_user` | Usuario de presupuestos |
| `group_budget_manager` | Manager; implica el grupo de usuario |

## Matriz de acceso

| Modelo | Usuario | Manager |
|---|---|---|
| `project.budget` | Leer, crear, editar | Leer, crear, editar, borrar |
| `project.budget.line` | Leer, crear, editar, borrar | Leer, crear, editar, borrar |
| `project.budget.change.order` | Leer, crear, editar | Leer, crear, editar, borrar |

El borrado de líneas está permitido por ACL para editar la lista embebida, pero el
modelo lo bloquea cuando el presupuesto está aprobado.

## Reglas de registro

| Modelo | Usuario | Manager |
|---|---|---|
| `project.budget` | `company_id in company_ids AND participant_ids in [user.partner_id]` | `company_id in company_ids` |
| `project.budget.line` | La misma condición a través de `budget_id` | `company_id in company_ids` |
| `project.budget.change.order` | La misma condición a través de `budget_id` | `company_id in company_ids` |

Las reglas antiguas de participante quedan desactivadas (`active=False`). En Odoo 18
las reglas de grupo se combinan con `OR`; mantener dos reglas activas ampliaría el
acceso.

## Pruebas de seguridad

`tests/test_budget.py` verifica:

- un participante ve su presupuesto;
- un usuario no participante no lo ve, no lo lee y no lo escribe;
- un manager ve presupuestos de su compañía aunque no sea participante;
- un usuario de otra compañía no lo ve aunque sea participante.

## Consideraciones

- Los hooks usan `sudo()` para recalcular totales de presupuestos que el usuario quizá
  no pueda leer. Solo actualizan campos calculados; no exponen datos.
- El bloqueo de sobregiro aplica también a managers, por diseño.
- Las rectificativas se permiten siempre para no impedir correcciones.
- El cron se ejecuta como `sudo` para funcionar con el usuario del scheduler.
- La configuración de umbrales está limitada al grupo `base.group_system`.

## Reportar un problema de seguridad

Abre un issue privado o contacta a la autora antes de publicar detalles.
