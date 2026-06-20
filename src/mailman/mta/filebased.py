# Copyright (C) 2019-2019 by the Free Software Foundation, Inc.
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

"""Save a copy of delivering message to disk"""

import os
import copy
import datetime

from mailman.config import config
from mailman.interfaces.mailinglist import Personalization
from mailman.interfaces.mta import IMailTransportAgentDelivery
from mailman.mta.decorating import DecoratingMixin
from mailman.mta.personalized import PersonalizedMixin
from mailman.mta.verp import VERPMixin
from mailman.utilities.string import expand
from public import public
from zope.interface import implementer


@public
@implementer(IMailTransportAgentDelivery)
class FileMTA(VERPMixin, DecoratingMixin, PersonalizedMixin):

    def __init__(self, *args, file_path=None, individual_delivery=None):
        self.callbacks = []
        self._individual_delivery = individual_delivery
        if individual_delivery:
            self.callbacks.extend([
                self.avoid_duplicates,
                self.decorate,
                self.personalize_to,
                ])
        if not file_path:
            file_path = (
                expand(config.mta.file_path, None, config.paths)
                if config.mta.file_path else None)

        if not isinstance(file_path, str):
            raise ValueError(
                'Expected a valid string as file_path, got {}'.format(type(
                    self.file_path
                    ).name))

        self.file_path = os.path.abspath(file_path)
        try:
            os.makedirs(self.file_path, exist_ok=True)
        except FileExistsError:
            raise FileExistsError(
                'Path for email messages exists, but not a directory: {}'
                .format(
                    self.file_path)
                )
        except OSError as err:
            raise ValueError(
                'Could not create directory for saving email messages: {} ({})'
                .format(self.file_path, err)
                )
        if not os.access(self.file_path, os.W_OK):
            raise PermissionError(
                'No write permission to message directory: {}'
                .format(self.file_path)
                )

        self._stream = open(self._get_filename(), 'ab')

    def _get_filename(self):
        """Generate the filename to save."""
        timestamp = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
        fname = str(timestamp) + '.log'
        return os.path.join(self.file_path, fname)

    def deliver(self, mlist, msg, msgdata):
        recipients = msgdata.get('recipients', set())
        if self._individual_delivery:
            for recipient in recipients:
                self._stream.write(
                    bytes('Individual Delivery: {}\n\n'.format(recipient),
                          'ascii')
                    )
                message_copy = copy.deepcopy(msg)
                msgdata_copy = msgdata.copy()
                msgdata_copy['recipient'] = recipient
                member = mlist.members.get_member(recipient)
                msgdata_copy['member'] = member
                for callback in self.callbacks:
                    callback(mlist, message_copy, msgdata_copy)
                self._stream.write(msg.message().as_bytes() + b'\n')
                self._stream.write(b'-' * 79 + b'\n')
        else:
            self._stream.write(
                bytes('Bulk Delivery: {} \n\n'.format(', '.join(recipients)),
                      'ascii'))
            self._stream.write(msg.as_bytes() + b'\n')
            self._stream.write(b'-' * 79 + b'\n')

    def close(self):
        if self._stream and not self._stream.closed:
            self._stream.close()
        self._stream = None


@public
def deliver(mlist, msg, msgdata):
    recipients = msgdata.get('recipients', set())
    if not recipients:
        # Could be None, could be an empty sequence.
        return
    if msgdata.get('verp', False) or \
            mlist.personalize != Personalization.none:
        agent = FileMTA(individual_delivery=True)
    else:
        agent = FileMTA()

    agent.deliver(mlist, msg, msgdata)
    agent.close()
