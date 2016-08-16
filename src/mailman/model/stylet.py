# Copyright (C) 2007-2016 by the Free Software Foundation, Inc.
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

"""Model for stylets."""

from mailman import public
from mailman.database.model import Model
from mailman.database.transaction import dbconnection, transaction
from mailman.database.types import Enum, SAUnicode
from mailman.interfaces.action import Action, FilterAction
from mailman.interfaces.archiver import ArchivePolicy
from mailman.interfaces.autorespond import ResponseAction
from mailman.interfaces.bounce import UnrecognizedBounceDisposition
from mailman.interfaces.digests import DigestFrequency
from mailman.interfaces.mailinglist import (
    Personalization, ReplyToMunging, SubscriptionPolicy)
from mailman.interfaces.nntp import NewsgroupModeration
from mailman.interfaces.styleable import IStyleable, Viewability
from mailman.interfaces.stylet import (
    BadStyletSpecificationError, IStylet, StyletAlreadyExistsError,
    StyletUpdateError, StyletUpdatedEvent)
from sqlalchemy import (
    Boolean, Column, Float, Integer, Interval, PickleType)
from sqlalchemy.event import listen
from sqlalchemy.orm import Session
from zope.event import notify
from zope.interface import implementer


stylets_updated = []


@public
@implementer(IStylet)
class Stylet(Model):
    """See 'IStylet'."""

    __tablename__ = 'stylet'

    # Stylet identity
    stylet_id = Column(Integer, primary_key=True)
    _name = Column('name', SAUnicode, index=True, nullable=False)
    list_id = Column(SAUnicode, index=True)
    domain = Column(SAUnicode, index=True)
    is_immutable = Column(Boolean)

    # Attributes related to List identity.
    acceptable_aliases = Column(PickleType)
    advertised = Column(Boolean)
    allow_list_posts = Column(Boolean)
    anonymous_list = Column(Boolean)
    description = Column(SAUnicode)
    display_name = Column(SAUnicode)
    encode_ascii_prefixes = Column(Boolean)
    include_rfc2369_headers = Column(Boolean)
    info = Column(SAUnicode)
    list_name = Column(SAUnicode)
    post_id = Column(Integer)
    preferred_language = Column(SAUnicode)
    subject_prefix = Column(SAUnicode)
    subscription_policy = Column(Enum(SubscriptionPolicy))

    # Attributes related to delivery.
    archive_policy = Column(Enum(ArchivePolicy))
    first_strip_reply_to = Column(Boolean)
    personalize = Column(Enum(Personalization))
    reply_goes_to_list = Column(Enum(ReplyToMunging))
    reply_to_address = Column(SAUnicode)

    # Attributes related to digests.
    digests_enabled = Column(Boolean)
    digest_is_default = Column(Boolean)
    digest_send_periodic = Column(Boolean)
    digest_size_threshold = Column(Float)
    digest_volume_frequency = Column(Enum(DigestFrequency))
    mime_is_default_digest = Column(Boolean)
    next_digest_number = Column(Integer)
    volume = Column(Integer)

    # Attributes related to Autoresponses.
    autorespond_owner = Column(Enum(ResponseAction))
    autorespond_postings = Column(Enum(ResponseAction))
    autorespond_requests = Column(Enum(ResponseAction))
    autoresponse_grace_period = Column(Interval)
    autoresponse_owner_text = Column(SAUnicode)
    autoresponse_postings_text = Column(SAUnicode)
    autoresponse_request_text = Column(SAUnicode)

    # Attributes related to Processing.
    administrivia = Column(Boolean)
    collapse_alternatives = Column(Boolean)
    convert_html_to_plaintext = Column(Boolean)
    filter_action = Column(Enum(FilterAction))
    filter_content = Column(Boolean)
    header_matches = Column(PickleType)
    owner_chain = Column(SAUnicode)
    owner_pipeline = Column(SAUnicode)
    posting_chain = Column(SAUnicode)
    posting_pipeline = Column(SAUnicode)
    respond_to_post_requests = Column(Boolean)

    # Attributes related to Moderation.
    accept_these_nonmembers = Column(PickleType)
    default_member_action = Column(Enum(Action))
    default_nonmember_action = Column(Enum(Action))
    discard_these_nonmembers = Column(PickleType)
    emergency = Column(Boolean)
    forward_auto_discards = Column(Boolean)
    hold_these_nonmembers = Column(PickleType)
    max_days_to_hold = Column(Integer)
    max_message_size = Column(Integer)
    max_num_recipients = Column(Integer)
    newsgroup_moderation = Column(Enum(NewsgroupModeration))
    reject_these_nonmembers = Column(PickleType)

    # Attributes related to Bounces.
    bounce_info_stale_after = Column(Interval)
    bounce_matching_headers = Column(SAUnicode)
    bounce_notify_owner_on_disable = Column(Boolean)
    bounce_notify_owner_on_removal = Column(Boolean)
    bounce_score_threshold = Column(Integer)
    bounce_you_are_disabled_warnings = Column(Integer)
    bounce_you_are_disabled_warnings_interval = Column(Interval)
    forward_unrecognized_bounces_to = Column(
        Enum(UnrecognizedBounceDisposition))
    process_bounces = Column(Boolean)

    # Attributes related to Notifications.
    admin_immed_notify = Column(Boolean)
    admin_notify_mchanges = Column(Boolean)
    goodbye_message_uri = Column(SAUnicode)
    member_moderation_notice = Column(SAUnicode)
    nonmember_rejection_notice = Column(SAUnicode)
    require_explicit_destination = Column(Boolean)
    send_goodbye_message = Column(Boolean)
    send_welcome_message = Column(Boolean)
    welcome_message_uri = Column(SAUnicode)

    # Attributes related to Decorators.
    footer_uri = Column(SAUnicode)
    header_uri = Column(SAUnicode)
    digest_footer_uri = Column(SAUnicode)
    digest_header_uri = Column(SAUnicode)

    # Attributes related to Topics.
    topics = Column(PickleType)
    topics_bodylines_limit = Column(Integer)
    topics_enabled = Column(Boolean)

    # Attributes related to NNTP gateway.
    nntp_prefix_subject_too = Column(Boolean)
    gateway_to_mail = Column(Boolean)
    gateway_to_news = Column(Boolean)
    linked_newsgroup = Column(SAUnicode)

    # Miscellaneous
    obscure_addresses = Column(Boolean)
    scrub_nondigest = Column(Boolean)

    @dbconnection
    def __init__(self, store, name, attrib_dict, list_id=None, domain=None):
        super().__init__()
        self._validate_name(name, list_id, domain)
        self._validate_attributes(attrib_dict)
        with transaction():
            self._name = name
            self.list_id = list_id
            self.domain = domain
            self.is_immutable = False
            for attribute in attrib_dict.keys():
                setattr(self, attribute, attrib_dict[attribute])
            store.add(self)

    @dbconnection
    def _validate_name(self, store, name, list_id, domain):
        stylet = store.query(Stylet).filter(Stylet._name == name,
                                            Stylet.list_id == list_id,
                                            Stylet.domain == domain).first()
        if stylet is not None:
            raise StyletAlreadyExistsError(name)

    def _validate_attributes(self, attrib_dict):
        invalid_attr = set(attrib_dict.keys()).difference(
            set(IStyleable.names()))
        if len(invalid_attr) != 0:
            raise BadStyletSpecificationError(invalid_attr)

    @property
    def name(self):
        """See 'IStylet'."""
        return self._name

    @dbconnection
    def rename(self, store, name):
        """See 'IStylet'."""
        q_stylet = store.query(Stylet).filter(Stylet._name == name,
                                              Stylet.list_id == self.list_id,
                                              Stylet.domain == self.domain)
        if q_stylet.first() is None:
            with transaction():
                self._name = name
        else:
            raise StyletAlreadyExistsError(name)

    @property
    @dbconnection
    def attributes(self, store):
        return {attr: getattr(self, attr) for attr in IStyleable.names()
                if getattr(self, attr) is not None}

    @property
    def viewability(self):
        if self.domain is not None:
            return Viewability.domain_wide
        if self.list_id is not None:
            return Viewability.list_specific
        return Viewability.system_wide

    def __setattr__(self, attribute, value):
        if hasattr(self, '_sa_instance_state'):
            if self.is_immutable:
                raise StyletUpdateError(self.stylet_id)
        super().__setattr__(attribute, value)


def stylet_update_event_listener(session, flush_context):
    for obj in session.dirty:
        if isinstance(obj, Stylet) and session.is_modified(obj):
            stylets_updated.append(obj.stylet_id)


def stylet_after_update_event_listener(session, flush_context):
    global stylets_updated
    for stylet_id in stylets_updated:
        notify(StyletUpdatedEvent(stylet_id))
    stylets_updated = []


listen(Session, 'after_flush', stylet_update_event_listener)
listen(Session, 'after_flush_postexec', stylet_after_update_event_listener)
