# Copyright (C) 2023-2024 by the Free Software Foundation, Inc.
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

"""add autocrypt state

Revision ID: af3fc918fad3
Revises: 2156fc3f6f7d
Create Date: 2023-12-24 12:40:06.547477

"""
import sqlalchemy as sa
from sqlalchemy import Column, DateTime, LargeBinary

from alembic import op
from mailman.database.helpers import is_sqlite, exists_in_db
from mailman.database.types import SAUnicode4Byte



# revision identifiers, used by Alembic.
revision = 'af3fc918fad3'
down_revision = '2156fc3f6f7d'


def upgrade():
    op.add_column("address", Column("ac_last_seen", DateTime()))
    op.add_column("address", Column("ac_autocrypt_timestamp", DateTime()))
    op.add_column("address", Column("ac_public_key", LargeBinary()))
    op.add_column("address", Column("ac_prefer_encrypt", SAUnicode4Byte()))

def downgrade():
    op.drop_column("address", "ac_prefer_encrypt")
    op.drop_column("address", "ac_public_key")
    op.drop_column("address", "ac_autocrypt_timestamp")
    op.drop_column("address", "ac_last_seen")
