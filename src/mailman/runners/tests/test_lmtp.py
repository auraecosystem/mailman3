# Copyright (C) 2012-2025 by the Free Software Foundation, Inc.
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

"""Tests for the LMTP server."""

import os
import smtplib
import unittest

from datetime import datetime
from mailman.app.lifecycle import create_list
from mailman.config import config
from mailman.database.transaction import transaction
from mailman.interfaces.domain import IDomainManager
from mailman.runners.lmtp import LMTPHandler
from mailman.testing.helpers import (
    get_lmtp_client,
    get_queue_messages,
    LogFileMark,
)
from mailman.testing.layers import LMTPLayer
from types import SimpleNamespace
from unittest import mock
from zope.component import getUtility


class TestLMTPBase(unittest.TestCase):
    def _must_lmtp_sendmail(self, *args, **kwargs):
        mark = LogFileMark('mailman.smtp')
        try:
            return self._lmtp.sendmail(*args, *kwargs)
        except Exception as e:
            log = f"\n{mark.read()}".replace("\n", "\n  LMTP runner log: ")
            raise Exception(
                f"LMTP runner may have failed: {log}",
            ) from e


class TestLMTP(TestLMTPBase):
    """Test various aspects of the LMTP server."""

    layer = LMTPLayer

    def setUp(self):
        with transaction():
            self._mlist = create_list('test@example.com')
        self._lmtp = get_lmtp_client(quiet=True)
        self._lmtp.lhlo('remote.example.org')
        self.addCleanup(self._lmtp.close)

    def test_unixfrom_in_message(self):
        # Ensure a unixfrom is added to the message object.
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: Test unixfrom
Message-ID: <msg@example.com>

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual('anne@example.com', items[0].msg.get_unixfrom())

    def test_message_id_supplied_if_missing(self):
        # A Message-ID header is generated if the message doesn't have one.
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: This has no Message-ID header

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertIsNotNone(items[0].msg.get('message-id'))

    def test_bogus_message_id_is_fixed(self):
        # fix bogus Message-ID with []
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: Bogus [] Message-ID
Message-ID: [bogus@example.com]

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual('<bogus@example.com>', items[0].msg.get('message-id'))

    def test_other_bogus_message_id_is_fixed(self):
        # fix bogus Message-ID with <[]>
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: Bogus <[]> Message-ID
Message-ID: <[bogus@example.com]>

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual('<bogus@example.com>', items[0].msg.get('message-id'))

    def test_message_id_hash_is_added(self):
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Message-ID: <ant>
Subject: This has a Message-ID but no Message-ID-Hash

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual(items[0].msg['message-id-hash'],
                         'MS6QLWERIJLGCRF44J7USBFDELMNT2BW')

    def test_original_message_id_hash_is_overwritten(self):
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Message-ID: <ant>
Message-ID-Hash: IGNOREME
Subject: This has a Message-ID but no Message-ID-Hash

""")
        items = get_queue_messages('in', expected_count=1)
        all_headers = items[0].msg.get_all('message-id-hash')
        self.assertEqual(len(all_headers), 1)
        self.assertEqual(items[0].msg['message-id-hash'],
                         'MS6QLWERIJLGCRF44J7USBFDELMNT2BW')

    def test_received_time(self):
        # The LMTP runner adds a `received_time` key to the metadata.
        self._must_lmtp_sendmail('anne@example.com', ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: This has no Message-ID header
Message-ID: <ant>

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual(items[0].msgdata['received_time'],
                         datetime(2005, 8, 1, 7, 49, 23))

    def test_defective_message(self):
        # A message with defects should be rejected and logged.
        mark = LogFileMark('mailman.smtp')
        with self.assertRaises(smtplib.SMTPDataError) as ex:
            self._lmtp.sendmail('anne@example.com',
                                ['test@example.com'], """\
From: anne@example.com
To: test@example.com
Subject: This is a defective message
Message-ID: <ant>
Body line with no separator

Body
""")
        self.assertEqual(501, ex.exception.smtp_code)
        self.assertEqual(ex.exception.smtp_error, b'Message has defects: '
                         b'[MissingHeaderBodySeparatorDefect()]')
        self.assertRegex(mark.read(), 'Message <ant> rejected with defects\n'
                         '.*[MissingHeaderBodySeparatorDefect()]')

    def test_defective_message_multiple_recipients_returns_per_recipient_501(
            self):
        with transaction():
            create_list('test2@example.com')
        handler = LMTPHandler()
        envelope = SimpleNamespace(
            mail_from='anne@example.com',
            rcpt_tos=['test@example.com', 'test2@example.com'],
            rcpt_options=[],
            content=b"""\
From: anne@example.com
To: test@example.com, test2@example.com
Subject: This is a defective message
Message-ID: <multi-defect>
Body line with no separator

Body
""",
        )
        response = handler._handle_DATA(None, None, envelope)
        error_line = (
            '501 Message has defects: [MissingHeaderBodySeparatorDefect()]'
        )
        self.assertEqual(response, '\r\n'.join([error_line, error_line]))

    def test_defective_message_mixed_rcpt_only_accepted_get_data_response(
            self):
        with transaction():
            create_list('test2@example.com')
        handler = LMTPHandler()
        envelope = SimpleNamespace(
            rcpt_tos=[],
            rcpt_options=[],
            mail_from='anne@example.com',
            content=b"""\
From: anne@example.com
To: test@example.com, notalist@example.com
Subject: This is a defective message
Message-ID: <mixed-defect>
Body line with no separator

Body
""",
        )
        accepted = handler._handle_RCPT(
            None, None, envelope, 'test@example.com', [])
        rejected = handler._handle_RCPT(
            None, None, envelope, 'notalist@example.com', [])
        self.assertEqual(accepted, '250 Ok')
        self.assertEqual(
            rejected,
            '550 Requested action not taken: mailbox unavailable',
        )
        self.assertEqual(envelope.rcpt_tos, ['test@example.com'])
        response = handler._handle_DATA(None, None, envelope)
        self.assertEqual(
            response,
            '501 Message has defects: [MissingHeaderBodySeparatorDefect()]',
        )

    def test_parse_error_multiple_recipients_returns_per_recipient_451(self):
        handler = LMTPHandler()
        envelope = SimpleNamespace(
            mail_from='anne@example.com',
            rcpt_tos=['test@example.com', 'test2@example.com'],
            rcpt_options=[],
            # Trigger parser failure to exercise the 451 error path.
            content=None,
        )
        response = handler._handle_DATA(None, None, envelope)
        error_line = '451 Requested action aborted: error in processing'
        self.assertEqual(response, '\r\n'.join([error_line, error_line]))

    def test_queue_directory(self):
        # The LMTP runner is not queue runner, so it should not have a
        # directory in var/queue.
        queue_directory = os.path.join(config.QUEUE_DIR, 'lmtp')
        self.assertFalse(os.path.isdir(queue_directory))

    def test_nonexistent_mailing_list(self):
        # Trying to post to a nonexistent mailing list is an error.
        with self.assertRaises(smtplib.SMTPRecipientsRefused) as cm:
            self._lmtp.sendmail('anne@example.com',
                                ['notalist@example.com'], """\
From: anne.person@example.com
To: notalist@example.com
Subject: An interesting message
Message-ID: <aardvark>

""")
        # smtplib.SMTPRecipientsRefused.args contains a list of errors (for
        # each RCPT TO), thus we should have only one error
        self.assertEqual(len(cm.exception.args), 1)
        args0 = cm.exception.args[0]
        # each error should be a dict with the corresponding email address
        # as key
        self.assertTrue('notalist@example.com' in args0)
        errorval = args0['notalist@example.com']
        # errorval must be a tuple of (code, errorstr)
        self.assertEqual(errorval[0], 550)
        self.assertEqual(errorval[1],
                         b'Requested action not taken: mailbox unavailable')

    def test_nonexistent_domain(self):
        # Trying to post to a nonexistent domain is an error.
        with self.assertRaises(smtplib.SMTPRecipientsRefused) as cm:
            self._lmtp.sendmail('anne@example.com',
                                ['test@x.example.com'], """\
From: anne.person@example.com
To: test@example.com
Subject: An interesting message
Message-ID: <aardvark>

""")
        # smtplib.SMTPRecipientsRefused.args contains a list of errors (for
        # each RCPT TO), thus we should have only one error
        self.assertEqual(len(cm.exception.args), 1)
        args0 = cm.exception.args[0]
        # each error should be a dict with the corresponding email address
        # as key
        self.assertTrue('test@x.example.com' in args0)
        errorval = args0['test@x.example.com']
        # errorval must be a tuple of (code, errorstr)
        self.assertEqual(errorval[0], 550)
        self.assertEqual(errorval[1],
                         b'Requested action not taken: mailbox unavailable')

    def test_alias_domain(self):
        # Posting to an alias_domain succeeds.
        manager = getUtility(IDomainManager)
        with transaction():
            manager.get('example.com').alias_domain = 'x.example.com'
        self._must_lmtp_sendmail('anne@example.com', ['test@x.example.com'],
                                 """\
From: anne.person@example.com
To: test@example.com
Subject: An interesting message
Message-ID: <aardvark>

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertMultiLineEqual(items[0].msg.as_string(), """\
From: anne.person@example.com
To: test@example.com
Subject: An interesting message
Message-ID: <aardvark>
Message-ID-Hash: 75E2XSUXAFQGWANWEROVQ7JGYMNWHJBT
X-Message-ID-Hash: 75E2XSUXAFQGWANWEROVQ7JGYMNWHJBT
X-MailFrom: anne@example.com

""")

    def test_missing_subaddress(self):
        # Trying to send a message to a bogus subaddress is an error.
        with self.assertRaises(smtplib.SMTPRecipientsRefused) as cm:
            self._lmtp.sendmail('anne@example.com',
                                ['test-bogus@example.com'], """\
From: anne.person@example.com
To: test-bogus@example.com
Subject: An interesting message
Message-ID: <aardvark>

""")
        # smtplib.SMTPRecipientsRefused.args contains a list of errors (for
        # each RCPT TO), thus we should have only one error
        self.assertEqual(len(cm.exception.args), 1)
        args0 = cm.exception.args[0]
        # each error should be a dict with the corresponding email address
        # as key
        self.assertTrue('test-bogus@example.com' in args0)
        errorval = args0['test-bogus@example.com']
        # errorval must be a tuple of (code, errorstr)
        self.assertEqual(errorval[0], 550)
        self.assertEqual(errorval[1],
                         b'Requested action not taken: mailbox unavailable')

    def test_mailing_list_with_subaddress(self):
        # A mailing list with a subaddress in its name should be recognized as
        # the mailing list, not as a command.
        with transaction():
            create_list('test-join@example.com')
        self._must_lmtp_sendmail('anne@example.com', ['test-join@example.com'],
                                 """\
From: anne@example.com
To: test-join@example.com
Message-ID: <ant>
Subject: This should not be recognized as a join command

""")
        # The message is in the incoming queue but not the command queue.
        get_queue_messages('in', expected_count=1)
        get_queue_messages('command', expected_count=0)

    def test_mailing_list_with_subaddress_command(self):
        # Like above, but we can still send a command to the mailing list.
        with transaction():
            create_list('test-join@example.com')
        self._must_lmtp_sendmail('anne@example.com',
                                 ['test-join-join@example.com'], """\
From: anne@example.com
To: test-join-join@example.com
Message-ID: <ant>
Subject: This will be recognized as a join command.

""")
        # The message is in the command queue but not the incoming queue.
        get_queue_messages('in', expected_count=0)
        get_queue_messages('command', expected_count=1)

    def test_mailing_list_with_subaddress_name(self):
        # Test that we can post to a list whose name is a subaddress.
        with transaction():
            create_list('join@example.com')
        self._must_lmtp_sendmail('anne@example.com',
                                 ['join@example.com'], """\
From: anne@example.com
To: join@example.com
Message-ID: <ant>
Subject: This will be recognized as a post to the join list.

""")
        # The message is in the incoming queue but not the command queue.
        get_queue_messages('in', expected_count=1)
        get_queue_messages('command', expected_count=0)

    def test_mailing_list_with_subaddress_dash_name(self):
        # Test that we can post to a list whose name is -subaddress.
        with transaction():
            create_list('-join@example.com')
        self._must_lmtp_sendmail('anne@example.com',
                                 ['-join@example.com'], """\
From: anne@example.com
To: -join@example.com
Message-ID: <ant>
Subject: This will be recognized as a post to the -join list.

""")
        # The message is in the incoming queue but not the command queue.
        get_queue_messages('in', expected_count=1)
        get_queue_messages('command', expected_count=0)

    def test_mailing_list_with_different_address_and_list_id(self):
        # A mailing list can be renamed, in which case the list_name
        # will be different but the list_id will remain the same.
        # https://gitlab.com/mailman/mailman/issues/428
        with transaction():
            self._mlist.list_name = 'renamed'
        self.assertEqual(self._mlist.posting_address, 'renamed@example.com')
        self._must_lmtp_sendmail('anne@example.com', ['renamed@example.com'],
                                 """\
From: anne@example.com
To: renamed@example.com
Message-ID: <ant>
Subject: This should be accepted.

""")
        # The message is in the incoming queue but not the command queue.
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual(items[0].msgdata['listid'], 'test.example.com')


class TestBugs(TestLMTPBase):
    """Test some LMTP related bugs."""

    layer = LMTPLayer

    def setUp(self):
        self._lmtp = get_lmtp_client(quiet=True)
        self._lmtp.lhlo('remote.example.org')

    def test_lp1117176(self):
        # Upper cased list names can't be sent to via LMTP.
        with transaction():
            create_list('my-LIST@example.com')
        self._must_lmtp_sendmail('anne@example.com', ['my-list@example.com'],
                                 """\
From: anne@example.com
To: my-list@example.com
Subject: My subject
Message-ID: <alpha>

""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual(items[0].msgdata['listid'],
                         'my-list.example.com')

    def test_issue140(self):
        # Non-UTF-8 data sent to the LMTP server crashes it.
        with transaction():
            create_list('ant@example.com')
        self._must_lmtp_sendmail('anne@example.com', ['ant@example.com'], b"""\
From: anne@example.com
To: ant@example.com
Subject: My subject
Message-ID: <alpha>

\xa0
""")
        items = get_queue_messages('in', expected_count=1)
        self.assertEqual(items[0].msg['message-id'], '<alpha>')

    def test_issue_836(self):
        # Local parts > 64 bytes should be accepted.
        with transaction():
            create_list('longer_than_15_bytes@example.com')
        recip = 'longer_than_15_bytes-confirm+{}@example.com'.format(40*'x')
        self._must_lmtp_sendmail('anne@example.com', [recip], """\
From: anne@example.com
To: {}
Subject: confirm
Message-ID: <alpha>

""".format(recip))
        items = get_queue_messages('command', expected_count=1)
        self.assertEqual(items[0].msgdata['listid'],
                         'longer_than_15_bytes.example.com')


class TestLMTPTLSFactory(unittest.TestCase):
    """Test LMTP TLS setup in LMTP controller factory."""

    @mock.patch('mailman.runners.lmtp.LMTP')
    def test_lmtp_tls_disabled_uses_default_server(self, lmtp_mock):
        server = mock.Mock()
        lmtp_mock.return_value = server
        with mock.patch(
                'mailman.runners.lmtp.config.mta',
                new=SimpleNamespace(
                    lmtp_max_size='33554432',
                    lmtp_tls='no',
                    lmtp_certificate='',
                    lmtp_tls_required='no',
                ),
                create=True):
            from mailman.runners.lmtp import LMTPController
            controller = LMTPController(LMTPHandler())
            controller.factory()
        kwargs = lmtp_mock.call_args.kwargs
        self.assertEqual(kwargs['data_size_limit'], 33554432)
        self.assertNotIn('tls_context', kwargs)
        self.assertNotIn('require_starttls', kwargs)
        self.assertEqual(server.__ident__, 'GNU Mailman LMTP runner 2.0')

    @mock.patch('mailman.runners.lmtp.ssl.create_default_context')
    @mock.patch('mailman.runners.lmtp.LMTP')
    def test_lmtp_tls_enabled_passes_tls_context(
            self, lmtp_mock, create_context_mock):
        tls_context = mock.Mock()
        server = mock.Mock()
        lmtp_mock.return_value = server
        create_context_mock.return_value = tls_context
        with mock.patch(
                'mailman.runners.lmtp.config.mta',
                new=SimpleNamespace(
                    lmtp_max_size='33554432',
                    lmtp_tls='yes',
                    lmtp_certificate='/tmp/lmtp-cert.pem',
                    lmtp_tls_required='yes',
                ),
                create=True):
            from mailman.runners.lmtp import LMTPController
            controller = LMTPController(LMTPHandler())
            controller.factory()
        tls_context.load_cert_chain.assert_called_once_with(
            '/tmp/lmtp-cert.pem',
        )
        kwargs = lmtp_mock.call_args.kwargs
        self.assertEqual(kwargs['data_size_limit'], 33554432)
        self.assertIs(kwargs['tls_context'], tls_context)
        self.assertTrue(kwargs['require_starttls'])
        self.assertEqual(server.__ident__, 'GNU Mailman LMTP runner 2.0')

    @mock.patch('mailman.runners.lmtp.ssl.create_default_context')
    def test_lmtp_tls_without_certificate_raises(self, create_context_mock):
        tls_context = mock.Mock()
        create_context_mock.return_value = tls_context
        with mock.patch(
                'mailman.runners.lmtp.config.mta',
                new=SimpleNamespace(
                    lmtp_max_size='33554432',
                    lmtp_tls='yes',
                    lmtp_certificate='',
                    lmtp_tls_required='no',
                ),
                create=True):
            from mailman.runners.lmtp import LMTPController
            controller = LMTPController(LMTPHandler())
            with self.assertRaisesRegex(
                    ValueError,
                    'lmtp_certificate must be set when lmtp_tls is enabled'):
                controller.factory()
        tls_context.load_cert_chain.assert_not_called()

    @mock.patch('mailman.runners.lmtp.ssl.create_default_context')
    def test_lmtp_tls_invalid_certificate_raises(self, create_context_mock):
        tls_context = mock.Mock()
        tls_context.load_cert_chain.side_effect = OSError('bad certificate')
        create_context_mock.return_value = tls_context
        with mock.patch(
                'mailman.runners.lmtp.config.mta',
                new=SimpleNamespace(
                    lmtp_max_size='33554432',
                    lmtp_tls='yes',
                    lmtp_certificate='/does/not/exist.pem',
                    lmtp_tls_required='no',
                ),
                create=True):
            from mailman.runners.lmtp import LMTPController
            controller = LMTPController(LMTPHandler())
            with self.assertRaises(OSError):
                controller.factory()
