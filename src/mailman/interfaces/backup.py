# Copyright (C) 2026 by the Free Software Foundation, Inc.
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
# GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

"""Interface for mailing list backup and restore."""

from public import public
from zope.interface import Interface


@public
class IBackupManager(Interface):
    """The manager for mailing list backups."""

    def export_list(mlist, output_path):
        """Export the given mailing list configuration to a file.

        :param mlist: The mailing list to export.
        :type mlist: `IMailingList`
        :param output_path: The file path where the backup JSON will be saved.
        :type output_path: str
        """

    def restore_list(backup_path, mlist=None, overwrite=False):
        """Restore a mailing list configuration from a backup file.

        :param backup_path: The file path to the backup JSON file.
        :type backup_path: str
        :param mlist: The target mailing list. If None, the list is restored
            based on the identifier in the backup file.
        :type mlist: `IMailingList`
        :param overwrite: Whether to overwrite existing configuration if the
            target list already exists.
        :type overwrite: bool
        :return: The restored mailing list.
        :rtype: `IMailingList`
        """
