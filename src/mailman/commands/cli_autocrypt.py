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

"""Start/stop/reopen/restart commands."""

import sys
import click
import logging

from mailman.config import config
from mailman.core.i18n import _
from mailman.interfaces.command import ICLISubCommand
from mailman.interfaces.usermanager import IUserManager
from mailman.utilities import autocrypt
from mailman.utilities.options import I18nCommand
from public import public
from zope.interface import implementer
from zope.component import getUtility

dlog = logging.getLogger('mailman.debug')

@click.command(
    cls=I18nCommand,
    help=_('Query the Autocrypt state of the given peer.'))
@click.argument('address')
@click.pass_context
def autocrypt_peer(ctx, address):
    user_manager = getUtility(IUserManager)
    addr = user_manager.get_address(address)
    if not addr:
        print(f"{address}: not found in database", file=sys.stderr)
        sys.exit(1)

    fingerprint = "-"
    usable = "-"
    if addr.ac_public_key:
        try:
            fingerprint = autocrypt.cert_fingerprint(addr.ac_public_key)
        except:
            fingerprint = "-"

        try:
            autocrypt.encrypt_possible_for(addr.ac_public_key)
            usable = "yes"
        except Exception as e:
            usable = f"no: {e}"

    print(f"       Autocrypt status for: {addr}")
    print(f"          last message seen: {addr.ac_last_seen or '-'}")
    print(f"last autocrypt message seen: {addr.ac_autocrypt_timestamp or '-'}")
    print(f"             prefer-encrypt: {addr.ac_prefer_encrypt or 'nopreference'}")
    print(f"           cert fingerprint: {fingerprint}")
    print(f"                cert usable: {usable}")


@public
@implementer(ICLISubCommand)
class AutocryptPeer:
    name = 'autocrypt-peer'
    command = autocrypt_peer


@click.command(
    cls=I18nCommand,
    help=_('Clear the Autocrypt state of the given peer.'))
@click.argument('address')
@click.pass_context
def autocrypt_peer_reset(ctx, address):
    user_manager = getUtility(IUserManager)
    addr = user_manager.get_address(address)
    if not addr:
        print(f"{address}: not found in database", file=sys.stderr)
        sys.exit(1)

    addr.ac_last_seen = None
    addr.ac_autocrypt_timestamp = None
    addr.ac_prefer_encrypt = None
    addr.ac_public_key = None
    config.db.commit()


@public
@implementer(ICLISubCommand)
class AutocryptPeerReset:
    name = 'autocrypt-peer-reset'
    command = autocrypt_peer_reset
