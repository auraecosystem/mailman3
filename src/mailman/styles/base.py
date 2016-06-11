# Copyright (C) 2012-2016 by the Free Software Foundation, Inc.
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

"""Attribute dictionaries for default stylets.

Building blocks for styles. Use these stylets to compose higher level styles
as well as our two default styles.
"""


from datetime import timedelta
from mailman import public
from mailman.interfaces.action import Action, FilterAction
from mailman.interfaces.archiver import ArchivePolicy
from mailman.interfaces.autorespond import ResponseAction
from mailman.interfaces.bounce import UnrecognizedBounceDisposition
from mailman.interfaces.digests import DigestFrequency
from mailman.interfaces.mailinglist import (
    Personalization, ReplyToMunging, SubscriptionPolicy)
from mailman.interfaces.nntp import NewsgroupModeration


@public
class AttributeDictionaries:
    """For stylet controlling basic identify."""
    Identity = {'display_name': None,
                'include_rfc2369_headers': True,
                'volume': 1,
                'post_id': 1,
                'description': '',
                'info': '',
                'preferred_language': 'en',
                'subject_prefix': None,
                'encode_ascii_prefixes': False}

    """For stylet controlling basic operational attributes."""
    BasicOperation = {'emergency': False,
                      'personalize': Personalization.none,
                      'default_member_action': Action.defer,
                      'default_nonmember_action': Action.hold,
                      'subscription_policy': SubscriptionPolicy.confirm,
                      'admin_immed_notify': True,
                      'admin_notify_mchanges': False,
                      'respond_to_post_requests': True,
                      'obscure_addresses': True,
                      'collapse_alternatives': True,
                      'convert_html_to_plaintext': False,
                      'filter_action': FilterAction.discard,
                      'filter_content': False,
                      'digests_enabled': True,
                      'digest_is_default': False,
                      'mime_is_default_digest': False,
                      'digest_size_threshold': 30,
                      'digest_send_periodic': True,
                      'digest_header_uri': None,
                      'digest_footer_uri':
                      'mailman:///$listname/$language/footer-generic.txt',
                      'digest_volume_frequency': DigestFrequency.monthly,
                      'next_digest_number': 1,
                      'linked_newsgroup': '',
                      'gateway_to_news': False,
                      'gateway_to_mail': False,
                      'nntp_prefix_subject_too': True,
                      'newsgroup_moderation': NewsgroupModeration.none,
                      'topics': [],
                      'topics_enabled': False,
                      'topics_bodylines_limit': 5,
                      'header_uri': None,
                      'footer_uri':
                      'mailman:///$listname/$language/footer-generic.txt',
                      'scrub_nondigest': False}

    """For stylet controlling settings for basic bounce processing."""
    Bounces = {'forward_unrecognized_bounces_to':
               UnrecognizedBounceDisposition.administrators,
               'process_bounces': True,
               'bounce_score_threshold': 5.0,
               'bounce_info_stale_after': timedelta(days=7),
               'bounce_you_are_disabled_warnings': 3,
               'bounce_you_are_disabled_warnings_interval': timedelta(days=7),
               'bounce_notify_owner_on_disable': True,
               'bounce_notify_owner_on_removal': True,
               'autorespond_owner': ResponseAction.none,
               'autoresponse_owner_text': '',
               'autorespond_postings': ResponseAction.none,
               'autoresponse_postings_text': '',
               'autorespond_requests': ResponseAction.none,
               'autoresponse_request_text': '',
               'autoresponse_grace_period': timedelta(days=90),
               'posting_chain': 'default-posting-chain',
               'posting_pipeline': 'default-posting-pipeline',
               'owner_chain': 'default-owner-chain',
               'owner_pipeline': 'default-owner-pipeline'}

    """For stylet controlling settings for public mailing lists."""
    Public = {'advertised': True,
              'reply_goes_to_list': ReplyToMunging.no_munging,
              'reply_to_address': '',
              'first_strip_reply_to': False,
              'archive_policy': ArchivePolicy.public}

    """For stylet controlling settings for announce-only lists."""
    Announcement = {'allow_list_posts': False,
                    'send_welcome_message': True,
                    'send_goodbye_message': True,
                    'anonymous_list': False,
                    'welcome_message_uri': 'mailman:///welcome.txt',
                    'goodbye_message_uri': ''}

    """For stylet controlling settings for standard discussion lists."""
    Discussion = {'allow_list_posts': True,
                  'send_welcome_message': True,
                  'send_goodbye_message': True,
                  'anonymous_list': False,
                  'welcome_message_uri': 'mailman:///welcome.txt',
                  'goodbye_message_uri': ''}

    """For stylet controlling settings for basic moderation."""
    Moderation = {'max_num_recipients': 10,
                  'max_message_size': 40,
                  'require_explicit_destination': True,
                  'bounce_matching_headers':
                  """# Lines that *start* with a '#' are comments.
                  to: friend@public.com
                  message-id: relay.comanche.denmark.eu
                  from: list@listme.com
                  from: .*@uplinkpro.com""",
                  'header_matches': [],
                  'administrivia': True,
                  'member_moderation_notice': '',
                  'accept_these_nonmembers': [],
                  'hold_these_nonmembers': [],
                  'reject_these_nonmembers': [],
                  'discard_these_nonmembers': [],
                  'forward_auto_discards': True,
                  'nonmember_rejection_notice': '',
                  'max_days_to_hold': 0}
