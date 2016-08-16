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

"""A manager for styles."""

from mailman import public
from mailman.database.transaction import dbconnection
from mailman.interfaces.mailinglist import IAcceptableAliasSet
from mailman.interfaces.stylemanager import (
    IStyleManager, NoSuchStyleError, StyleInUseError)
from mailman.interfaces.styles import StyleUpdatedEvent
from mailman.interfaces.stylet import StyletUpdatedEvent
from mailman.interfaces.styletmanager import IStyletManager
from mailman.model.mailinglist import MailingList
from mailman.model.style import Style
from mailman.model.stylet import Stylet
from mailman.styles.base import AttributeDictionaries
from zope.component import getUtility
from zope.event import notify
from zope.interface import implementer


@public
@implementer(IStyleManager)
class StyleManager:
    """An implementation of 'IStyleManager'."""

    def register(self, name, stylets=[],
                 parent_id=None, list_id=None, domain=None):
        """See 'IStyleManager'."""
        return Style(name, stylets, parent_id, list_id, domain)

    @dbconnection
    def get_by_name(self, store, style_name):
        """See 'IStyleManager'."""
        return store.query(Style).filter(
            Style._name == style_name).order_by(Style.style_id).all()

    @dbconnection
    def get_by_style_id(self, store, style_id):
        """See 'IStyleManager'."""
        return store.query(Style).filter(Style.style_id == style_id).first()

    @dbconnection
    def get_by_domain(self, store, domain):
        """See 'IStyleManager."""
        return store.query(Style).filter(
            Style.domain == domain).order_by(Style.style_id).all()

    @dbconnection
    def get_by_list_id(self, store, list_id):
        """See 'IStyleManager'."""
        return store.query(Style).filter(
            Style.list_id == list_id).order_by(Style.style_id).all()

    @dbconnection
    def get_style(self, store, name, list_id, domain):
        """See 'IStyleManager'."""
        query = store.query(Style).filter(Style._name == name,
                                          Style.list_id == list_id,
                                          Style.domain == domain)
        return query.one_or_none()

    @dbconnection
    def get_children(self, store, style_id):
        """See 'IStyleManager'."""
        return store.query(Style).filter(
            Style._parent_id == style_id).order_by(Style.style_id).all()

    @dbconnection
    def get_mailing_lists(self, store, style_id):
        """See 'IStyleManager'."""
        return store.query(MailingList).filter(
            MailingList.style_id == style_id).order_by(
            MailingList._list_id).all()

    @property
    @dbconnection
    def styles(self, store):
        """See 'IStyleManager'."""
        yield from store.query(Style).order_by(Style.style_id).all()

    @dbconnection
    def populate(self, store):
        """See 'IStyleManager'."""
        # If stylet table is empty then style table will also be empty.
        if store.query(Stylet).count() is not 0:
            return
        for name in ('Announcement', 'BasicOperation', 'Bounces', 'Discussion',
                     'Identity', 'Moderation', 'Public'):
            stylet = getUtility(IStyletManager).register(
                name, getattr(AttributeDictionaries, name))
            stylet.is_immutable = True
        stylets = []
        for name in ('Identity', 'BasicOperation', 'Bounces', 'Public',
                     'Discussion', 'Moderation'):
            stylet = getUtility(IStyletManager).get_stylet(name, None, None)
            stylets.append(stylet.stylet_id)
        style = self.register('Legacy Default', stylets)
        style.is_immutable = True
        stylets = []
        for name in ('Identity', 'BasicOperation', 'Bounces', 'Public',
                     'Announcement', 'Moderation'):
            stylet = getUtility(IStyletManager).get_stylet(name, None, None)
            stylets.append(stylet.stylet_id)
        style = self.register('Legacy Announcement', stylets)
        style.is_immutable = True

    @dbconnection
    def unregister(self, store, style_id):
        """See 'IStyleManager'."""
        style = self.get_by_style_id(style_id)
        if style is None:
            raise NoSuchStyleError(style_id)
        no_of_lists = store.query(MailingList).filter(
            MailingList.style_id == style_id).count()
        if style.has_children or no_of_lists is not 0:
            raise StyleInUseError(style_id)
        store.delete(style)

    def apply(self, style_id, mlist):
        """See 'IStyle'."""
        style = self.get_by_style_id(style_id)
        if style is None:
            raise NoSuchStyleError(style_id)
        mlist.style_id = style_id
        attributes = style.attributes
        acceptable_aliases = attributes.pop('accpetable_aliases', None)
        if acceptable_aliases is not None:
            alias_set = IAcceptableAliasSet(mlist)
            alias_set.clear()
            for alias in acceptable_aliases:
                alias_set.add(alias)
        for attribute in attributes.keys():
            setattr(mlist, attribute, attributes[attribute])


@public
def handle_StyletUpdatedEvent(event):
    if not isinstance(event, StyletUpdatedEvent):
        return
    stylet_id = event.stylet_id
    for style in getUtility(IStyleManager).styles:
        if stylet_id in style.stylets:
            notify(StyleUpdatedEvent(style.style_id))


@public
def handle_StyleUpdatedEvent(event):
    if not isinstance(event, StyleUpdatedEvent):
        return
    style_manager = getUtility(IStyleManager)
    for mlist in style_manager.get_mailing_lists(event.style_id):
        style_manager.apply(event.style_id, mlist)
    for style in style_manager.get_children(event.style_id):
        notify(StyleUpdatedEvent(style.style_id))
