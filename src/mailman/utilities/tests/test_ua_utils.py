# Copyright (C) 2023 by the Free Software Foundation, Inc.
#
# This file is part of GNU Mailman.
#
# GNU Mailman is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version.
#
# GNU Mailman is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
# more details.
#
# You should have received a copy of the GNU General Public License along with
# GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

import idna
import unittest

from mailman.utilities.ua_utils import (
    convert_to_alabel,
    transform_email_domain_to_ascii,
    transform_email_to_utf8,
    validate_and_transform_to_utf8,
)
from parameterized import parameterized


parametrized_domain_name = [
    ("野菜と肉.com", "xn--o9jw62v5cc81t.com", "野菜と肉.com"),
    ("testé.dé", "xn--test-epa.xn--d-bga", "testé.dé"),
    ("المديلمنتدب.com", "xn--mgbcftb7jbgck5b.com", "المديلمنتدب.com"),
    ("faß.de", "xn--fa-hia.de", "faß.de"),
    ("例題.イオ", "xn--fsqr78o.xn--eckm", "例題.イオ"),
    ("例題.xn--eckm", "xn--fsqr78o.xn--eckm", "例題.イオ")
]

parametrized_international_email = [
    ("食べる人@野菜と肉.com", "食べる人@xn--o9jw62v5cc81t.com"),
    ("çà@testé.dé", "çà@xn--test-epa.xn--d-bga"),
    ("المديلمنتدب@نامه‌ای.com", "المديلمنتدب@xn--mgba3gch31f060k.com"),
    ("dåkiØ@faß.de", "dåkiØ@xn--fa-hia.de")]


class TestDomainTranslate(unittest.TestCase):

    @parameterized.expand(parametrized_domain_name)
    def test_normal_utf8_string(self, domain, aLabel, domain_utf8):
        result = convert_to_alabel(domain)
        self.assertEqual(result, aLabel)

    def test_too_long_domain_name(self):
        long_domain_name = "x" * 64
        long_domain_name += ".com"
        self.assertRaises(idna.IDNAError, convert_to_alabel, long_domain_name)

    def test_too_short_domain_name(self):
        self.assertRaises(idna.IDNAError, convert_to_alabel, '')

    @parameterized.expand(parametrized_domain_name)
    def test_convert_to_utf8(self, domain, alabel, domain_utf8):
        result = validate_and_transform_to_utf8(alabel)
        self.assertEqual(result, domain_utf8)

    @parameterized.expand(parametrized_international_email)
    def test_transform_to_ascii(self, email, expected):
        result = transform_email_domain_to_ascii(email)
        self.assertEqual(result, expected)

    @parameterized.expand(parametrized_international_email)
    def test_transform_email_to_ascii(self, expected, email):
        result = transform_email_to_utf8(email)
        self.assertEqual(result, expected)
