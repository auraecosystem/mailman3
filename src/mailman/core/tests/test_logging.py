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

"""Test logging behavior."""

import unittest
import logging.handlers

from mailman.core.logging import ReopenableFileHandler
from mailman.core.logging import _get_syslog_params
from mailman.config import config
from mailman.testing.helpers import configuration
from mailman.testing.layers import ConfigLayer


class TestRunner(unittest.TestCase):
    layer = ConfigLayer

    def test_opening_character_device(self):
        handler = ReopenableFileHandler('test', '/dev/stdout')

        handler.close()

    def test__get_syslog_params_default(self):
        # Check that correct defaults are returned.
        address, facility = _get_syslog_params(config.logging.config)
        self.assertEqual(address, ('localhost', 514))
        self.assertEqual(facility, logging.handlers.SysLogHandler.LOG_USER)

    @configuration('logging.config', address='hostname:1000')
    @configuration('logging.config', facility='local0')
    def test__get_syslog_params_nondefault(self):
        # Check that correct non-defaults are returned.
        address, facility = _get_syslog_params(config.logging.config)
        self.assertEqual(address, ('hostname', 1000))
        self.assertEqual(facility, logging.handlers.SysLogHandler.LOG_LOCAL0)

    @configuration('logging.config', address='/dev/log')
    def test__get_syslog_params_address_as_path(self):
        # Check that correct address path returned.
        address, _ = _get_syslog_params(config.logging.config)
        self.assertEqual(address, '/dev/log')
