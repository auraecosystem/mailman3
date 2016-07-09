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

"""Test style manager."""

import unittest

from mailman.app.lifecycle import create_list
from mailman.interfaces.stylemanager import (
    IStyleManager, NoSuchStyleError, StyleInUseError)
from mailman.interfaces.styletmanager import IStyletManager
from mailman.testing.layers import ConfigLayer
from zope.component import getUtility


class TestStyleManager(unittest.TestCase):
    layer = ConfigLayer

    def setUp(self):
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
        self.style4 = getUtility(IStyleManager).register(
            'test1', [self.stylet2.stylet_id], self.style1.style_id,
            list_id='test')
        self.style5 = getUtility(IStyleManager).register(
            'test1', [self.stylet1.stylet_id], self.style1.style_id,
            domain='tester.com')

    def test_get_by_style_id(self):
        style = getUtility(IStyleManager).get_by_style_id(
            self.base_style.style_id)
        self.assertEqual(style, self.base_style)
        style = getUtility(IStyleManager).get_by_style_id(-1)
        self.assertEqual(style, None)

    def test_get_by_name(self):
        styles = getUtility(IStyleManager).get_by_name('test1')
        self.assertEqual(styles, [self.style1, self.style4, self.style5])
        styles = getUtility(IStyleManager).get_by_name('non_existent')
        self.assertEqual(styles, [])

    def test_get_by_domain(self):
        styles = getUtility(IStyleManager).get_by_domain('tester.com')
        self.assertEqual(styles, [self.style3, self.style5])
        styles = getUtility(IStyleManager).get_by_domain('non_existent')
        self.assertEqual(styles, [])

    def test_get_by_list_id(self):
        styles = getUtility(IStyleManager).get_by_list_id('test')
        self.assertEqual(styles, [self.style2, self.style4])
        styles = getUtility(IStyleManager).get_by_list_id('non_existent')
        self.assertEqual(styles, [])

    def test_get_style(self):
        style = getUtility(IStyleManager).get_style('test1', 'test', None)
        self.assertEqual(style, self.style4)
        style = getUtility(IStyleManager).get_style(
            'test2', None, 'tester.com')
        self.assertEqual(style, None)

    def test_get_children(self):
        children = getUtility(IStyleManager).get_children(
            self.base_style.style_id)
        self.assertEqual(children, [self.style2, self.style3])
        children = getUtility(IStyleManager).get_children(self.style2.style_id)
        self.assertEqual(children, [])

    def test_get_mailing_lists(self):
        mlist1 = create_list('anne@example.com', style_id=self.style1.style_id)
        mlist2 = create_list('bart@example.com', style_id=self.style1.style_id)
        mlists = getUtility(IStyleManager).get_mailing_lists(
            self.style1.style_id)
        self.assertEqual(mlists, [mlist1, mlist2])
        mlists = getUtility(IStyleManager).get_mailing_lists(
            self.style2.style_id)
        self.assertEqual(mlists, [])

    def test_unregister_a_non_existent_style(self):
        self.assertRaises(NoSuchStyleError,
                          getUtility(IStyleManager).unregister, -1)

    def test_unregister_a_style_in_use(self):
        style_manager = getUtility(IStyleManager)
        create_list('anne@example.com', style_id=self.style4.style_id)
        self.style2.parent_id = self.style3.style_id
        self.assertRaises(StyleInUseError,
                          style_manager.unregister, self.style4.style_id)
        self.assertRaises(StyleInUseError,
                          style_manager.unregister, self.style3.style_id)

    def test_unregister_an_immutable_style(self):
        style_manager = getUtility(IStyleManager)
        self.style4.is_immutable = True
        style_manager.unregister(self.style4.style_id)
        self.assertEqual(style_manager.get_style('test1', 'test', None), None)

    def test_apply(self):
        mlist = create_list('anne@example.com')
        getUtility(IStyleManager).apply(self.style1.style_id, mlist)
        attrib_dict = self.style1.attributes
        for attrib in attrib_dict.keys():
            if attrib is not 'preferred_language':
                self.assertEqual(getattr(mlist, attrib), attrib_dict[attrib])
            else:
                self.assertEqual(mlist.preferred_language.code,
                                 attrib_dict[attrib])
