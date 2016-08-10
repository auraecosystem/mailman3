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

"""Model for list styles."""

from mailman import public
from mailman.database.model import Model
from mailman.database.transaction import dbconnection, transaction
from mailman.database.types import SAUnicode
from mailman.interfaces.styleable import Viewability
from mailman.interfaces.stylemanager import NoSuchStyleError
from mailman.interfaces.styles import (
    IStyle, StyleAlreadyExistsError, StyleUpdateError, StyleUpdatedEvent)
from mailman.interfaces.styletmanager import IStyletManager, NoSuchStyletError
from sqlalchemy import Boolean, Column, Integer, PickleType
from sqlalchemy.event import listen
from sqlalchemy.orm import Session
from zope.component import getUtility
from zope.event import notify
from zope.interface import implementer


styles_updated = []


@public
@implementer(IStyle)
class Style(Model):
    """See `IStyle`."""

    __tablename__ = 'style'

    # Style identity.
    style_id = Column(Integer, primary_key=True)
    _name = Column('name', SAUnicode, index=True, nullable=False)
    _parent_id = Column('parent_id', Integer)
    _stylets = Column('stylets', PickleType)
    list_id = Column(SAUnicode, index=True)
    domain = Column(SAUnicode, index=True)
    is_immutable = Column(Boolean)

    @dbconnection
    def __init__(self, store, name, stylets=[], parent_id=None,
                 list_id=None, domain=None):
        super().__init__()
        self._validate_name(name, list_id, domain)
        self._name = name
        self.list_id = list_id
        self.domain = domain
        self._validate_stylets(stylets)
        if parent_id is not None:
            self.parent_id = parent_id
        self._stylets = stylets
        self.is_immutable = False
        with transaction():
            store.add(self)

    @dbconnection
    def _validate_name(self, store, name, list_id, domain):
        style = store.query(Style).filter(Style._name == name,
                                          Style.list_id == list_id,
                                          Style.domain == domain).first()
        if style is not None:
            raise StyleAlreadyExistsError(name)

    def _validate_stylets(self, stylets):
        for stylet_id in stylets:
            stylet = getUtility(IStyletManager).get_by_stylet_id(stylet_id)
            if stylet is None:
                raise NoSuchStyletError(stylet_id)

    @property
    @dbconnection
    def attributes(self, store):
        """See 'IStyle'."""
        attrib_dict = {}
        if self._parent_id is not None:
            parent = store.query(Style).filter(
                Style.style_id == self._parent_id).first()
            attrib_dict = parent.attributes
        for stylet_id in self.stylets:
            stylet = getUtility(IStyletManager).get_by_stylet_id(stylet_id)
            for attrib, value in stylet.attributes.items():
                attrib_dict[attrib] = value
        return attrib_dict

    @property
    def name(self):
        """See 'IStyle'."""
        return self._name

    @property
    def parent_id(self):
        """See 'IStyle'."""
        return self._parent_id

    @parent_id.setter
    @dbconnection
    def parent_id(self, store, style_id):
        """See `IStyle`."""
        new_parent = store.query(Style).filter(
            Style.style_id == style_id).one_or_none()
        if new_parent is None:
            raise NoSuchStyleError(style_id)
        self._parent_id = style_id

    @property
    @dbconnection
    def has_children(self, store):
        query = store.query(Style).filter(Style._parent_id == self.style_id)
        if query.count() is 0:
            return False
        return True

    @property
    def stylets(self):
        """See 'IStyle'."""
        return self._stylets.copy()

    @stylets.setter
    def stylets(self, stylet_list):
        for stylet_id in stylet_list:
            stylet = getUtility(IStyletManager).get_by_stylet_id(stylet_id)
            if stylet is None:
                raise NoSuchStyletError(stylet_id)
        self._stylets = stylet_list

    @dbconnection
    def rename(self, store, name):
        """See 'IStyle'."""
        if self.is_immutable:
            raise StyleUpdateError(self.style_id)
        style = store.query(Style).filter(Style._name == name,
                                          Style.list_id == self.list_id,
                                          Style.domain == self.domain).first()
        if style is not None:
            raise StyleAlreadyExistsError(name)
        self._name = name

    @property
    def viewability(self):
        """See 'IStyle'."""
        if self.domain is not None:
            return Viewability.domain_wide
        if self.list_id is not None:
            return Viewability.list_specific
        return Viewability.system_wide

    def add_stylet(self, stylet_id):
        """See 'IStyle'."""
        if self.is_immutable:
            raise StyleUpdateError(self.style_id)
        stylet = getUtility(IStyletManager).get_by_stylet_id(stylet_id)
        if stylet is None:
            raise NoSuchStyletError(stylet_id)
        self._stylets.append(stylet_id)
        notify(StyleUpdatedEvent(self.style_id))

    def remove_stylet(self, stylet_id):
        """See 'IStyle'."""
        if self.is_immutable:
            raise StyleUpdateError(self.style_id)
        stylet = getUtility(IStyletManager).get_by_stylet_id(stylet_id)
        if stylet is None or stylet_id not in self._stylets:
            raise NoSuchStyletError(stylet_id)
        self._stylets.remove(stylet_id)
        notify(StyleUpdatedEvent(self.style_id))

    def __setattr__(self, attribute, value):
        if hasattr(self, '_sa_instance_state'):
            if self.is_immutable:
                raise StyleUpdateError(self.style_id)
        super().__setattr__(attribute, value)


def style_update_event_listener(session, flush_context):
    for obj in session.dirty:
        if isinstance(obj, Style) and session.is_modified(obj):
            styles_updated.append(obj.style_id)


def style_after_update_event_listener(session, flush_context):
    global styles_updated
    for style_id in styles_updated:
        notify(StyleUpdatedEvent(style_id))
    styles_updated = []


listen(Session, 'after_flush', style_update_event_listener)
listen(Session, 'after_flush_postexec', style_after_update_event_listener)
