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

"""Interface for managing styles."""

from mailman import public
from mailman.interfaces.errors import MailmanError
from zope.interface import Attribute, Interface


@public
class NoSuchStyleError(MailmanError):
    """Attempt to access a style that does not exist."""

    def __init__(self, style_id):
        self.style_id = style_id

    def __str__(self):
        return 'No such style currently registered: {0.style_id}'.format(self)


@public
class StyleInUseError(MailmanError):
    """Attempted to delete a style which is in use.

    A style is said to be in use if it is either parent of a style or is being
    used by a mailing list.
    """

    def __init__(self, style_id):
        self.style_id = style_id

    def __str__(self):
        return 'Style is currently in use and hence can not be deleted.'


@public
class IStyleManager(Interface):
    """A manager of styles."""

    def register(name, stylets, parent_id, list_id, domain):
        """Register a new style.

        :type name: string
        :param name: Name of new style.
        :type stylets: list
        :param stylets: A list of id of stylets of which this style is composed
            of. Its an ordered list such that the stylets at the end override
            the values of the common attributes of the earlier stylets.
        :type parent_id: int
        :param parent_id: ID of the style from which this style inherits.
        :type list_id: string
        :param list_id: 'list_id' of the mailing list with which this style is
            associated.
        :type domain: string
        :param domain: 'mail_host' of the domain with which this style is
            associated.
        :raises StyleAlreadyExistsError: If a style having same name and
            viewability is already registered.
        :raises NoSuchStyletError: If an invalid id is specified in the
            attributes dictionary.
        :return: The newly created 'IStyle'.
        :rtype: 'IStyle'
        """

    def get_by_name(style_name):
        """Returns a list of styles having same name as mentioned.

        Since the name of a style is unique within the level of its viewability
        hence it is possible for a number of styles to share the same name but
        having different viewability. The styles are returned in order sorted
        by Style ID.

        :type style_name: string
        :param style_name: Name of style to search for.
        :return: A list of 'IStyle' having same name as mentioned. List will be
            empty in case there are no matching styles.
        :rtype: list of 'IStyle'
        """

    def get_by_style_id(styleid):
        """Returns the style with the given style id or None.

        :type styleid: int
        :param styleid: A style id.
        :return: The style with the given style id or None if there is no
            style with such style id currently registered.
        :rtype: 'IStyle' or None.
        """

    def get_by_domain(domain):
        """Returns a list of styles associated with a domain.

        A style is said to be associated with a domain if its 'domain'
        attribute is equal to 'mail_host' of the domain. A style associated
        to a domain is visible only to the lists within that domain. The
        styles are returned in order sorted by Style ID.

        :type domain: string
        :param domain: The email host name for the domain.
        :return: A list of all the 'IStyle' associated with the domain. List
            will be empty in case there are no matching styles.
        :rtype: list of 'IStyle'
        """

    def get_by_list_id(list_id):
        """Returns a list of styles associated with a list.

        A style is said to be associated with a mailing list if its 'list_id'
        attribute is equal to the 'list_id' of the mailing list. A style which
        is associated with a list is visible only to that list. The styles are
        returned in order sorted by Style ID.

        :type list_id: string
        :param list_id: List ID of a mailing list.
        :return: A list of all the 'IStyle' associated with the list. List will
            be empty in case there are no matching styles.
        :rtype: list of 'IStyle'
        """

    def get_style(name, list_id, domain):
        """Return a style corresponding to the given description.

        :type name: string
        :param name: A style name.
        :type list_id: string
        :param list_id: List ID of a mailing list.
        :type domain: string
        :param domain: The email host name for the domain.
        :return: The style matching the given description or None if there is
            no matching style.
        :rtype: 'IStyle' or None
        """

    def get_children(style_id):
        """Return a list of children styles of a style.

        The list returned contains all the styles which are children of the
        given style in order sorted by style id.

        :type style_id: int
        :param style_id: Style ID of the style whose children are required.
        :return: A list of all the children of the given style. List will be
            empty in case the mentioned style has no children.
        :rtype: list of 'IStyle'
        """

    def get_mailing_lists(style_id):
        """Returns a list of all mailing lists using this style.

        :type style_id: int
        :param style_id: Style ID of the style.
        :return: A list of all the mailing lists which are using this style.
            List will be empty in case there are no mailing lists using this
            style.
        :rtype: list of 'IMailingList'
        """

    styles = Attribute(
        """An iterator over all the styles known to the manager.""")

    def populate():
        """Populate the default stylets and styles into the database.

        Stylets and styles will be added to the database only if both the
        'stylet' and the 'style' tables are empty. It doesn't matter whether
        the default stylets/styles are present or not.
        """

    def unregister(style_id):
        """Unregister the style with the given id.

        If a style is a parent of some other style or is being currently used
        by some mailing list then it can't be deleted from the database.

        :type style_id: int
        :param style_id: Style ID of the style to unregister.
        :raises NoSuchStyleError: If there is no such style currently
            registered.
        :raises StyleInUseError: If the style is parent of some other style or
            is being used by some mailing list.
        """

    def apply(style_id, mailing_list):
        """Apply the style with the given id to the mailing list.

        :type style_id: int
        :param styleid: The 'style_id' of the style to be applied.
        :type mailing_list: `IMailingList`
        :param mailing_list: The mailing list to which the style is to be
            applied.
        :raises NoSuchStyleError: If there is no such style currently
            registered.
        """
