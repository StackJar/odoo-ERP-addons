from datetime import date
from unittest.mock import patch

from odoo.tests import BaseCase, tagged

from odoo.addons.hr_identification_validation.models import id_rules

ID = id_rules.IDENTIFICATION
SSN = id_rules.SSN


@tagged("post_install", "-at_install")
class TestIdRules(BaseCase):
    def test_south_africa(self):
        rule = id_rules.get_rule(ID, "ZA")
        checked = rule.check("800101 5009 087")
        self.assertEqual(checked.number, "8001015009087")
        self.assertEqual(checked.birth_date, date(1980, 1, 1))
        self.assertEqual(checked.gender, id_rules.MALE)
        self.assertIn("South African", rule.name)

    def test_lowercase_country_code(self):
        self.assertEqual(id_rules.get_rule(ID, "za").country_code, "ZA")

    def test_error_codes(self):
        cases = [
            ("ZA", "8001015009088", id_rules.ERR_CHECKSUM),
            ("ZA", "12345", id_rules.ERR_LENGTH),
            ("ZA", "80010150090AB", id_rules.ERR_FORMAT),
            ("PL", "02381307589", id_rules.ERR_COMPONENT),
        ]
        for country, number, code in cases:
            with self.subTest(country=country, number=number):
                with self.assertRaises(id_rules.InvalidNumber) as caught:
                    id_rules.get_rule(ID, country).check(number)
                self.assertEqual(caught.exception.code, code)

    def test_other_countries(self):
        # Valid examples from the python-stdnum documentation.
        cases = [
            (ID, "NL", "1112.22.333", "111222333", None, None),
            (ID, "BE", "85.07.30-033 28", "85073003328", date(1985, 7, 30), id_rules.MALE),
            (ID, "PL", "44051401359", "44051401359", date(1944, 5, 14), id_rules.MALE),
            (ID, "NO", "151086 95088", "15108695088", date(1986, 10, 15), id_rules.FEMALE),
            (ID, "MX", "BOXW310820HNERXN09", "BOXW310820HNERXN09", date(1931, 8, 20), id_rules.MALE),
            (ID, "ES", "54362315-K", "54362315K", None, None),
            (ID, "BR", "390.533.447-05", "39053344705", None, None),
            (ID, "IN", "234123412346", "234123412346", None, None),
            (ID, "TR", "17291716060", "17291716060", None, None),
            (SSN, "US", "536-90-4399", "536904399", None, None),
            (SSN, "CA", "123-456-782", "123456782", None, None),
        ]
        for field, country, raw, compact, born, gender in cases:
            with self.subTest(country=country):
                checked = id_rules.get_rule(field, country).check(raw)
                self.assertEqual(checked.number, compact)
                if born:
                    self.assertEqual(checked.birth_date, born)
                if gender:
                    self.assertEqual(checked.gender, gender)

    def test_field_specific(self):
        self.assertIsNone(id_rules.get_rule(ID, "US"))
        self.assertIsNotNone(id_rules.get_rule(SSN, "US"))
        self.assertIsNone(id_rules.get_rule(SSN, "ZA"))

    def test_no_rule(self):
        self.assertIsNone(id_rules.get_rule(ID, "DE"))
        self.assertIsNone(id_rules.get_rule(ID, False))
        self.assertIsNone(id_rules.get_rule("passport_id", "ZA"))

    def test_missing_stdnum_module(self):
        rules = dict(id_rules.RULES, **{ID: {"XX": "xx.does_not_exist"}})
        with patch.object(id_rules, "RULES", rules):
            self.assertIsNone(id_rules.get_rule(ID, "XX"))

    def test_every_rule_loads(self):
        """All mapped modules exist in the stdnum that ships with Odoo 19."""
        for field, rules in id_rules.RULES.items():
            for country in rules:
                with self.subTest(field=field, country=country):
                    rule = id_rules.get_rule(field, country)
                    self.assertTrue(rule and callable(rule.module.validate))
                    self.assertTrue(rule.name)

    def test_supported_country_codes(self):
        codes = id_rules.supported_country_codes()
        self.assertIn("ZA", codes)
        self.assertIn("US", codes)
        self.assertNotIn("DE", codes)
