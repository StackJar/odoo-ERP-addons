"""Which python-stdnum check applies to an employee ID number, by country.

No Odoo imports, so the rules can be used and tested on their own.

Odoo already depends on python-stdnum (it checks VAT numbers with it). The
stdnum modules are imported lazily: a country whose module is missing from
the installed stdnum version simply has no check.
"""

import importlib
from dataclasses import dataclass
from datetime import date, datetime
from functools import lru_cache

from stdnum.exceptions import (
    InvalidChecksum,
    InvalidComponent,
    InvalidFormat,
    InvalidLength,
    ValidationError,
)

IDENTIFICATION = "identification_id"
SSN = "ssnid"

# National identity numbers, checked on the employee's Identification No.
# Only numbers that identify a person. Tax-only numbers (e.g. the German
# IdNr) are left out because Identification No usually holds something else
# in those countries. Chile's RUT and Italy's codice fiscale are tax numbers
# too, but they are also the number on the national identity card.
IDENTIFICATION_RULES = {
    "AR": "ar.dni",
    "BE": "be.nn",
    "BG": "bg.egn",
    "BR": "br.cpf",
    "CL": "cl.rut",
    "CN": "cn.ric",
    "CR": "cr.cpf",
    "CU": "cu.ni",
    "CZ": "cz.rc",
    "DK": "dk.cpr",
    "DO": "do.cedula",
    "EC": "ec.ci",
    "EE": "ee.ik",
    "ES": "es.dni",
    "FI": "fi.hetu",
    "HR": "hr.oib",
    "IE": "ie.pps",
    "IL": "il.idnr",
    "IN": "in_.aadhaar",
    "IS": "is_.kennitala",
    "IT": "it.codicefiscale",
    "KR": "kr.rrn",
    "LT": "lt.asmens",
    "MU": "mu.nid",
    "MX": "mx.curp",
    "MY": "my.nric",
    "NL": "nl.bsn",
    "NO": "no.fodselsnummer",
    "PE": "pe.cui",
    "PK": "pk.cnic",
    "PL": "pl.pesel",
    "PT": "pt.cc",
    "RO": "ro.cnp",
    "SE": "se.personnummer",
    "SI": "si.emso",
    "SK": "sk.rc",
    "TH": "th.pin",
    "TR": "tr.tckimlik",
    "ZA": "za.idnr",
}

# Social security numbers, checked on the employee's SSN No. Only countries
# where it is a separate number from the national identity number.
SSN_RULES = {
    "AT": "at.vnr",
    "CA": "ca.sin",
    "CH": "ch.ssn",
    "FR": "fr.nir",
    "GR": "gr.amka",
    "US": "us.ssn",
}

RULES = {
    IDENTIFICATION: IDENTIFICATION_RULES,
    SSN: SSN_RULES,
}

FEMALE = "female"
MALE = "male"
_GENDERS = {"F": FEMALE, "M": MALE}

# Error codes carried by InvalidNumber. The Odoo layer turns them into
# translated messages.
ERR_LENGTH = "length"
ERR_FORMAT = "format"
ERR_CHECKSUM = "checksum"
ERR_COMPONENT = "component"
ERR_INVALID = "invalid"

_ERROR_CODES = (
    (InvalidLength, ERR_LENGTH),
    (InvalidFormat, ERR_FORMAT),
    (InvalidChecksum, ERR_CHECKSUM),
    (InvalidComponent, ERR_COMPONENT),
)


class InvalidNumber(ValueError):
    """Raised when a number fails its country's check."""

    def __init__(self, code, number):
        super().__init__(f"{code}: {number!r}")
        self.code = code
        self.number = number


@dataclass(frozen=True)
class Checked:
    """A number that passed its check, with what could be read from it."""

    number: str
    birth_date: date | None = None
    gender: str | None = None


@dataclass(frozen=True)
class Rule:
    field: str
    country_code: str
    module: object

    @property
    def name(self):
        """What kind of number this is, from the stdnum module docstring.

        For example "BSN (Burgerservicenummer, the Dutch citizen
        identification number)".
        """
        lines = (self.module.__doc__ or "").strip().splitlines()
        return lines[0].strip().rstrip(".") if lines else self.country_code

    def check(self, number):
        """Validate ``number`` and return a :class:`Checked`.

        Raises :class:`InvalidNumber` when the number is not valid.
        """
        try:
            compact = str(self.module.validate(number))
        except ValidationError as error:
            code = next(
                (code for kind, code in _ERROR_CODES if isinstance(error, kind)),
                ERR_INVALID,
            )
            raise InvalidNumber(code, number) from None
        return Checked(
            number=compact,
            birth_date=self._birth_date(compact),
            gender=self._gender(compact),
        )

    def try_check(self, number):
        """Like :meth:`check`, but returns None instead of raising."""
        try:
            return self.check(number)
        except InvalidNumber:
            return None

    def _birth_date(self, number):
        get_birth_date = getattr(self.module, "get_birth_date", None)
        if not get_birth_date:
            return None
        try:
            born = get_birth_date(number)
        except ValueError:
            return None
        return born.date() if isinstance(born, datetime) else born

    def _gender(self, number):
        get_gender = getattr(self.module, "get_gender", None)
        if not get_gender:
            return None
        try:
            return _GENDERS.get(get_gender(number))
        except ValueError:
            return None


@lru_cache(maxsize=None)
def _load(module_name):
    try:
        return importlib.import_module(f"stdnum.{module_name}")
    except ImportError:
        return None


def get_rule(field, country_code):
    """The :class:`Rule` for ``field`` and an ISO country code, or None."""
    module_name = RULES.get(field, {}).get((country_code or "").upper())
    module = _load(module_name) if module_name else None
    return Rule(field, country_code.upper(), module) if module else None


def supported_country_codes():
    """Country codes with at least one check in the installed stdnum."""
    return {
        code
        for field, rules in RULES.items()
        for code in rules
        if get_rule(field, code)
    }
