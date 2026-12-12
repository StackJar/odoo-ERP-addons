from odoo import api, fields, models
from odoo.exceptions import ValidationError

from . import id_rules

ID_FIELDS = (id_rules.IDENTIFICATION, id_rules.SSN)
# Writing any of these re-runs the check.
CHECK_TRIGGERS = {*ID_FIELDS, "country_id"}


class HrEmployee(models.Model):
    _inherit = "hr.employee"

    identification_placeholder = fields.Char(
        compute="_compute_identification_placeholders",
        groups="hr.group_hr_user",
    )
    ssnid_placeholder = fields.Char(
        compute="_compute_identification_placeholders",
        groups="hr.group_hr_user",
    )
    identification_duplicate_warning = fields.Char(
        compute="_compute_identification_duplicate_warning",
        groups="hr.group_hr_user",
    )

    # ------------------------------------------------------------------
    # Rules
    # ------------------------------------------------------------------

    @api.model
    def _identification_rule_for(self, field_name, country, company):
        """The check for ``field_name`` given a nationality and company."""
        if not country or country in company.hr_identification_skip_country_ids:
            return None
        return id_rules.get_rule(field_name, country.code)

    def _identification_rule(self, field_name):
        self.ensure_one()
        employee = self.sudo()
        return self._identification_rule_for(
            field_name,
            employee.country_id,
            employee.company_id or self.env.company,
        )

    def _identification_error_message(self, field_name, rule, error):
        reasons = {
            id_rules.ERR_LENGTH: self.env._("it has the wrong number of characters"),
            id_rules.ERR_FORMAT: self.env._("its format is wrong"),
            id_rules.ERR_CHECKSUM: self.env._("the check digit does not match"),
            id_rules.ERR_COMPONENT: self.env._(
                "part of it is invalid, for example the date of birth"
            ),
            id_rules.ERR_INVALID: self.env._("it does not pass the check"),
        }
        return self.env._(
            "%(field)s %(number)s is not a valid %(kind)s: %(reason)s.\n\n"
            "To store a different kind of number for %(country)s nationals, "
            "an administrator can switch off this check for %(country)s in "
            "Employees > Configuration > Settings.",
            field=self._fields[field_name]._description_string(self.env),
            number=error.number,
            kind=rule.name,
            reason=reasons[error.code],
            country=self.sudo().country_id.name,
        )

    # ------------------------------------------------------------------
    # Validation
    # ------------------------------------------------------------------

    # These fields are stored on hr.version (through _inherits), and an
    # @api.constrains on hr.employee does not fire for them, so create() and
    # write() call this directly. Saving a new version does not re-check, so
    # numbers saved before the module was installed don't block contracts.
    def _check_identification_numbers(self):
        for employee in self.sudo():
            for field_name in ID_FIELDS:
                number = employee[field_name]
                rule = employee._identification_rule(field_name) if number else None
                if not rule:
                    continue
                try:
                    rule.check(number)
                except id_rules.InvalidNumber as error:
                    raise ValidationError(
                        employee._identification_error_message(field_name, rule, error)
                    ) from None

    # ------------------------------------------------------------------
    # Normalize and auto-fill on save
    # ------------------------------------------------------------------

    @api.model
    def _identification_prepare_vals(self, vals, country, company):
        """Store valid numbers in their compact form and fill in birthday
        and gender from them, unless those are given. Invalid numbers are
        left for _check_identification_numbers to reject."""
        for field_name in ID_FIELDS:
            number = vals.get(field_name)
            rule = (
                self._identification_rule_for(field_name, country, company)
                if number and isinstance(number, str)
                else None
            )
            checked = rule.try_check(number) if rule else None
            if not checked:
                continue
            vals[field_name] = checked.number
            if checked.birth_date:
                vals.setdefault("birthday", checked.birth_date)
            if checked.gender:
                vals.setdefault("sex", checked.gender)
        return vals

    @api.model_create_multi
    def create(self, vals_list):
        Country = self.env["res.country"]
        Company = self.env["res.company"]
        for vals in vals_list:
            if any(vals.get(f) for f in ID_FIELDS):
                company = Company.browse(vals.get("company_id")) or self.env.company
                self._identification_prepare_vals(
                    vals, Country.browse(vals.get("country_id")), company
                )
        employees = super().create(vals_list)
        employees._check_identification_numbers()
        return employees

    def write(self, vals):
        if any(vals.get(f) for f in ID_FIELDS):
            employees = self.sudo()
            if "country_id" in vals:
                countries = self.env["res.country"].browse(vals["country_id"])
            else:
                countries = employees.mapped("country_id")
            companies = employees.mapped("company_id") or self.env.company
            # Several nationalities or companies in one write: leave the
            # values as given, they are still checked per employee below.
            if len(countries) <= 1 and len(companies) == 1:
                self._identification_prepare_vals(vals, countries, companies)
        result = super().write(vals)
        if CHECK_TRIGGERS.intersection(vals):
            self._check_identification_numbers()
        return result

    # ------------------------------------------------------------------
    # Form helpers
    # ------------------------------------------------------------------

    @api.onchange("identification_id", "ssnid", "country_id")
    def _onchange_identification_autofill(self):
        birth_date = gender = None
        for field_name in ID_FIELDS:
            number = self[field_name]
            rule = self._identification_rule(field_name) if number else None
            checked = rule.try_check(number) if rule else None
            if checked:
                birth_date = birth_date or checked.birth_date
                gender = gender or checked.gender
        if birth_date:
            self.birthday = birth_date
        if gender:
            self.sex = gender

    @api.depends("country_id", "company_id")
    def _compute_identification_placeholders(self):
        for employee in self:
            for field_name, target in (
                (id_rules.IDENTIFICATION, "identification_placeholder"),
                (id_rules.SSN, "ssnid_placeholder"),
            ):
                rule = employee._identification_rule(field_name)
                employee[target] = rule.name if rule else False

    @api.depends("identification_id", "ssnid", "country_id")
    def _compute_identification_duplicate_warning(self):
        for employee in self:
            warnings = []
            for field_name in ID_FIELDS:
                number = (employee[field_name] or "").strip()
                if not number:
                    continue
                rule = employee._identification_rule(field_name)
                checked = rule.try_check(number) if rule else None
                candidates = {number, checked.number} if checked else {number}
                others = self.search([
                    (field_name, "in", list(candidates)),
                    ("id", "!=", employee._origin.id),
                ])
                if others:
                    warnings.append(self.env._(
                        "%(field)s %(number)s is also used by %(names)s.",
                        field=self._fields[field_name]._description_string(self.env),
                        number=number,
                        names=", ".join(others.mapped("name")),
                    ))
            employee.identification_duplicate_warning = " ".join(warnings) or False
