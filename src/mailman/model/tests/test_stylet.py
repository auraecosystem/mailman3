# Copyright (C) 2007-2016 by the Free Software Foundation, Inc.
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
# GNU Mailman.  If not, see <http://www.gnu.org/licenses/>.

"""Test Stylets."""

import unittest

from mailman.database.transaction import transaction
from mailman.interfaces.styleable import Viewability
from mailman.interfaces.stylet import (
    BadStyletSpecificationError, StyletAlreadyExistsError, StyletUpdateError,
    StyletUpdatedEvent)
from mailman.interfaces.styletmanager import IStyletManager
from mailman.testing.helpers import event_subscribers
from mailman.testing.layers import ConfigLayer
from zope.component import getUtility


class TestStylet(unittest.TestCase):
    layer = ConfigLayer

    def setUp(self):
        self._events = []
        self.stylet = getUtility(IStyletManager).register(
            'test', {'goodbye_message_uri': 'someuri'})

    def _record_event(self, event):
        self._events.append(event)

    def test_create_duplicate_stylet(self):
        with self.assertRaises(StyletAlreadyExistsError) as cm:
            new_stylet = getUtility(IStyletManager).register(
                'test', {'goodbye_message_uri': 'someuri'})
        self.assertEqual(cm.exception.name, self.stylet.name)

    def test_create_stylet_with_invalid_attributes(self):
        with self.assertRaises(BadStyletSpecificationError) as cm:
            new_stylet = getUtility(IStyletManager).register(
                'new', {'goodbye_message_uri': 'newuri',
                        'invalid_attribute': 'value',
                        'a_invalid_attribute': 5})
        self.assertEqual(len(cm.exception.attributes), 2)
        self.assertEqual(cm.exception.attributes, {'invalid_attribute',
                                                   'a_invalid_attribute'})

    def test_stylet_updated_event(self):
        # Test that updating a stylet fires the expected events.
        with event_subscribers(self._record_event):
            with transaction():
                self.stylet.goodbye_message_uri = 'anotheruri'
                self.stylet.header_uri = 'onemoreuri'
        self.assertEqual(len(self._events), 1)
        self.assertIsInstance(self._events[0], StyletUpdatedEvent)
        self.assertEqual(self._events[0].stylet_id, self.stylet.stylet_id)

    def test_cannot_change_immutable_stylet(self):
        im_stylet = getUtility(IStyletManager).register(
            'immutable', {'goodbye_message_uri': 'someuri'})
        im_stylet.is_immutable = True
        with self.assertRaises(StyletUpdateError) as cm:
            im_stylet.goodbye_message_uri = 'anotheruri'
            im_stylet.header_uri = 'onemoreuri'
        self.assertEqual(cm.exception.stylet_id, im_stylet.stylet_id)
        self.assertEqual(im_stylet.goodbye_message_uri, 'someuri')
        self.assertEqual(im_stylet.header_uri, None)

    def test_cannot_set_stylet_name_attribute(self):
        with self.assertRaises(AttributeError):
            self.stylet.name = 'changeme'
        self.assertEqual(self.stylet.name, 'test')

    def test_new_name_of_an_existing_stylet_must_be_unique(self):
        test_stylet = getUtility(IStyletManager).register(
            'changeme', {'goodbye_message_uri': 'someuri'})
        with self.assertRaises(StyletAlreadyExistsError) as cm:
            test_stylet.rename('test')
        self.assertEqual(cm.exception.name, 'test')
        self.assertEqual(test_stylet.name, 'changeme')

    def test_rename_an_immutable_stylet(self):
        self.stylet.is_immutable = True
        with self.assertRaises(StyletUpdateError) as cm:
            self.stylet.rename('testMe')
        self.assertEqual(cm.exception.stylet_id, self.stylet.stylet_id)

    def test_get_attributes_of_stylet(self):
        test_stylet = getUtility(IStyletManager).register(
            'changeme', {'advertised': True,
                         'max_message_size': 5,
                         'footer_uri': 'footer'})
        attributes = test_stylet.attributes
        self.assertEqual(len(attributes), 3)
        self.assertEqual(attributes, {'advertised': True,
                                      'max_message_size': 5,
                                      'footer_uri': 'footer'})

    def test_viewability(self):
        stylet_1 = getUtility(IStyletManager).register(
            'test_stylet', {'advertised': True}, list_id='test')
        stylet_2 = getUtility(IStyletManager).register(
            'test_stylet2', {'header_uri': 'uri'}, domain='tester.com')
        self.assertEqual(self.stylet.viewability, Viewability.system_wide)
        self.assertEqual(stylet_1.viewability, Viewability.list_specific)
        self.assertEqual(stylet_2.viewability, Viewability.domain_wide)
