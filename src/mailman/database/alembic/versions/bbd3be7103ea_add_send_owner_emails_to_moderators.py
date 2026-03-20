# Copyright (C) 2020-2026 by the Free Software Foundation, Inc.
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

"""add send_owner_emails_to_moderators

Revision ID: bbd3be7103ea
Revises: bf4cf66cf589
Create Date: 2026-03-20 11:30:48.175704

"""
import sqlalchemy as sa

from alembic import op


# revision identifiers, used by Alembic.
revision = 'bbd3be7103ea'
down_revision = 'bf4cf66cf589'


def upgrade():
    op.add_column(
        'mailinglist',
        sa.Column(
            'send_owner_emails_to_moderators',
            sa.Boolean(),
            nullable=True
        )
    )


def downgrade():
    op.drop_column('mailinglist', 'send_owner_emails_to_moderators')
