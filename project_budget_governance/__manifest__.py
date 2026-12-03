# -*- coding: utf-8 -*-
{
    'name': 'Budget Governance by Project',
    'version': '18.0.1.4.0',
    'category': 'Project/Accounting',
    'summary': 'Project budget control with change orders, approvals and deviation tracking',
    'description': """
Budget Governance (project_budget_governance)
=======================================

Enforces project budget control with change orders and approval workflow.
    """,
    'author': 'Melissa Ferrer',
    'website': '',
    'license': 'LGPL-3',
    'depends': [
        'base',
        'project',
        'account',
        'purchase',
        'analytic',
        'mail',
        'web',
    ],
    'data': [
        'security/security.xml',
        'security/ir.model.access.csv',
        'data/ir_sequence.xml',
        'data/budget_data.xml',
        'views/project_views.xml',
        'views/project_budget_views.xml',
        'views/project_budget_line_view.xml',
        'views/budget_change_order_views.xml',
        'views/budget_cockpit.xml',
        'views/res_config_settings_views.xml',
        'views/menus.xml',
        'report/budget_report_templates.xml',
        'report/budget_report.xml',
    ],
    'assets': {
        'web.assets_backend': [
            'project_budget_governance/static/src/js/budget_cockpit.js',
            'project_budget_governance/static/src/xml/budget_cockpit.xml',
            'project_budget_governance/static/src/css/budget_cockpit.css',
        ],
    },
    'demo': [
        'demo/budget_demo.xml',
    ],
    'installable': True,
    'application': True,
    'auto_install': False,
}
