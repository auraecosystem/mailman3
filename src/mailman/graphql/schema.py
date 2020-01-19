"""GraphQL schema for Mailman Core's API. """
import graphene

from graphene import  relay
from graphene_sqlalchemy import SQLAlchemyConnectionField
from mailman.config import config
from mailman.graphql.models import (
    AddressNode, BansNode,  DomainNode,
    MailingListNode, MemberNode, PreferencesNode, UserNode)


class Query(graphene.ObjectType):
    node = relay.Node.Field()

    all_addresses = SQLAlchemyConnectionField(AddressNode)
    all_bans = SQLAlchemyConnectionField(BansNode)
    all_domains = SQLAlchemyConnectionField(DomainNode)
    all_mailinglists = SQLAlchemyConnectionField(MailingListNode)
    all_members = SQLAlchemyConnectionField(MemberNode)
    all_preferences = SQLAlchemyConnectionField(PreferencesNode)
    all_users = SQLAlchemyConnectionField(UserNode)

    mailinglist = relay.Node.Field(MailingListNode)
    address = relay.Node.Field(AddressNode)
    user = relay.Node.Field(UserNode)
    member = relay.Node.Field(MemberNode)
    domain = relay.Node.Field(Domain)


schema = graphene.Schema(
    query=Query,
    types=[AddressNode, BansNode,  DomainNode, MailingListNode,
           MemberNode, PreferencesNode, UserNode]
)


