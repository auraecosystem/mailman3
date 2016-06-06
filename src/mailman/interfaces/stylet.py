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

"""Interface for stylets."""

from mailman import public
from mailman.interfaces.errors import MailmanError
from mailman.interfaces.styleable import IStyleable
from zope.interface import Attribute


@public
class BadStyletSpecificationError(MailmanError):
    """The specification of stylet is invalid."""
    def __init__(self, attributes):
        self.attributes = attributes

    def __str__(self):
        return 'Invalid attributes specified: {0.attributes}'.format(self)


@public
class StyletAlreadyExistsError(MailmanError):
    """A stylet with same name and having same viewability already exists."""
    def __init__(self, name):
        self.name = name

    def __str__(self):
        return 'A stylet with same name and viewability already exists.'


@public
class StyletUpdateError(MailmanError):
    """Tried to modify an immutable stylet."""
    def __init__(self, stylet_id):
        self.stylet_id = stylet_id

    def __str__(self):
        return 'An immutable stylet cannot be changed.'


@public
class StyletUpdatedEvent:
    """A stylet was updated."""

    def __init__(self, styletid):
        self.stylet_id = styletid


@public
class IStylet(IStyleable):
    """A partial set of styleable attributes."""

    stylet_id = Attribute(
        """The id of the stylet. Must be unique. It is immutable.
        This acts as the primary key in identifying a stylet.""")

    name = Attribute(
        """The name of this stylet. Must be unique within the level of
        viewability. For example, for a stylet having a domain level
        viewability there can't be a stylet within the same domain having
        same name as this stylet. A stylet can be renamed as well.""")

    list_id = Attribute(
        """The id of the mailing list with which this stylet is associated.
        A None value indicates that the stylet is having a domain level or
        system wide viewability.""")

    domain = Attribute(
        """The mail host with which this stylet is associated. A None value
        indicates that the stylet is having a system wide viewability.""")

    is_immutable = Attribute(
        """Flag indicating whether this stylet can be modified or not. A stylet
        once set immutable can't be modified.""")

    attributes = Attribute(
        """A list of all styleable attributes that this stylet modifies.""")

    viewability = Attribute(
        """Viewability of this stylet.""")

    def rename(name):
        """Rename a stylet.

        :param name: The new name of stylet.
        :type name: string
        :raises StyletAlreadyExistsError: If a stylet with same name and
            viewability already exists.
        """
