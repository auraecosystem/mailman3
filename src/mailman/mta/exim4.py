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

        # Get all domains from Mailman
        manager = getUtility(IDomainManager)
        domains = manager.get_all()

        # Directory: var_dir/domains
        domains_dir = os.path.join(config.VAR_DIR, 'domains')
        os.makedirs(domains_dir, exist_ok=True)

        # Only consider files (avoid unexpected entries)
        existing_files = {
            fname for fname in os.listdir(domains_dir)
            if os.path.isfile(os.path.join(domains_dir, fname))
        }

        current_domains = set()

        # Create/update domain files
        for domain in domains:
            name = domain.mail_host
            current_domains.add(name)

            filepath = os.path.join(domains_dir, name)
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(name + '\n')

        # Remove stale domain files
        for fname in existing_files - current_domains:
            os.remove(os.path.join(domains_dir, fname))
            