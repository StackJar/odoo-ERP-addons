# StackJar Odoo Addons

Odoo addons by StackJar. Each Odoo version has its own branch; this is `19.0`.

## Addons

| Addon | Summary |
|-------|---------|
| [hr_identification_validation](hr_identification_validation/) | Check Identification No and SSN No against the employee's nationality, for 45 countries |

Each addon's README describes what it does and how to test it.

## Install

Clone this repository on the branch for your Odoo version:

```
git clone -b 19.0 https://github.com/StackJar/odoo-ERP-addons.git
```

Add the cloned folder to your Odoo addons path, update the apps list and install the
addons you need.

## License

Each addon declares its license in its `__manifest__.py` and has a copy of it in its
folder. All addons on this branch are LGPL-3. See [LICENSE](LICENSE).
