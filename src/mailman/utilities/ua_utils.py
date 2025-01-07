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
import logging

from mailman.utilities.email import split_email


logger = logging.getLogger("mailman.core")


def convert_to_alabel(domain):
    """
    Convert a domain name from U-Label to A-Label
    :param domain: The domain name
    :return the conversion result
    """
    try:
        # Encode the domain name in A-Label to be used by DNS, etc. client.
        # IDNA package is fully IDNA 2008 compliant
        domain_a_label = idna.encode(domain, uts46=True).decode('ascii')
        logger.info(
            f"Domain '{domain}' converted in A-Label is '{domain_a_label}'")
        return domain_a_label
    except idna.IDNAError as e:
        # The label is invalid as per IDNA 2008
        logger.error(f"Domain '{domain}' is invalid: {e}")
        raise e
    except Exception as e:
        # Unexpected exception
        logger.error(f"ERROR: {e}")
        # as this does not seem to be an IDNA related exception, always raise
        raise e


def transform_email_domain_to_ascii(email):
    local_part, domain = split_email(email)
    if domain is not None:
        domain_alabel = convert_to_alabel(".".join(domain))
        return '{}@{}'.format(local_part, domain_alabel)
    return email


def transform_email_to_utf8(email):
    local_part, domain = split_email(email)
    if domain is not None:
        domain_utf8 = validate_and_transform_to_utf8(".".join(domain))
        return '{}@{}'.format(local_part, domain_utf8)
    return email


def validate_and_transform_to_utf8(domain):
    if 'xn--' in domain:
        return idna.decode(domain)
    return domain
