import os
import shutil
import tempfile
import unittest

from mailman.app import membership
from mailman.app.lifecycle import create_list
from mailman.config import config
from mailman.database.transaction import transaction
from mailman.email.message import Message
from mailman.interfaces.bounce import IBounceProcessor
from mailman.interfaces.member import AlreadySubscribedError
from mailman.interfaces.subscriptions import ISubscriptionService, RequestRecord
from mailman.interfaces.usermanager import IUserManager
from mailman.plugins.activitylog.plugin import ActivityLogPlugin
from mailman.testing.helpers import (
    set_preferred,
    specialized_message_from_string as mfs,
    subscribe,
)
from mailman.testing.layers import ConfigLayer, SMTPLayer
from mailman.utilities.datetime import now
from mailman.utilities.modules import find_name
from zope.component import getUtility


class _ActivityLogMixin:
    def setUp(self):
        super().setUp()
        self._tmpdir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self._tmpdir)
        self._plugin_cfg = os.path.join(self._tmpdir, 'activitylog.cfg')
        with open(self._plugin_cfg, 'w', encoding='utf-8') as fp:
            fp.write("""\
[activitylog]
path: {path}
rotation: yearly
use_domain_dirs: yes
default_enabled: yes
""".format(path=self._tmpdir))
        self._config_name = 'activitylog plugin'
        config.push(self._config_name, """\
[plugin.activitylog]
class: activitylog.plugin.ActivityLogPlugin
enabled: yes
configuration: {cfg}
""".format(cfg=self._plugin_cfg))
        self.addCleanup(config.pop, self._config_name)
        plugin = ActivityLogPlugin()
        plugin.name = 'activitylog'
        plugin.post_hook()
        self._mlist = create_list('test@example.com')

    def _log_path(self):
        return os.path.join(self._tmpdir, 'example.com', 'test.changelog-2005')

    def _log_lines(self):
        with open(self._log_path(), 'r', encoding='utf-8') as fp:
            return [line.rstrip() for line in fp]

    def _write_plugin_config(self, body):
        with open(self._plugin_cfg, 'w', encoding='utf-8') as fp:
            fp.write(body)


class TestActivityLogMembership(_ActivityLogMixin, unittest.TestCase):
    layer = ConfigLayer

    def test_subscribe_and_signoff(self):
        member = subscribe(self._mlist, 'Anne', email='anne@example.com')
        with transaction():
            member.unsubscribe()
        lines = self._log_lines()
        self.assertEqual(lines[0], '20050801074923 SUBCOUNT 1')
        self.assertEqual(lines[1], '20050801074923 SUBSCRIBE anne@example.com')
        self.assertEqual(lines[2], '20050801074923 SIGNOFF anne@example.com')

    def test_add_and_readd(self):
        record = RequestRecord('anne@example.com', 'Anne Person')
        with transaction():
            membership.add_member(self._mlist, record)
        with transaction():
            with self.assertRaises(AlreadySubscribedError):
                membership.add_member(self._mlist, record)
        lines = self._log_lines()
        self.assertEqual(lines[1], '20050801074923 ADD anne@example.com Anne Person')
        self.assertEqual(
            lines[2], '20050801074923 READD anne@example.com Anne Person')

    def test_autodel_uses_domain_directory_and_reason(self):
        subscribe(self._mlist, 'Anne', email='anne@example.com')
        msg = Message()
        msg['Message-ID'] = '<bounce@example.com>'
        msg.set_payload(
            '5.1.1 User unknown in virtual alias table')
        processor = getUtility(IBounceProcessor)
        with transaction():
            processor.register(self._mlist, 'anne@example.com', msg)
        from mailman.model import bounce as bounce_model
        with transaction():
            bounce_model.delete_member(
                self._mlist, 'anne@example.com', admin_notif=False, userack=False)
        lines = self._log_lines()
        self.assertEqual(
            lines[2],
            '20050801074923 AUTODEL anne@example.com 5.1.1 User unknown in virtual alias table')

    def test_subscription_service_leave_logs_signoff(self):
        subscribe(self._mlist, 'Anne', email='anne@example.com')
        service = getUtility(ISubscriptionService)
        with transaction():
            service.leave(self._mlist.list_id, 'anne@example.com')
        lines = self._log_lines()
        self.assertEqual(lines[2], '20050801074923 SIGNOFF anne@example.com')

    def test_bulk_unsubscribe_logs_delete(self):
        subscribe(self._mlist, 'Anne', email='anne@example.com')
        service = getUtility(ISubscriptionService)
        with transaction():
            success, fail = service.unsubscribe_members(
                self._mlist.list_id, ['anne@example.com'])
        self.assertEqual(success, {'anne@example.com'})
        self.assertEqual(fail, set())
        lines = self._log_lines()
        self.assertEqual(lines[2], '20050801074923 DELETE anne@example.com')

    def test_preferred_address_change_logs_change(self):
        manager = getUtility(IUserManager)
        with transaction():
            anne = manager.create_user('anne@example.com', 'Anne Person')
            set_preferred(anne)
            anne.preferred_address.verified_on = now()
            self._mlist.subscribe(anne)
            new_address = anne.register('aperson@example.com')
            new_address.verified_on = now()
            anne.preferred_address = new_address
        lines = self._log_lines()
        self.assertEqual(
            lines[2], '20050801074923 CHANGE anne@example.com aperson@example.com')

    def test_explicit_address_change_logs_change(self):
        manager = getUtility(IUserManager)
        with transaction():
            anne = manager.create_user('anne@example.com', 'Anne Person')
            set_preferred(anne)
            anne.preferred_address.verified_on = now()
            old_address = anne.preferred_address
            member = self._mlist.subscribe(old_address)
            new_address = anne.register('aperson@example.com')
            new_address.verified_on = now()
            member.address = new_address
        lines = self._log_lines()
        self.assertEqual(
            lines[2], '20050801074923 CHANGE anne@example.com aperson@example.com')

    def test_monthly_rotation_uses_year_month_suffix(self):
        self._write_plugin_config("""\
[activitylog]
path: {path}
rotation: monthly
use_domain_dirs: yes
default_enabled: yes
""".format(path=self._tmpdir))
        subscribe(self._mlist, 'Anne', email='anne@example.com')
        monthly_path = os.path.join(
            self._tmpdir, 'example.com', 'test.changelog-2005-08')
        with open(monthly_path, 'r', encoding='utf-8') as fp:
            lines = [line.rstrip() for line in fp]
        self.assertEqual(lines[0], '20050801074923 SUBCOUNT 1')
        self.assertEqual(lines[1], '20050801074923 SUBSCRIBE anne@example.com')


class TestActivityLogPosting(_ActivityLogMixin, unittest.TestCase):
    layer = SMTPLayer

    def test_post_logs_after_successful_delivery(self):
        subscribe(self._mlist, 'Anne', email='anne@example.org')
        deliver = find_name(config.mta.outgoing)
        msg = mfs("""\
From: anne@example.org
To: test@example.com
Subject: Very important email

Hello
""")
        msgdata = dict(recipients=['anne@example.org'], to_list=True)
        deliver(self._mlist, msg, msgdata)
        lines = self._log_lines()
        self.assertEqual(lines[2], '20050801074923 POST anne@example.org Very important email')
