# Copyright (C) 2025 by the Free Software Foundation, Inc.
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

"""Test the `invalid-approved` handler."""

import unittest

from mailman.app.lifecycle import create_list
from mailman.config import config
from mailman.rules import approved, invalid_approved
from mailman.testing.helpers import specialized_message_from_string as mfs
from mailman.testing.layers import ConfigLayer


class TestInvalidApproved(unittest.TestCase):
    """Test the invalid-approved handler."""

    layer = ConfigLayer

    def setUp(self):
        self._mlist = create_list('test@example.com')
        self._mlist.moderator_password = config.password_context.encrypt(
            'super secret')
        self._rule = invalid_approved.InvalidApproved()
        self._approved_rule = approved.Approved()
        self._msg = mfs("""\
From: anne@example.com
To: test@example.com
Subject: A Message with non-ascii body
Message-ID: <ant>
MIME-Version: 1.0

A message body.
""")

    def test_no_approved_header(self):
        msgdata = {}
        self._approved_rule.check(self._mlist, self._msg, msgdata)
        result = self._rule.check(self._mlist, self._msg, msgdata)
        self.assertFalse(result)
        self.assertNotIn('moderation_reasons', msgdata)

    def test_valid_password(self):
        self._msg['Approved'] = 'super secret'
        msgdata = {}
        result = self._approved_rule.check(self._mlist, self._msg, msgdata)
        self.assertTrue(result)
        self.assertTrue(msgdata.get('has_approved'))

    def test_invalid_password_returns_reason(self):
        self._msg['Approved'] = 'not the password'
        msgdata = {}
        self._approved_rule.check(self._mlist, self._msg, msgdata)
        result = self._rule.check(self._mlist, self._msg, msgdata)
        self.assertTrue(result)
        self.assertEqual(
            msgdata['moderation_reasons'],
            ['The Approved password did not match'])

    def test_invalid_password_pseudo_header(self):
        self._msg.set_payload("""\
Approved: not the password
A message body.
""")
        msgdata = {}
        self._approved_rule.check(self._mlist, self._msg, msgdata)
        result = self._rule.check(self._mlist, self._msg, msgdata)
        self.assertTrue(result)
        self.assertIn('moderation_reasons', msgdata)

    def test_has_approved_false(self):
        msgdata = {'has_approved': False}
        result = self._rule.check(self._mlist, self._msg, msgdata)
        self.assertFalse(result)

    def test_has_approved_true(self):
        msgdata = {'has_approved': True}
        result = self._rule.check(self._mlist, self._msg, msgdata)
        self.assertTrue(result)
        self.assertEqual(
            msgdata['moderation_reasons'],
            ['The Approved password did not match'])
