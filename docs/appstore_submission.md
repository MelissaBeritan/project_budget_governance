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
| Versión | `18.0.1.4.0` |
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
- **Versión:** 18.0.1.4.0
- **Precio:** gratuito (o el que corresponda)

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

## 3. Checklist previo a la publicación

- [x] Rama `18.0` en GitHub y repositorio con la carpeta del módulo en la raíz.
- [x] `__manifest__.py` con `version` que empieza por `18.0.` y `license` AGPL-3.
- [x] `static/description/icon.png` (256 × 256).
- [x] `static/description/index.html` con la ficha de la tienda.
- [x] Sin `__pycache__`, `.pyc`, `.idea`, `.vscode` ni notas internas en el índice de Git.
- [x] Instalación limpia sin datos demo (escenario del App Store).
- [x] Instalación con datos demo.
- [x] Pruebas automatizadas en verde.
- [x] Traducción `es.po` validada con `msgfmt`.
- [x] Migraciones `pre-migrate` y `post-migrate` para `18.0.1.4.0`.
- [ ] Repositorio público en GitHub (verificar antes de registrar la URL).
- [ ] Registrar la URL en Odoo Apps Store y completar el formulario.
- [ ] Revisar la ficha generada y publicar.

## 4. Pasos en Odoo Apps Store

1. Entrar en <https://apps.odoo.com/apps> con la cuenta de vendedor.
2. Ir a **Submit your Apps & Themes** y elegir **Register your Git repository**.
3. Pegar la URL:
   ```text
   ssh://git@github.com/MelissaBeritan/project_budget_governance.git#18.0
   ```
4. Confirmar que Odoo detecta `project_budget_governance` y la versión `18.0.1.4.0`.
5. Completar nombre, resumen, categoría, licencia, precio y descripción.
6. Subir o revisar el icono y la ficha (`static/description/index.html`).
7. Enviar a revisión.

## 5. Notas

- No se incluyeron capturas de pantalla simuladas. Si se añaden capturas reales, deben
  provenir de una base de datos demo y no deben prometer funciones que el módulo no
  tenga.
- Si en el futuro se publica una nueva versión, subir el número de versión en
  `__manifest__.py` (por ejemplo `18.0.1.5.0`) y añadir la migración correspondiente si
  cambia el esquema o los datos.
- La rama `main` puede mantenerse para desarrollo, pero la URL de la tienda debe apuntar
  a `#18.0`.
