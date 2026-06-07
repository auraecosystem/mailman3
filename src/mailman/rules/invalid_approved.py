# Copyright (C) 2025 by the Free Software Foundation, Inc.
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

"""Check for invalid Approved header password."""

from mailman.core.i18n import _
from mailman.interfaces.rules import IRule
from public import public
from zope.interface import implementer


@public
@implementer(IRule)
class InvalidApproved:
    """The invalid approved password rule."""

    name = 'invalid-approved'
    description = _('Match messages with an invalid Approved password.')
    record = True

    def check(self, mlist, msg, msgdata):
        """See `IRule`."""
        if msgdata.get('has_approved', False):
            msgdata['moderation_sender'] = msg.sender
            with _.defer_translation():
                msgdata.setdefault('moderation_reasons', []).append(
                    _('The Approved password did not match'))
            return True
        return False
