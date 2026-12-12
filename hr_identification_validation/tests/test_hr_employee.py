from datetime import date

from odoo.exceptions import AccessError, ValidationError
from odoo.tests import Form, TransactionCase, new_test_user, tagged

ZA_ID = "8001015009087"


@tagged("post_install", "-at_install")
class TestEmployeeIdentification(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.hr_officer = new_test_user(
            cls.env, login="id_hr_officer", groups="base.group_user,hr.group_hr_user"
        )
        cls.basic_user = new_test_user(cls.env, login="id_basic_user", groups="base.group_user")
        cls.Employee = cls.env["hr.employee"].with_user(cls.hr_officer)
        cls.za = cls.env.ref("base.za")
        cls.us = cls.env.ref("base.us")
        cls.de = cls.env.ref("base.de")
        cls.nl = cls.env.ref("base.nl")

    def create(self, **vals):
        vals.setdefault("name", "Sipho")
        return self.Employee.create(vals)

    def test_valid_number_compacted_and_autofilled(self):
        employee = self.create(country_id=self.za.id, identification_id="800101 5009 087")
        self.assertEqual(employee.identification_id, ZA_ID)
        self.assertEqual(employee.birthday, date(1980, 1, 1))
        self.assertEqual(employee.sex, "male")

    def test_explicit_values_win(self):
        employee = self.create(
            country_id=self.za.id, identification_id=ZA_ID, birthday=date(1980, 1, 2), sex="other"
        )
        self.assertEqual(employee.birthday, date(1980, 1, 2))
        self.assertEqual(employee.sex, "other")

    def test_invalid_number_rejected(self):
        with self.assertRaisesRegex(ValidationError, "check digit does not match"):
            self.create(country_id=self.za.id, identification_id="8001015009088")
        employee = self.create(country_id=self.za.id)
        with self.assertRaisesRegex(ValidationError, "wrong number of characters"):
            employee.identification_id = "12345"

    def test_no_nationality_or_no_check_accepts_anything(self):
        self.assertEqual(self.create(identification_id="A1 23-x").identification_id, "A1 23-x")
        employee = self.create(country_id=self.de.id, identification_id="L01X00T47")
        self.assertEqual(employee.identification_id, "L01X00T47")
        self.assertFalse(employee.birthday)

    def test_ssn_checked_by_nationality(self):
        employee = self.create(country_id=self.us.id, identification_id="D1234567")
        employee.ssnid = "536-90-4399"
        self.assertEqual(employee.ssnid, "536904399")
        with self.assertRaisesRegex(ValidationError, "SSN No"):
            employee.ssnid = "666-00-0000"

    def test_changing_nationality_rechecks(self):
        employee = self.create(identification_id="8001015009088")
        with self.assertRaises(ValidationError):
            employee.country_id = self.za

    def test_existing_invalid_data_not_blocked(self):
        employee = self.create(identification_id="8001015009088")
        self.env.cr.execute(
            "UPDATE hr_version SET country_id = %s WHERE id = %s",
            [self.za.id, employee.version_id.id],
        )
        self.env.invalidate_all()
        employee.job_title = "Clerk"
        self.assertEqual(employee.job_title, "Clerk")

    def test_skipped_nationality(self):
        self.env.company.hr_identification_skip_country_ids = self.za
        employee = self.create(country_id=self.za.id, identification_id="8001015009088")
        self.assertEqual(employee.identification_id, "8001015009088")
        self.assertFalse(employee.identification_placeholder)

    def test_placeholder(self):
        employee = self.create(country_id=self.nl.id)
        self.assertIn("BSN", employee.identification_placeholder)
        self.assertFalse(employee.ssnid_placeholder)
        self.assertIn("Social Security", self.create(country_id=self.us.id).ssnid_placeholder)

    def test_form_autofill(self):
        with Form(self.Employee) as form:
            form.name = "Sipho"
            form.identification_id = ZA_ID
            self.assertFalse(form.birthday)
            form.country_id = self.za
            self.assertEqual(form.birthday, date(1980, 1, 1))
            self.assertEqual(form.sex, "male")
            self.assertIn("South African", form.identification_placeholder)

    def test_duplicate_warning(self):
        first = self.create(country_id=self.za.id, identification_id=ZA_ID)
        self.assertFalse(first.identification_duplicate_warning)

        with Form(self.Employee) as form:
            form.name = "Sipho Again"
            form.country_id = self.za
            form.identification_id = "800101 5009 087"
            self.assertIn("Sipho", form.identification_duplicate_warning)
        second = form.record

        # The warning is computed, not stored: drop the cached value for first.
        self.env.invalidate_all()
        self.assertIn("Sipho Again", first.identification_duplicate_warning)
        self.assertNotIn("Sipho Again", second.identification_duplicate_warning)

    def test_helper_fields_hidden_without_hr_rights(self):
        employee = self.create(country_id=self.za.id, identification_id=ZA_ID)
        with self.assertRaises(AccessError):
            employee.with_user(self.basic_user).read(["identification_duplicate_warning"])
