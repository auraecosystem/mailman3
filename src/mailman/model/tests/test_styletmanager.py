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

"""Test the stylet manager."""

import unittest

from mailman.interfaces.stylemanager import IStyleManager
from mailman.interfaces.styletmanager import (
    IStyletManager, NoSuchStyletError, StyletInUseError)
from mailman.testing.layers import ConfigLayer
from zope.component import getUtility


class TestStyletManager(unittest.TestCase):
    layer = ConfigLayer

    def setUp(self):
        getUtility(IStyleManager).populate()
        self.stylet1 = getUtility(IStyletManager).register(
            'test1', {'advertised': True, 'max_message_size': 5})
        self.stylet2 = getUtility(IStyletManager).register(
            'test2', {'footer_uri': 'someuri', 'header_uri': 'anotheruri'},
            list_id='test')
        self.stylet3 = getUtility(IStyletManager).register(
            'test3', {'goodbye_message_uri': 'myuri'}, domain='tester.com')
        self.stylet4 = getUtility(IStyletManager).register(
            'test1', {'allow_list_posts': False}, list_id='test')
        self.stylet5 = getUtility(IStyletManager).register(
            'test4', {'advertised': False, 'max_message_size': 5,
                      'header_uri': 'someuri'})
        self.base_style = getUtility(IStyleManager).get_style('Legacy Default',
                                                              list_id=None,
                                                              domain=None)
        self.style1 = getUtility(IStyleManager).register(
            'style1', [self.stylet1.stylet_id, self.stylet5.stylet_id],
            self.base_style.style_id)

    def test_get_by_stylet_id(self):
        stylet = getUtility(IStyletManager).get_by_stylet_id(
            self.stylet1.stylet_id)
        self.assertEqual(stylet, self.stylet1)
        stylet = getUtility(IStyletManager).get_by_stylet_id(-1)
        self.assertEqual(stylet, None)

    def test_get_by_name(self):
        stylets = getUtility(IStyletManager).get_by_name('test1')
        self.assertEqual(len(stylets), 2)
        self.assertEqual(stylets, [self.stylet1, self.stylet4])
        stylets = getUtility(IStyletManager).get_by_name('noname')
        self.assertEqual(len(stylets), 0)
        self.assertEqual(stylets, [])

    def test_get_by_list_id(self):
        stylets = getUtility(IStyletManager).get_by_list_id('test')
        self.assertEqual(len(stylets), 2)
        self.assertEqual(stylets, [self.stylet2, self.stylet4])
        stylets = getUtility(IStyletManager).get_by_list_id('nolist')
        self.assertEqual(len(stylets), 0)
        self.assertEqual(stylets, [])

    def test_get_by_domain(self):
        stylets = getUtility(IStyletManager).get_by_domain('tester.com')
        self.assertEqual(len(stylets), 1)
        self.assertEqual(stylets, [self.stylet3])
        stylets = getUtility(IStyletManager).get_by_domain('nodomain')
        self.assertEqual(len(stylets), 0)
        self.assertEqual(stylets, [])

    def test_get_stylet(self):
        stylet = getUtility(IStyletManager).get_stylet('test2', 'test', None)
        self.assertEqual(stylet, self.stylet2)
        stylet = getUtility(IStyletManager).get_stylet('non_existent',
                                                       'test', None)
        self.assertEqual(stylet, None)

    def test_unregister_non_existent_stylet(self):
        stylet_manager = getUtility(IStyletManager)
        with self.assertRaises(NoSuchStyletError) as cm:
            stylet_manager.unregister(-1)
        self.assertEqual(cm.exception.stylet_id, -1)

    def test_unregister_stylet(self):
        stylet_manager = getUtility(IStyletManager)
        stylet_manager.unregister(self.stylet2.stylet_id)
        self.assertEqual(stylet_manager.get_by_name('test2'), [])

    def test_unregister_an_stylet_having_same_name_as_other(self):
        stylet_manager = getUtility(IStyletManager)
        stylet_manager.unregister(self.stylet4.stylet_id)
        self.assertEqual(len(stylet_manager.get_by_name('test1')), 1)
        self.assertEqual(stylet_manager.get_by_name('test1'), [self.stylet1])

    def test_unregister_an_immutable_stylet(self):
        stylet = getUtility(IStyletManager).register(
            'immutable', {'goodbye_message_uri': 'uri'})
        stylet.is_immutable = True
        config.db.store.flush()
        getUtility(IStyletManager).unregister(stylet.stylet_id)

    def test_unregister_a_stylet_in_use(self):
        stylet_manager = getUtility(IStyletManager)
        with self.assertRaises(StyletInUseError) as cm:
            stylet_manager.unregister(self.stylet1.stylet_id)
        self.assertEqual(cm.exception.stylet_id, self.stylet1.stylet_id)
        self.assertEqual(len(stylet_manager.get_by_name('test1')), 2)
        self.assertEqual(stylet_manager.get_by_name('test1'),
                         [self.stylet1, self.stylet4])
