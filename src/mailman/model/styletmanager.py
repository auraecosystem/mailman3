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

"""A manager for stylets."""

from mailman import public
from mailman.database.transaction import dbconnection
from mailman.interfaces.styletmanager import (
    IStyletManager, NoSuchStyletError, StyletInUseError)
from mailman.interfaces.stylemanager import IStyleManager
from mailman.model.stylet import Stylet
from zope.component import getUtility
from zope.interface import implementer


@public
@implementer(IStyletManager)
class StyletManager:
    """An implementation of 'IStyletManager'."""

    def register(self, name, attributes, list_id=None, domain=None):
        """See 'IStyletManager'."""
        return Stylet(name, attributes, list_id, domain)

    @dbconnection
    def get_by_name(self, store, stylet_name):
        """See 'IStyletManager'."""
        query = store.query(Stylet).filter(
            Stylet._name == stylet_name).order_by(Stylet.stylet_id)
        return query.all()

    @dbconnection
    def get_by_stylet_id(self, store, stylet_id):
        """See 'IStyletManager'."""
        query = store.query(Stylet).filter(Stylet.stylet_id == stylet_id)
        return query.first()

    @dbconnection
    def get_by_domain(self, store, domain):
        """See 'IStyleManager."""
        query = store.query(Stylet).filter(
            Stylet.domain == domain).order_by(Stylet.stylet_id)
        return query.all()

    @dbconnection
    def get_by_list_id(self, store, list_id):
        """See 'IStyletManager'."""
        query = store.query(Stylet).filter(
            Stylet.list_id == list_id).order_by(Stylet.stylet_id)
        return query.all()

    @dbconnection
    def get_stylet(self, store, name, list_id, domain):
        """See 'IStyletManager'."""
        query = store.query(Stylet).filter(Stylet._name == name,
                                           Stylet.list_id == list_id,
                                           Stylet.domain == domain)
        return query.one_or_none()

    @property
    @dbconnection
    def stylets(self, store):
        """See 'IStyletManager'."""
        yield from store.query(Stylet).order_by(Stylet.stylet_id).all()

    @dbconnection
    def unregister(self, store, stylet_id):
        """See 'IStyletManager'."""
        stylet = self.get_by_stylet_id(stylet_id)
        if stylet is None:
            raise NoSuchStyletError(stylet_id)
        for style in getUtility(IStyleManager).styles:
            if stylet_id in style.stylets:
                raise StyletInUseError(stylet_id)
        store.delete(stylet)
