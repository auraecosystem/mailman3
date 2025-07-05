# Copyright (C) 2023-2024 by the Free Software Foundation, Inc.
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

"""Ingest Autocrypt header and update state."""

import logging

from datetime import datetime
from email import utils
from mailman.config import config
from mailman.core.i18n import _
from mailman.interfaces.handler import IHandler
from mailman.interfaces.usermanager import IUserManager
from mailman.utilities import autocrypt
from mailman.utilities.datetime import now
from public import public
from zope.interface import implementer
from zope.component import getUtility

elog = logging.getLogger('mailman.error')
dlog = logging.getLogger('mailman.debug')

def process(mlist, msg, msgdata):
    # Get `address`.
    from_address = utils.parseaddr(msg.get('from', 'unknown sender'))[1]
    user_manager = getUtility(IUserManager)
    address = user_manager.get_address(from_address)
    if not address:
        dlog.info(f"autocrypt-ingest({from_address}): no corresponding address")
        return

    # Compute effective_date of the message, either the sender
    # timestamp, or now if there is an error with that or it lies in
    # the future.
    now_frozen = now()
    try:
        effective_date = datetime.fromtimestamp(
            utils.mktime_tz(utils.parsedate_tz(msg['date'])))

        if effective_date > now_frozen:
            effective_date = now_frozen
    except:
        effective_date = now_frozen

    # Update last_seen.  This helps us to detect clients that stopped
    # using Autocrypt.
    address.ac_last_seen = effective_date

    # Commit now, so that we keep at least the ac_last_seen update.
    config.db.commit()

    # Now we actually parse the header.
    updated = False
    for h in msg.get_all('autocrypt', []):
        addr, prefer_encrypt, cert = autocrypt.parse_autocrypt_header(h)

        # If the From: header doesn't match the address in the
        # Autocrypt header, it must be ignored.
        if addr != from_address:
            continue

        # Update the rest of the Autocrypt state.
        address.ac_autocrypt_timestamp = effective_date
        address.ac_public_key = bytearray(cert)
        address.ac_prefer_encrypt = prefer_encrypt
        updated = True

    # Commit all Autocrypt updates in one transaction to avoid a DoS
    # vector.
    config.db.commit()
    dlog.info(f"autocrypt-ingest({address.email}): {'updated' if updated else 'not updated'}")

@public
@implementer(IHandler)
class AutocryptIngest:
    """Ingest Autocrypt header and update state."""

    name = 'autocrypt-ingest'
    description = _('Ingest Autocrypt header and update state.')

    def process(self, mlist, msg, msgdata):
        """See `IHandler`."""
        try:
            process(mlist, msg, msgdata)
        except Exception as e:
            elog.error(f"autocrypt-ingest: failed to ingest Autocrypt header: {e}")
