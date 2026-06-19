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

"""Model for inherited mailing list configuration."""

from mailman.database.model import Model
from mailman.database.types import Enum
from mailman.interfaces.action import Action
from mailman.interfaces.archiver import ArchivePolicy
from mailman.interfaces.mailinglist import (
    ArchiveRenderingMode,
    SubscriptionPolicy,
)
from mailman.model.roster import RosterVisibility
from public import public
from sqlalchemy import Boolean, Column, Integer


INHERITABLE_CONFIGURATION_ATTRIBUTES = (
    'admin_immed_notify',
    'admin_notify_held_with_attachment',
    'admin_notify_mchanges',
    'administrivia',
    'archive_policy',
    'archive_rendering_mode',
    'default_member_action',
    'default_nonmember_action',
    'member_roster_visibility',
    'send_goodbye_message',
    'send_welcome_message',
    'subscription_policy',
    'unsubscription_policy',
)


@public
class MailingListConfiguration(Model):
    """Configuration attributes that dynamic sublists may inherit
    from the parent."""

    __tablename__ = 'mailinglistconfiguration'

    id = Column(Integer, primary_key=True)
    admin_immed_notify = Column(Boolean)
    admin_notify_held_with_attachment = Column(Boolean)
    admin_notify_mchanges = Column(Boolean)
    administrivia = Column(Boolean)
    archive_policy = Column(Enum(ArchivePolicy))
    archive_rendering_mode = Column(Enum(ArchiveRenderingMode))
    default_member_action = Column(Enum(Action))
    default_nonmember_action = Column(Enum(Action))
    member_roster_visibility = Column(Enum(RosterVisibility))
    send_goodbye_message = Column(Boolean)
    send_welcome_message = Column(Boolean)
    subscription_policy = Column(Enum(SubscriptionPolicy))
    unsubscription_policy = Column(Enum(SubscriptionPolicy))

    def clear(self, *attributes):
        """Clear one or all local inheritable configuration values."""
        if not attributes:
            for name in INHERITABLE_CONFIGURATION_ATTRIBUTES:
                setattr(self, name, None)
            return
        for attribute in attributes:
            if attribute not in INHERITABLE_CONFIGURATION_ATTRIBUTES:
                raise ValueError(
                    'Not an inheritable configuration attribute: {}'.format(
                        attribute))
            setattr(self, attribute, None)
