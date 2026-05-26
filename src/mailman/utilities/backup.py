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

"""Backup routines."""

import datetime

from enum import Enum
from mailman.interfaces.mailinglist import IMailingList
from public import public


# Attributes that represent complex relationships, rosters, or are handled
# by separate dedicated export routines.
EXCLUDES = {
    # Rosters
    'administrators',
    'digest_members',
    'members',
    'moderators',
    'nonmembers',
    'owners',
    'regular_members',
    'subscribers',
    # Relational Objects
    'domain',
    # Explicitly excluded by spec
    'acceptable_aliases',
    'filter_extensions',
    'filter_types',
    'pass_extensions',
    'pass_types',
    'moderator_password',
}


def _coerce_for_json(value):
    """Coerce a value to a JSON-serializable type."""
    if isinstance(value, Enum):
        return value.name
    if isinstance(value, datetime.timedelta):
        return value.total_seconds()
    if isinstance(value, datetime.datetime):
        return value.isoformat()
    if isinstance(value, bytes):
        return value.decode('utf-8', 'replace')
    return value


@public
def export_list_config(mlist):
    """Export the scalar configuration fields of a mailing list.

    :param mlist: The mailing list.
    :type mlist: `IMailingList`
    :return: A dictionary of the list's configuration.
    :rtype: dict
    """
    config_dict = {}

    for key in IMailingList.names():
        if key in EXCLUDES:
            continue

        try:
            value = getattr(mlist, key, None)
        except Exception:
            # Gracefully skip fields that might be defined in the interface
            # but fail to load or don't exist in this specific runtime version.
            continue

        # Skip callables (interface methods like get_roster, subscribe, etc.)
        if callable(value):
            continue

        # Certain lists of strings are stored natively, coerce inner items if needed
        if isinstance(value, (list, tuple)):
            config_dict[key] = [_coerce_for_json(item) for item in value]
        else:
            config_dict[key] = _coerce_for_json(value)

    return config_dict


@public
def export_content_filters(mlist):
    """Export the content filter configuration of a mailing list.

    :param mlist: The mailing list.
    :type mlist: `IMailingList`
    :return: A dictionary of the list's content filter configuration.
    :rtype: dict
    """
    return {
        'filter_types': list(mlist.filter_types),
        'pass_types': list(mlist.pass_types),
        'filter_extensions': list(mlist.filter_extensions),
        'pass_extensions': list(mlist.pass_extensions),
    }
