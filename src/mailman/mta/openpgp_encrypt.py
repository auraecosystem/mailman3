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

"""Encrypt with OpenPGP."""

import logging
dlog = logging.getLogger('mailman.debug')
elog = logging.getLogger('mailman.error')

from mailman.utilities import autocrypt
from public import public

@public
class OpenPGPEncryptMixin:
    """Encrypt the message using OpenPGP.

    This is a mixin class, encrypting the message using OpenPGP.  The
    methods it provides are intended to be called from a concrete base
    class.
    """

    def autocrypt_encrypt(self, mlist, msg, msgdata):
        """Opportunistically encrypt the message using Autocrypt.
        """
        address = self.__get_address(msgdata)
        if not address:
            return

        # Compute the Autocrypt recommendation.
        try:
            autocrypt.recommendation(address)
        except autocrypt.DontEncrypt as e:
            dlog.info(f"autocrypt_encrypt({address.email}): {e}")
            return

        try:
            autocrypt.encrypt_wrap(address.ac_public_key, msg)
        except Exception as e:
            elog.info(f"autocrypt_encrypt({address.email}): {e}")
            return

        dlog.info(f"autocrypt_encrypt({address.email}): success")

    def __get_address(self, msgdata):
        member = msgdata.get('member')
        if member is not None:
            # Calculate the extra personalization dictionary.
            # member.subscriber can be a User instance or an Address instance, and
            # member.address can be None and so can member._user.preferred_address.
            if member._address is not None:
                return member._address
            else:
                return (member._user.preferred_address or
                        list(member._user.addresses)[0])
        else:
            return None
