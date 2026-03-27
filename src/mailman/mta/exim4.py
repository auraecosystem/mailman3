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
from mailman.interfaces.listmanager import IListManager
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
        """See `IMailTransportAgentLifecycle`."""
        self.regenerate()

    delete = create

    def regenerate(self, directory=None):
        """See `IMailTransportAgentLifecycle`."""
        if directory is None:
            directory = config.VAR_DIR
        # Create the domains directory if it doesn't exist.
        # Exim4 uses: domainlist mm_domains=dsearch;/path/to/var/domains
        domains_dir = os.path.join(directory, 'domains')
        os.makedirs(domains_dir, exist_ok=True)
        # Get all current domains from the list manager.
        list_manager = getUtility(IListManager)
        domains = set()
        for list_name, mail_host in list_manager.name_components:
            domains.add(mail_host)
        # Write one empty file per domain.
        for domain in domains:
            domain_file = os.path.join(domains_dir, domain)
            with open(domain_file, 'w', encoding='utf-8') as fp:
                fp.write('')
        # Remove files for domains that no longer exist.
        for filename in os.listdir(domains_dir):
            if filename not in domains:
                os.remove(os.path.join(domains_dir, filename))