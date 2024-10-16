# Copyright (C) 2009-2023 by the Free Software Foundation, Inc.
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

"""Email address validation."""

import re

from email_validator import validate_email, EmailSyntaxError
from public import public
from zope.interface import implementer

from mailman.interfaces.address import (
    IEmailValidator,
    InvalidEmailAddressError,
)
from mailman.utilities.email import split_email


@public
@implementer(IEmailValidator)
class Validator:
    """An email address validator."""

    def is_valid(self, email):
        """See `IEmailValidator`."""
        if not email:
            return False
        try:
            # Validate the email address.
            validate_email(
                email, allow_quoted_local=True, check_deliverability=False)
            return True
        except EmailSyntaxError:
            return self._validate_email(email)
        except Exception:
            return False

    def _validate_email(self, email: str) -> bool:
        """
        Perform a more relax validation on characters used in the email.
        'email_validator' does not allow an email to have two '@' characters.
        """
        # What other characters should be allowed?
        valid_local = re.compile("[-0-9a-z!#$%&'*+./=?@_`{}~]", re.IGNORECASE)
        # Strictly speaking, both ^ and | are allowed and others are allowed
        # in quoted local parts, but this can open the door to certain web
        # exploits so we don't allow them.
        valid_domain = re.compile('[-a-z0-9]', re.IGNORECASE)
        # These are the only characters allowed in domain parts.
        try:
            user, domain_parts = split_email(email)
            # Strip quotes from quoted local.
            user = re.sub('^"(.*)"$', r'\1', user)
            if not user or len(valid_local.sub('', user)) > 0:
                return False
            # Local, unqualified addresses are not allowed.
            if not domain_parts:
                return False
            if len(domain_parts) < 2:
                return False
            for p in domain_parts:
                if (len(p) == 0 or p[0] == '-'
                        or len(valid_domain.sub('', p)) > 0):
                    return False
            return True
        except Exception:
            return False

    def validate(self, email):
        """Validate an email address.

        :param address: An email address.
        :type address: string
        :raise InvalidEmailAddressError: when the address is deemed invalid.
        """
        if not self.is_valid(email):
            raise InvalidEmailAddressError(email)
