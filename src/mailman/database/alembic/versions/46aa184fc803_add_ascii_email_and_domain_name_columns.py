# Copyright (C) 2020-2023 by the Free Software Foundation, Inc.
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

"""add ascii email and domain name columns

Revision ID: 46aa184fc803
Revises: 8cc1f79f4459
Create Date: 2024-09-30 14:39:38.880905

"""

from alembic import op
from sqlalchemy import Column, String


# revision identifiers, used by Alembic.
revision = '46aa184fc803'
down_revision = '8cc1f79f4459'


def upgrade():
    op.add_column('domain', Column('mail_host_alabel', String))
    op.add_column('address', Column('email_alabel', String))
    op.create_index(
        op.f('ix_address_email_alabel'), 'address', ['email_alabel'])
    op.add_column('mailinglist', Column('mail_host_alabel', String))
    op.add_column('ban', Column('email_alabel', String))


def downgrade():
    op.drop_column('domain', 'mail_host_alabel')
    op.drop_index(op.f('ix_address_email_alabel'), table_name='address')
    op.drop_column('address', 'email_alabel')
    op.drop_index(
        op.f('ix_mailinglist_mail_host_alabel'), table_name='mailinglist')
    op.drop_column('mailinglist', 'mail_host_alabel')
    op.drop_index(op.f('ix_ban_email_alabel'), table_name='ban')
    op.drop_column('ban', 'email_alabel')
