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

"""Interface for stylet manager."""

from mailman import public
from mailman.interfaces.errors import MailmanError
from zope.interface import Attribute, Interface


@public
class NoSuchStyletError(MailmanError):
    """There is no stylet with given stylet id currently registered."""
    def __init__(self, styletid):
        self.stylet_id = styletid

    def __str__(self):
        return 'There is no stylet with such stylet id currently registered.'


@public
class StyletInUseError(MailmanError):
    """This stylet is being used by some style and hence can't be deleted."""
    def __init__(self, styletid):
        self.stylet_id = styletid

    def __str__(self):
        return 'This stylet is in use and hence can not be deleted.'


@public
class IStyletManager(Interface):
    """A manager for stylet."""

    stylets = Attribute(
        """An iterator over all the stylets known to the manager.""")

    def register(name, attributes, list_id, domain):
        """Create a new stylet with given name and attributes.

        :type name: string
        :param name: Name of the new stylet.
        :type attributes: dict
        :param attributes: A dictionary containning some or all of the
            styleable attributes and their values as key value pairs.
        :type list_id: string
        :param list_id: The list id of the mailing list to which this stylet
            is associated.
        :type domain: string
        :param domain: The mail host of the domain to which this stylet is
            associated.
        :return: The new created stylet.
        :rtype: 'IStylet'
        :raises StyletAlreadyExistsError: If a stylet having same name and
            viewability is already registered.
        :raises BadStyletSpecificationError: If an invalid attribute is
            specified in the attributes dictionary.
        """

    def get_by_name(name):
        """Returns a list of stylets having same name as mentioned.

        Since the name of a stylet is unique within the level of viewability
        hence it is possible for a number of stylets to share the same name but
        having different viewability. The stylets are returned in order sorted
        by Stylet ID.

        :type name: string
        :param name: A stylet name.
        :return: A list of all the stylets having same name as mentioned. List
            wil be empty in case there are no such stylets.
        :rtype: list of 'IStylet'
        """

    def get_by_stylet_id(stylet_id):
        """Returns the stylet with the given 'stylet_id' or None.

        :type stylet_id: int
        :param stylet_id: A stylet id.
        :return: The stylet with the given stylet id or None if there is no
            stylet with such stylet id currently registered.
        :rtype: 'IStylet' or None
        """

    def get_by_domain(domain):
        """Returns a list of stylets associated with a domain.

        A stylet is said to be associated with a domain if its 'domain'
        attribute is equal to 'mail_host' of the domain. A stylet associated
        to a domain is visible only to the lists within that domain. The
        stylets are returned in order sorted by Stylet ID.

        :type domain: string
        :param domain: The email host name for the domain.
        :return: A list of all the stylets associated with this domain.
            It will be empty in case there are no stylets associated with
            the given domain.
        :rtype: list of 'IStylet'
        """

    def get_by_list_id(list_id):
        """Return a list of stylets associated with a list.

        :type list_id: string
        :param list_id: List ID of a mailing list.
        :return: A list of all the stylets associated with the list.
            It will be empty in case there are no stylets associated
            with the given list.
        :rtype: list of 'IStylet'
        """

    def get_stylet(name, list_id, domain):
        """Return the stylet corresponding to the given description.

        :type name: string
        :param name: A stylet name.
        :type list_id: string
        :param list_id: List ID of a mailing list.
        :type domain: string
        :param domain: The email host name for the domain.
        :return: The stylet matching the given description or None if there is
            no matching stylet.
        :rtype: 'IStylet' or None
        """

    def unregister(stylet_id):
        """Unregister the stylet with the given id.

        :type stylet_id: int
        :param stylet_id: Stylet ID of the stylet to be unregistered.
        :raises NoSuchStyletError: If there is no such stylet currently
            registered.
        :raises StyletInUseError: If the stylet is being used by some style and
            subsequently can't be deleted.
        """
