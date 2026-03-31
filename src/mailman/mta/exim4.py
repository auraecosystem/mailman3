# Copyright (C) 2013-2025 by the Free Software Foundation, Inc.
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

"""Creation/deletion hooks for the Exim4 MTA."""

import os

from mailman.config import config
from mailman.interfaces.domain import IDomainManager
from mailman.interfaces.mta import IMailTransportAgentLifecycle
from public import public
from zope.component import getUtility
from zope.interface import implementer


@public
@implementer(IMailTransportAgentLifecycle)
class LMTP:
    """Connect Mailman to Exim4 via LMTP.

    See `IMailTransportAgentLifecycle`.
    """

    def __init__(self):
        pass

    def create(self, mlist):
        pass

    delete = create

    def regenerate(self, directory=None):
        """See `IMailTransportAgentLifecycle`."""

    # If directory is not explicitly provided, do nothing.
    # This prevents interfering with test environments.
        if directory is None:
            return

        manager = getUtility(IDomainManager)
        domains = manager.get_all()

        domains_dir = os.path.join(directory, 'domains')

        try:
            os.makedirs(domains_dir, exist_ok=True)
        except OSError:
            return

        try:
            existing_files = {
                fname for fname in os.listdir(domains_dir)
                if os.path.isfile(os.path.join(domains_dir, fname))
            }
        except OSError:
            existing_files = set()

        current_domains = set()

        for domain in domains:
            name = domain.mail_host
            if not name:
                continue

            current_domains.add(name)

            filepath = os.path.join(domains_dir, name)
            try:
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(name + '\n')
            except OSError:
                continue

        for fname in existing_files - current_domains:
            try:
                os.remove(os.path.join(domains_dir, fname))
            except OSError:
                continue