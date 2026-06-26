# Copyright (C) 2026 by the Free Software Foundation, Inc.
#
# This file is part of GNU Mailman.
#
# GNU Mailman is free software: you can redistribute it and/or modify it
# under the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version.
#
# GNU Mailman is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
# more details.
#
# You should have received a copy of the GNU General Public License along
# with GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

"""Interface for mailing list backup and restore."""

from public import public
from zope.interface import Interface


@public
class IBackupManager(Interface):
    """The manager for mailing list backups."""

    def export_list(mlist):
        """Export the given mailing list configuration.

        :param mlist: The mailing list to export.
        :type mlist: `IMailingList`
        :return: A JSON-serializable dictionary of the list's configuration.
        :rtype: dict
        """

    def restore_list(data, fqdn_listname=None, overwrite=False):
        """Restore a mailing list configuration from a backup dictionary.

        :param data: The parsed JSON backup dictionary.
        :type data: dict
        :param fqdn_listname: The fully qualified list name to restore into.
            If None, uses the value from the backup data.
        :type fqdn_listname: str
        :param overwrite: Whether to overwrite an existing list.
        :type overwrite: bool
        :return: The restored mailing list.
        :rtype: `IMailingList`
        """
