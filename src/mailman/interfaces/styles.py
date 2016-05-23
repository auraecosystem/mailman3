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

"""Interface for list styles."""

from mailman import public
from mailman.interfaces.errors import MailmanError
from zope.interface import Attribute, Interface


@public
class StyleAlreadyExistsError(MailmanError):
    """A style with same name is already registered.

    Style names need to be unique within the level of their viewability.
    """

    def __init__(self, name):
        self.name = name

    def __str__(self):
        return 'A style with same name already exists: {0.name}'.format(self)


@public
class StyleUpdateError(MailmanError):
    """Tried to modify an immutable style."""
    def __init__(self, style_id):
        self.style_id = style_id

    def __str__(self):
        return 'An immutable style cannot be changed.'


@public
class StyleUpdatedEvent:
    """A style was updated."""

    def __init__(self, styleid):
        self.style_id = styleid


@public
class IStyle(Interface):
    """Application of a style to an existing mailing list."""

    style_id = Attribute(
        """The id of the style. Must be unique. It is immutable.
        This acts as the primary key in identifying a style.""")

    name = Attribute(
        """Name of this style. Must be unique within the level of
        viewability. For example, for a style having a domain level
        viewability there can't be a style within the same domain having
        same name as this style. A style can be renamed as well.""")

    parent_id = Attribute(
        """The style_id of the style from which this style is derived from.
        This acts as a link between a parent style and a child style and
        will be None in case this style doesn't inherit from any other
        style.""")

    stylets = Attribute(
        """A list of id of stylets of which this style is composed of. Its
        an ordered list such that the stylets at the end override the values of
        the common attributes of the earlier stylets. All the stylets override
        the values of the common attributes of the parent style.""")

    list_id = Attribute(
        """The list_id of the mailing list with which this style is associated.
        A None value indicates that the style is not associated with any
        mailing list.""")

    domain = Attribute(
        """The mail_host with which this style is associated. A None value
        indicates that the style is not associated with any domain.""")

    has_children = Attribute(
        """Indicates the whether any style derives from this style.""")

    is_immutable = Attribute(
        """Flag indicating whether this style can be modified or not. A style
        once set immutable can't be modified.""")

    attributes = Attribute(
        """A dictionary containning all the styleable attributes along with
        their values as defined in the style.""")

    viewability = Attribute(
        """Viewability of this style.""")

    def rename(name):
        """Rename a style.

        :param name: The new name of style.
        :type name: string
        :raises StyleAlreadyExistsError: If a style with same name and
            viewability already exists.
        """

    def add_stylet(stylet_id):
        """Add a stylet to the style.

        This stylet will be added at the top of the stack(styles are stack
        of stylets) and hence it will override the values of all the common
        attributes of previous stylets.

        :type stylet_id: int
        :param stylet_id: Stylet ID of the stylet to be added.
        :raises NoSuchStyletError: If there is no such stylet currently
            registered.
        """

    def remove_stylet(stylet_id):
        """Remove a stylet from the style.

        :type stylet_id: int
        :param stylet_id: Stylet ID of the stylet to be added.
        :raises NoSuchStyletError: If there is no such stylet currently
            registered or present in the style.
        """
