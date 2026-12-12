# Employee ID Number Validation

`hr_identification_validation` checks the standard **Identification No** and **SSN No**
fields on the employee form against the employee's **Nationality**, for 45 countries. It
adds no new fields and doesn't change the form layout.

- When Nationality is set and a check exists for that country, the number is validated on
  save: length, format, check digit and, where the number holds one, the date of birth.
- Valid numbers are stored in compact form, without spaces or separators.
- For any other country, or with no Nationality, the number is accepted unchanged.
- Where the number encodes them (South Africa, Sweden, Norway, Poland, Belgium, Mexico and
  others), Date of Birth and Gender are filled in from it.
- A warning appears when another employee already has the same number.
- Administrators can switch off the check per nationality, per company, in
  Employees > Configuration > Settings.
- Depends only on core Odoo (`hr`). The checks come from
  [python-stdnum](https://arthurdejong.org/python-stdnum/), which Odoo already ships with.

## Which number is checked

| Field             | Countries |
|-------------------|-----------|
| Identification No | Argentina, Belgium, Brazil, Bulgaria, Chile, China, Costa Rica, Croatia, Cuba, Czech Republic, Denmark, Dominican Republic, Ecuador, Estonia, Finland, Iceland, India, Ireland, Israel, Italy, Lithuania, Malaysia, Mauritius, Mexico, Netherlands, Norway, Pakistan, Peru, Poland, Portugal, Romania, Slovakia, Slovenia, South Africa, South Korea, Spain, Sweden, Thailand, Turkey |
| SSN No            | Austria, Canada, France, Greece, Switzerland, United States |

Identification No is checked only against national identity numbers. Tax-only numbers
(such as Germany's IdNr) are left out, because Identification No usually holds something
else in those countries. Social security numbers are checked on SSN No for the countries
where that's a separate number.

The country-to-check mapping is in [`models/id_rules.py`](models/id_rules.py), which has no
Odoo imports. A country whose stdnum module is missing from the installed python-stdnum
version has no check.

## Install

Requires Odoo 19. Put this folder on your Odoo addons path (or clone the whole
repository, as described in its [README](../README.md)), update the apps list and install
**Employee ID Number Validation**.

## Run the tests

```
odoo -d test_db -i hr_identification_validation \
  --test-enable --test-tags /hr_identification_validation --stop-after-init
```

## License

LGPL-3. See [LICENSE](LICENSE).
