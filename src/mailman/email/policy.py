# Copyright (C) 2023 by the Free Software Foundation, Inc.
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
import re

from email.policy import EmailPolicy


class Policy(EmailPolicy):

    def header_max_count(self, name):
        """
        We do not want the policy to raise an exception when providing
        the same header multiple times.
        """
        return None

    def header_fetch_parse(self, name, value):
        """
        Handles the bogus cases of Message-IDs. See #1065.
        """
        if name.lower() == 'message-id':
            value = re.sub(r'^<?\[(.*)\]>?', r'<\1>', value)
        return super().header_fetch_parse(name, value)


email_policy = Policy()
