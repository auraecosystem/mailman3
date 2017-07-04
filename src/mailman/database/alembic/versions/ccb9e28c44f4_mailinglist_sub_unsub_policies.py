# Copyright (C) 2015-2017 by the Free Software Foundation, Inc.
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

"""Change the subscription_policy and unsubscription_policy attribute type.

Revision ID: ccb9e28c44f4
Revises: 7c5b39d1ecc4
Create Date: 2017-07-05 00:02:18.238155

Changes the [un]subscription_policy MailingList attributes to a string keyä
of the workflow name from an Enum.
"""

import sqlalchemy as sa

from alembic import op

from mailman.database.types import SAUnicode
from mailman.interfaces.mailinglist import SubscriptionPolicy
from mailman.workflows.subscription import (
    ConfirmModerationSubscriptionPolicy, ConfirmSubscriptionPolicy,
    ModerationSubscriptionPolicy, OpenSubscriptionPolicy)
from mailman.workflows.unsubscription import (
    ConfirmModerationUnsubscriptionPolicy, ConfirmUnsubscriptionPolicy,
    ModerationUnsubscriptionPolicy, OpenUnsubscriptionPolicy)

# revision identifiers, used by Alembic.
revision = 'ccb9e28c44f4'
down_revision = '7c5b39d1ecc4'


mlist_table = sa.sql.table(
        'mailinglist',
        sa.sql.column('id', sa.Integer),
        sa.sql.column('old_subscription_policy', sa.Integer),
        sa.sql.column('old_unsubscription_policy', sa.Integer),
        sa.sql.column('subscription_policy', SAUnicode),
        sa.sql.column('unsubscription_policy', SAUnicode)
        )

sub_map = {
    SubscriptionPolicy.open.value: OpenSubscriptionPolicy.name,
    SubscriptionPolicy.confirm.value: ConfirmSubscriptionPolicy.name,
    SubscriptionPolicy.moderate.value: ModerationSubscriptionPolicy.name,
    SubscriptionPolicy.confirm_then_moderate.value:
        ConfirmModerationSubscriptionPolicy.name
    }

sub_inv_map = {v: k for k, v in sub_map.items()}

unsub_map = {
    SubscriptionPolicy.open.value: OpenUnsubscriptionPolicy.name,
    SubscriptionPolicy.confirm.value: ConfirmUnsubscriptionPolicy.name,
    SubscriptionPolicy.moderate.value: ModerationUnsubscriptionPolicy.name,
    SubscriptionPolicy.confirm_then_moderate.value:
        ConfirmModerationUnsubscriptionPolicy.name
    }

unsub_inv_map = {v: k for k, v in unsub_map.items()}


def upgrade():
    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.alter_column('subscription_policy',
                              new_column_name='old_subscription_policy',
                              existing_type=sa.Integer, existing_nullable=True)
        batch_op.alter_column('unsubscription_policy',
                              new_column_name='old_unsubscription_policy',
                              existing_type=sa.Integer, existing_nullable=True)

    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.add_column(sa.Column('subscription_policy', SAUnicode))
        batch_op.add_column(sa.Column('unsubscription_policy', SAUnicode))

    connection = op.get_bind()
    for (table_id, old_sub_policy, old_unsub_policy, sub_policy,
         unsub_policy) in connection.execute(mlist_table.select()).fetchall():
        new_sub = sub_map.get(old_sub_policy,
                              ConfirmSubscriptionPolicy.name)

        new_unsub = unsub_map.get(old_unsub_policy,
                                  ConfirmUnsubscriptionPolicy.name)

        connection.execute(mlist_table.update().where(
                mlist_table.c.id == table_id).values(
                subscription_policy=new_sub,
                unsubscription_policy=new_unsub
                ))

    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.drop_column('old_subscription_policy')
        batch_op.drop_column('old_unsubscription_policy')


def downgrade():
    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.alter_column('subscription_policy',
                              new_column_name='old_subscription_policy',
                              existing_type=SAUnicode)
        batch_op.alter_column('unsubscription_policy',
                              new_column_name='old_unsubscription_policy',
                              existing_type=SAUnicode)

    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.add_column(sa.Column('subscription_policy', sa.Integer,
                                      nullable=True))
        batch_op.add_column(sa.Column('unsubscription_policy', sa.Integer,
                                      nullable=True))

    connection = op.get_bind()
    for (table_id, old_sub_policy, old_unsub_policy, sub_policy,
         unsub_policy) in connection.execute(mlist_table.select()).fetchall():

        new_sub = sub_inv_map.get(old_sub_policy,
                                  SubscriptionPolicy.confirm.value)
        new_unsub = unsub_inv_map.get(old_unsub_policy,
                                      SubscriptionPolicy.confirm.value)

        connection.execute(mlist_table.update().where(
                mlist_table.c.id == table_id).values(
                subscription_policy=new_sub,
                unsubscription_policy=new_unsub
                ))

    with op.batch_alter_table('mailinglist') as batch_op:
        batch_op.drop_column('old_subscription_policy')
        batch_op.drop_column('old_unsubscription_policy')
