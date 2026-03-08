# Copyright (C) 2011-2025 by the Free Software Foundation, Inc.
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

"""Application level domain support."""

from mailman.app.lifecycle import remove_list
from mailman.interfaces.domain import DomainDeletingEvent
from public import public


@public
def handle_DomainDeletingEvent(event):
    """Delete all mailing lists in a domain when the domain is deleted."""

    if not isinstance(event, DomainDeletingEvent):
        return
    for mailing_list in list(event.domain.mailing_lists):
        remove_list(mailing_list)
