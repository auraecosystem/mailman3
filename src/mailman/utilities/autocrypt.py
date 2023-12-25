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

"""OpenPGP utilities and Autocrypt support."""

from datetime import timedelta
import email
from email.encoders import encode_7or8bit
from email.mime.base import MIMEBase
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication

import mailman_sequoia

class DontEncrypt(Exception):
    pass

def recommendation(address):
    # - Determine if encryption is possible
    if not address.ac_public_key:
        raise DontEncrypt('no key')

    try:
        encrypt_possible_for(address.ac_public_key)
    except Exception as e:
        raise DontEncrypt('unusable key') from e

    # - Preliminary Recommendation
    #
    #   If autocrypt_timestamp is more than 35 days older than
    #   last_seen, set preliminary-recommendation to discourage.
    ac_back_off = timedelta(days=35)
    if address.ac_autocrypt_timestamp - address.ac_last_seen > ac_back_off:
        # User stopped using Autocrypt.
        raise DontEncrypt('user quit autocrypt')

    # - Deciding to Encrypt by Default
    #
    #   The final phase turns on encryption by setting
    #   ui-recommendation to encrypt in two scenarios:
    #
    #   - ...
    #   - If the preliminary-recommendation is available and
    #     both peers[to-addr].prefer_encrypt and
    #     accounts[from-addr].prefer_encrypt are mutual.
    our_prefer_encrypt = 'mutual' # XXX
    if not (our_prefer_encrypt == 'mutual'
            and address.ac_prefer_encrypt == 'mutual'):
        raise DontEncrypt('user opt-out')

    # No exception, we'll encrypt.

def encrypt_wrap(cert, msg):
    # First, we extract the current content, and create a new MIME
    # node for it.
    content = msg.get_payload()
    content_maintype = msg.get_content_maintype()
    content_subtype = msg.get_content_subtype()
    if content_maintype == "multipart":
        plaintext = MIMEMultipart(content_subtype,
                                  policy=email.policy.compat32)
    else:
        plaintext = MIMEBase(content_maintype, content_subtype,
                             policy=email.policy.compat32)
    plaintext.set_payload(content)

    # Now, we encrypt the new MIME node.
    ciphertext = encrypt_for(cert, plaintext.as_bytes())

    # Then, we wrap it into a multipart/encrypted.
    part1 = MIMEApplication(_data='Version: 1',
                            _subtype='pgp-encrypted',
                            policy=email.policy.compat32,
                            _encoder=encode_7or8bit)
    part1.set_charset('us-ascii')

    part2 = MIMEApplication(_data=ciphertext,
                            _subtype='octet-stream',
                            policy=email.policy.compat32,
                            _encoder=encode_7or8bit)
    part2.set_charset('us-ascii')

    part0 = MIMEMultipart('encrypted', protocol='application/pgp-encrypted')
    part0.set_payload([part1, part2])

    # Finally, we mutate msg in-place, replacing the content with the
    # encrypted message, and update the Content-Type header.
    msg.set_payload(part0.get_payload())
    msg.set_type('multipart/encrypted')
    msg.set_param('protocol', 'application/pgp-encrypted')

    # To finish, remove signatures that we broke in the process.
    del msg['dkim-signature']

# Here, we wrap the low-level functions.  This gives us a place to
# document the interface, test it, and we can add tracing on the
# Python side if we want to.

def cert_fingerprint(cert):
    return mailman_sequoia.cert_fingerprint(cert)

def encrypt_possible_for(cert):
    return mailman_sequoia.encrypt_possible_for(cert)

def encrypt_for(cert, msg):
    return mailman_sequoia.encrypt_for(cert, msg)

def parse_autocrypt_header(value):
    return mailman_sequoia.parse_autocrypt_header(value)
