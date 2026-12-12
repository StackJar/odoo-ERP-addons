{
    "name": "Employee ID Number Validation",
    "summary": "Check Identification No and SSN No against the employee's "
    "nationality, for 45 countries",
    "version": "19.0.1.0.0",
    "category": "Human Resources",
    "author": "StackJar",
    "website": "https://github.com/StackJar/odoo-ERP-addons",
    "license": "LGPL-3",
    "depends": ["hr"],
    "external_dependencies": {"python": ["python-stdnum"]},
    "data": [
        "views/hr_employee_views.xml",
        "views/res_config_settings_views.xml",
    ],
    "images": ["static/description/banner.png"],
    "installable": True,
    "application": False,
}
