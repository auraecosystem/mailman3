
from graphene import relay
from graphene_sqlalchemy import SQLAlchemyObjectType

from mailman.model.domain import Domain
from mailman.model.mailinglist import MailingList
from mailman.model.member import Member
from mailman.model.preferences import Preferences
from mailman.model.address import Address
from mailman.model.bans import Ban
from mailman.model.user import User
from public import public
from zope.component import getUtility


@public
class DomainNode(SQLAlchemyObjectType):
    class Meta:
        model = Domain
        interfaces = (relay.Node, )

@public
class MailingListNode(SQLAlchemyObjectType):
    class Meta:
        model = MailingList
        interfaces = (relay.Node, )

@public
class UserNode(SQLAlchemyObjectType):
    class Meta:
        model = User
        interfaces = (relay.Node, )

@public
class MemberNode(SQLAlchemyObjectType):
    class Meta:
        model = Member
        interfaces = (relay.Node, )

@public
class AddressNode(SQLAlchemyObjectType):
    class Meta:
        model = Address
        interfaces = (relay.Node, )

@public
class PreferencesNode(SQLAlchemyObjectType):
    class Meta:
        model = Preferences
        interfaces = (relay.Node, )

@public
class BansNode(SQLAlchemyObjectType):
    class Meta:
        model = Ban
        interfaces = (relay.Node, )
