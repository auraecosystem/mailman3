# Copyright (C) 2026 by the Free Software Foundation, Inc.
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

"""Tests for the backup and export utilities."""

import unittest

from mailman.app.lifecycle import create_list
from mailman.interfaces.archiver import ArchivePolicy
from mailman.interfaces.member import DeliveryMode, MemberRole
from mailman.interfaces.usermanager import IUserManager
from mailman.testing.layers import ConfigLayer
from mailman.utilities.backup import (
    _coerce_for_json,
    export_list,
    export_list_config,
)
from unittest.mock import patch, PropertyMock
from zope.component import getUtility


class TestListExport(unittest.TestCase):
    layer = ConfigLayer

    def setUp(self):
        self.mlist = create_list('testlist@example.com')
        # Non-default scalar configs
        self.mlist.display_name = 'Test List Display Name'
        self.mlist.description = 'A test list for backups.'
        self.mlist.archive_policy = ArchivePolicy.private
        self.mlist.advertised = False

        user_manager = getUtility(IUserManager)

        # 1. Member
        addr1 = user_manager.create_address('member@example.com')
        member1 = self.mlist.subscribe(
            addr1,
            role=MemberRole.member,
            send_welcome_message=False,
            admin_notify_mchanges=False,
        )
        member1.preferences.delivery_mode = DeliveryMode.mime_digests

        # 2. Owner
        addr2 = user_manager.create_address('owner@example.com')
        self.mlist.subscribe(
            addr2,
            role=MemberRole.owner,
            send_welcome_message=False,
            admin_notify_mchanges=False,
        )

        # 3. Moderator
        addr3 = user_manager.create_address('moderator@example.com')
        self.mlist.subscribe(
            addr3,
            role=MemberRole.moderator,
            send_welcome_message=False,
            admin_notify_mchanges=False,
        )

        self._backup = export_list(self.mlist)

    def test_top_level_structure(self):
        self.assertEqual(
            self._backup['schema_version'], '1.0')
        self.assertEqual(
            self._backup['fqdn_listname'],
            'testlist@example.com')

        self.assertIn('exported_at', self._backup)
        self.assertTrue(
            isinstance(self._backup['exported_at'], str))
        self.assertGreater(
            len(self._backup['exported_at']), 0)

        self.assertIn('_warnings', self._backup)
        self.assertTrue(
            isinstance(self._backup['_warnings'], list))
        self.assertGreater(
            len(self._backup['_warnings']), 0)

        self.assertNotIn(
            'moderator_password', self._backup['config'])

    def test_config_section(self):
        self.assertIn('config', self._backup)
        config = self._backup['config']
        self.assertTrue(isinstance(config, dict))

        # Check non-default scalar values
        self.assertEqual(
            config['display_name'],
            'Test List Display Name')
        self.assertEqual(
            config['description'],
            'A test list for backups.')
        self.assertEqual(
            config['archive_policy'], 'private')
        self.assertEqual(config['advertised'], False)

    def test_content_filters_section(self):
        self.assertIn('content_filters', self._backup)
        cf = self._backup['content_filters']
        self.assertTrue(isinstance(cf, dict))

        self.assertIn('filter_types', cf)
        self.assertIn('pass_types', cf)
        self.assertIn('filter_extensions', cf)
        self.assertIn('pass_extensions', cf)

        self.assertTrue(
            isinstance(cf['filter_types'], list))
        self.assertTrue(
            isinstance(cf['pass_types'], list))
        self.assertTrue(
            isinstance(cf['filter_extensions'], list))
        self.assertTrue(
            isinstance(cf['pass_extensions'], list))

    def test_members_section(self):
        self.assertIn('members', self._backup)
        members = self._backup['members']
        self.assertTrue(isinstance(members, list))
        self.assertEqual(len(members), 3)

        emails = [m['email'] for m in members]
        self.assertIn('member@example.com', emails)
        self.assertIn('owner@example.com', emails)
        self.assertIn('moderator@example.com', emails)

        # Find the specific member to verify enum coercion
        member_record = next(
            m for m in members
            if m['email'] == 'member@example.com')

        expected_keys = {
            'email', 'display_name', 'role',
            'delivery_mode', 'delivery_status',
            'moderation_action', 'subscription_mode',
            'verified_on'
        }
        for key in expected_keys:
            self.assertIn(key, member_record)

        self.assertEqual(
            member_record['delivery_mode'], 'mime_digests')
        self.assertEqual(
            member_record['role'], 'member')

    def test_coerce_bytes(self):
        """bytes values are decoded to UTF-8 strings."""
        self.assertEqual(
            _coerce_for_json(b'hello'), 'hello')

    def test_export_config_skips_failing_attrs(self):
        """Attributes that raise on access are skipped."""
        with patch.object(
            type(self.mlist), 'display_name',
            new_callable=PropertyMock,
            side_effect=RuntimeError('boom')
        ):
            config = export_list_config(self.mlist)
        self.assertNotIn('display_name', config)

    def test_export_config_skips_callables(self):
        """Callable attributes are excluded from config."""
        with patch.object(
            type(self.mlist), 'display_name',
            new_callable=PropertyMock,
            return_value=lambda: 'test'
        ):
            config = export_list_config(self.mlist)
        self.assertNotIn('display_name', config)

    def test_restore_not_implemented(self):
        """restore_list raises NotImplementedError until engine is built."""
        from mailman.interfaces.backup_manager import IBackupManager
        from zope.component import getUtility
        manager = getUtility(IBackupManager)
        with self.assertRaises(NotImplementedError):
            manager.restore_list({})
