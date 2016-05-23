# Copyright (C) 2012-2016 by the Free Software Foundation, Inc.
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

"""Test styles."""

import unittest

from mailman.database.transaction import transaction
from mailman.interfaces.styles import (
    StyleAlreadyExistsError, StyleUpdateError, StyleUpdatedEvent)
from mailman.interfaces.styleable import IStyleable, Viewability
from mailman.interfaces.stylemanager import IStyleManager, NoSuchStyleError
from mailman.interfaces.styletmanager import IStyletManager, NoSuchStyletError
from mailman.testing.helpers import event_subscribers
from mailman.testing.layers import ConfigLayer
from zope.component import getUtility


class TestStyle(unittest.TestCase):
    layer = ConfigLayer

    def setUp(self):
        self._events = []
    	getUtility(IStyleManager).populate()
        self.stylet1 = getUtility(IStyletManager).register(
            'test1', {'advertised': True, 'allow_list_posts': True,
                      'digests_enabled': True, 'display_name': 'test',
                      'footer_uri': 'oneuri', 'goodbye_message_uri': 'uri',
                      'header_uri': 'onemoreuri', 'topics_enabled': True})
        self.stylet2 = getUtility(IStyletManager).register(
            'test2', {'digests_enabled': True, 'volume': 5,
                      'advertised': False, 'footer_uri': 'otheruri',
                      'topics_enabled': False, 'allow_list_posts': True})
        self.base_style = getUtility(IStyleManager).get_style('Legacy Default',
                                                              list_id=None,
                                                              domain=None)
        self.style1 = getUtility(IStyleManager).register(
            'test1', [self.stylet1.stylet_id, self.stylet2.stylet_id])
        self.style2 = getUtility(IStyleManager).register(
            'test2', [self.stylet1.stylet_id], self.base_style.style_id,
            list_id='test')
        self.style3 = getUtility(IStyleManager).register(
            'test3', [self.stylet2.stylet_id], self.base_style.style_id,
            domain='tester.com')

    def _record_event(self, event):
        self._events.append(event)

    def test_create_a_duplicate_style(self):
        with self.assertRaises(StyleAlreadyExistsError) as cm:
            getUtility(IStyleManager).register('test3',
                                               [self.stylet1.stylet_id],
                                               self.base_style.style_id,
                                               domain='tester.com')
        self.assertEqual(cm.exception.name, 'test3')

    def test_create_a_style_with_invalid_parent(self):
        with self.assertRaises(NoSuchStyleError) as cm:
            getUtility(IStyleManager).register(
                'test', [self.stylet1.stylet_id], parent_id=-1)
        self.assertEqual(cm.exception.style_id, -1)

    def test_create_a_style_with_invalid_stylet(self):
        with self.assertRaises(NoSuchStyletError) as cm:
            getUtility(IStyleManager).register('test', [-1, -2])
        self.assertEqual(cm.exception.stylet_id, -1)

    def test_modify_an_immutable_style(self):
        self.style2.is_immutable = True
        with self.assertRaises(StyleUpdateError) as cm:
            self.style2.parent_id = self.style1.style_id
        self.assertEqual(cm.exception.style_id, self.style2.style_id)
        self.assertEqual(self.style2.parent_id, self.base_style.style_id)

    def test_rename_a_style(self):
        with self.assertRaises(AttributeError):
            self.style1.name = 'test_style'
        self.style1.rename('test_style')
        self.assertEqual(self.style1.name, 'test_style')

    def test_rename_an_immutable_style(self):
        self.style2.is_immutable = True
        with self.assertRaises(StyleUpdateError) as cm:
            self.style2.rename('changeme')
        self.assertEqual(cm.exception.style_id, self.style2.style_id)
        self.assertEqual(self.style2.name, 'test2')

    def test_rename_a_style_to_an_existing_style_name(self):
        style = getUtility(IStyleManager).register(
            'test', [self.stylet1.stylet_id], self.base_style.style_id,
            list_id='test')
        self.assertRaises(StyleAlreadyExistsError, style.rename, 'test2')

    def test_attributes(self):
        attrib_dict = self.base_style.attributes
        for attrib, value in self.stylet1.attributes.items():
            attrib_dict[attrib] = value
        self.assertEqual(self.style2.attributes, attrib_dict)

    def test_stylets(self):
        self.assertEqual(self.style1.stylets,
                         [self.stylet1.stylet_id, self.stylet2.stylet_id])

    def test_changing_stylets_fires_update_event(self):
        with event_subscribers(self._record_event):
            with transaction():
                self.style3.stylets = [self.stylet1.stylet_id,
                                       self.stylet2.stylet_id]
        self.assertEqual(len(self._events), 1)
        self.assertIsInstance(self._events[0], StyleUpdatedEvent)
        self.assertEqual(self._events[0].style_id, self.style3.style_id)

    def test_set_an_invalid_stylet(self):
        with self.assertRaises(NoSuchStyletError) as cm:
            self.style3.stylets = [self.stylet2.stylet_id, -1]
        self.assertEqual(cm.exception.stylet_id, -1)

    def test_viewability(self):
        self.assertEqual(self.base_style.viewability, Viewability.system_wide)
        self.assertEqual(self.style1.viewability, Viewability.system_wide)
        self.assertEqual(self.style2.viewability, Viewability.list_specific)
        self.assertEqual(self.style3.viewability, Viewability.domain_wide)

    def test_set_parent_id_to_an_invalid_value(self):
        with self.assertRaises(NoSuchStyleError) as cm:
            self.style1.parent_id = -1
        self.assertEqual(cm.exception.style_id, -1)

    def test_updating_parent_id_fires_update_event(self):
        with event_subscribers(self._record_event):
            with transaction():
                self.style1.parent_id = self.base_style.style_id
                self.style3.parent_id = self.style2.style_id
        self.assertEqual(len(self._events), 2)
        self.assertIsInstance(self._events[0], StyleUpdatedEvent)
        self.assertEqual(self._events[0].style_id, self.style1.style_id)
        self.assertIsInstance(self._events[1], StyleUpdatedEvent)
        self.assertEqual(self._events[1].style_id, self.style3.style_id)
        self.assertEqual(self.style3.attributes, self.style1.attributes)

    def test_has_children(self):
        self.assertEqual(self.base_style.has_children, True)
        self.assertEqual(self.style1.has_children, False)

    def test_add_stylet_to_immutable_style(self):
        self.style2.is_immutable = True
        self.assertRaises(StyleUpdateError, self.style2.add_stylet,
                          self.stylet2)
        self.assertEqual(self.style2.stylets, [self.stylet1.stylet_id])

    def test_add_stylet_fires_update_event(self):
        with event_subscribers(self._record_event):
            self.style3.add_stylet(self.stylet1.stylet_id)
        self.assertEqual(len(self._events), 1)
        self.assertIsInstance(self._events[0], StyleUpdatedEvent)
        self.assertEqual(self.style3.stylets, [self.stylet2.stylet_id,
                                               self.stylet1.stylet_id])

    def test_remove_stylet_from_immutable_style(self):
        self.style1.is_immutable = True
        self.assertRaises(StyleUpdateError, self.style1.remove_stylet,
                          self.stylet1.stylet_id)
        self.assertEqual(self.style1.stylets, [self.stylet1.stylet_id,
                                               self.stylet2.stylet_id])

    def test_remove_stylet_fires_update_event(self):
        with event_subscribers(self._record_event):
            self.style1.remove_stylet(self.stylet1.stylet_id)
        self.assertEqual(len(self._events), 1)
        self.assertIsInstance(self._events[0], StyleUpdatedEvent)
        self.assertEqual(self.style1.stylets, [self.stylet2.stylet_id])
