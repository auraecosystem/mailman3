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

"""Interface for styleable attributes."""

from mailman import public
from mailman.database.types import Enum
from zope.interface import Attribute, Interface


@public
class Viewability(Enum):
    # Viewable to all the lists.
    system_wide = 0
    # Viewable to all the lists within a specific domain.
    domain_wide = 1
    # Viewable to only a particular list.
    list_specific = 2


@public
class IStyleable(Interface):
    # Attributes related to List identity

    acceptable_aliases = Attribute(
        """Alias names which qualify as explicit to or cc destination names
        for this list. Alternate addresses that are acceptable when
        `require_explicit_destination' is enabled. This option takes a
        list of regular expressions, one per line, which is matched
        against every recipient address in the message. The matching is
        performed with Python's re.match() function, meaning they are
        anchored to the start of the string.""")

    advertised = Attribute(
        """Advertise this mailing list when people ask for an overview of the
        available mailing lists.""")

    allow_list_posts = Attribute(
        """Flag specifying posts to the list are generally allowed. This
        controls the value of the RFC 2369 List-Post header.  This is usually
        set to True, except for announce-only lists.  When False, the List-
        Post is set to NO as per the RFC.""")

    anonymous_list = Attribute(
        """Flag controlling whether messages to this list are anonymized.
        Anonymizing messages is not perfect, however setting this flag removes
        the sender of the message (in the From, Sender, and Reply-To fields)
        and replaces these with the list's posting address.""")

    description = Attribute(
        """A terse phrase identifying this mailing list. This description is
        used when the mailing list is listed with other mailing lists, or in
        headers, and so forth.  It should be as succinct as you can get it,
        while still identifying what the list is.""")

    display_name = Attribute(
        """The short human-readable descriptive name for the mailing list. This
        is used in locations such as the message footers and as the default
        value for the Subject prefix.""")

    include_rfc2369_headers = Attribute(
        """Flag specifying whether to include any RFC 2369 header, including
        the RFC 2919 List-ID header.""")

    subject_prefix = Attribute(
        """The text to insert at the front of the Subject field. When messages
        posted to this mailing list are sent to the list subscribers, the
        Subject header may be rewritten to include an identifying prefix.
        Typically this prefix will appear in square brackets and the default
        value inside the brackets is taken as the list's display name.
        However, any value can be used, including the empty string to prevent
        Subject header rewriting.""")

    subscription_policy = Attribute(
        """The policy for subscribing new members to the list.""")

    # Attributes related to Delivery.

    archive_policy = Attribute(
        """The policy for archiving messages to this mailing list. The value
        is an `ArchivePolicy` enum.  Use this to archive the mailing list
        publicly, privately, or not at all.""")

    first_strip_reply_to = Attribute(
        """Flag controlling whether any existing ``Reply-To`` header should be
        stripped first before adding the list's posting address. If the exist-
        ing header is not stripped first, then, the list's posting address will
        get appended to the original header.""")

    personalize = Attribute(
        """The type of personalization that is applied to postings.""")

    reply_goes_to_list = Attribute(
        """Reply-To: header munging policy.""")

    reply_to_address = Attribute(
        """The address to be used in the ``Reply-To`` header in case of
        Reply-to munging.""")

    # Attributes related to Digests.

    digests_enabled = Attribute(
        """Whether or not digests are enabled for this mailing list.""")

    digest_send_periodic = Attribute(
        """Should a digest be sent by the `mailman send_digest` command even
        when the size threshold hasn't yet been met?""")

    digest_size_threshold = Attribute(
        """The maximum (approximate) size in kilobytes of the digest currently
        being collected.""")

    digest_volume_frequency = Attribute(
        """How often should a new digest volume be started?""")

    next_digest_number = Attribute(
        """A sequence number for a specific digest in a given volume. When the
        digest volume number is bumped, the digest number is reset to 1.""")

    volume = Attribute(
        """A monotonically increasing integer sequentially assigned to each
        new digest volume.  The volume number may be bumped either
        automatically (i.e. on a defined schedule) or manually.  When the
        volume number is bumped, the digest number is always reset to 1.""")

    # Attributes related to Autoresponses.

    autoresponse_grace_period = Attribute(
        """Time period (in days) between automatic responses. When this
        mailing list is set to send an auto-response for messages sent
        to mailing list posts, the mailing list owners, or the `-request`
        address, such reponses will not be sent to the same user more than
        once during the grace period.  Set to zero (or a negative value) for
        no grace period (i.e. auto-respond to every message).""")

    autorespond_owner = Attribute(
        """How should the mailing list automatically respond to messages sent
        to the -owner or -moderator address?

        Options are:
        * No response sent
        * Send a response and discard the original messge
        * Send a response and continue processing the original message
        """)

    autoresponse_owner_text = Attribute(
        """The text sent in an autoresponse to the owner or moderator.""")

    autorespond_postings = Attribute(
        """How should the mailing list automatically respond to messages sent
        to the list's posting address?

        Options are:
        * No response sent
        * Send a response and discard the original messge
        * Send a response and continue processing the original message
        """)

    autoresponse_postings_text = Attribute(
        """The text sent in an autoresponse to the list's posting address.""")

    autorespond_requests = Attribute(
        """How should the mailing list automatically respond to messages sent
        to the list's `-request` address?

        Options are:
        * No response sent
        * Send a response and discard the original messge
        * Send a response and continue processing the original message
        """)

    autoresponse_request_text = Attribute(
        """The text sent in an autoresponse to the list's `-request`
        address.""")

    # Attributes related to Processing.

    administrivia = Attribute(
        """Flag controlling `administrivia` checks. Administrivia tests check
        whether postings to the mailing list are really meant for the -request
        address.  Examples include messages with `help`, `subscribe`,
        `unsubscribe`, and other commands.  When such messages are incorrectly
        posted to the general mailing list, they are just noise, and when this
        flag is set will be intercepted and in general held for moderator
        approval.""")

    collapse_alternatives = Attribute(
        """Flag specifying whether multipart/alternatives should be collapsed.
        After all MIME content filtering is complete, collapsing alternatives
        replaces the outer multipart/alternative parts with the first
        subpart.""")

    convert_html_to_plaintext = Attribute(
        """Flag specifying whether text/html parts should be converted.
        When True, after filtering, if there are any text/html parts left in
        the original message, they are converted to text/plain.""")

    filter_action = Attribute(
        """Action to take when the top-level content-type is filtered.
        The value is a `FilterAction` enum.""")

    filter_content = Attribute(
        """Flag specifying whether to filter a message's content. Filtering
        is performed on MIME type and file name extension.""")

    header_matches = Attribute(
        """A set of header matching regular expression rules. These can be used
        to impose list-specific header filtering with the same semantics as the
        global ``[antispam]`` section, or to have a different action. To follow
        the global antispam action, the header match rule must not specify a
        ``chain`` to jump to.""")

    owner_chain = Attribute(
        """This mailing list's owner moderation chain. When messages are
        posted to the owners of a mailing list, it first goes through a
        moderation chain to determine whether the message will be accepted.
        This attribute names a chain for postings, which must exist.""")

    owner_pipeline = Attribute(
        """This mailing list's owner posting pipeline. Every mailing list
        has a processing pipeline that messages flow through once they've
        been accepted for posting to the owners of a mailing list. This
        attribute names a pipeline for postings, which must exist.""")

    posting_chain = Attribute(
        """This mailing list's posting moderation chain. When messages are
        posted to a mailing list, it first goes through a moderation chain
        to determine whether the message will be accepted. This attribute
        names a chain for postings, which must exist.""")

    posting_pipeline = Attribute(
        """This mailing list's posting pipeline. Every mailing list has a
        processing pipeline that messages flow through once they've been
        accepted for posting to the mailing list. This attribute names a
        pipeline for postings, which must exist.""")

    require_explicit_destination = Attribute(
        """A flag controlling the implicit destination checks for the mailing
        list.""")

    # Attributes related to Moderation.

    default_member_action = Attribute(
        """The default action to take for postings from members. When an
        address is subscribed to the mailing list, this attribute sets the
        initial moderation action (as an `Action`).  When the action is
        `Action.defer` (the default), then normal posting decisions are made.
        When the action is `Action.accept`, the postings are accepted without
        any other checks.""")

    default_nonmember_action = Attribute(
        """The default action to take for postings from nonmembers. When a
        nonmember address posts to the mailing list, this attribute sets the
        initial moderation action (as an `Action`).  When the action is
        `Action.defer` (the default), then normal posting decisions are made.
        When the action is `Action.accept`, the postings are accepted without
        any other checks.""")

    emergency = Attribute(
        """Flag controlling whether messages posted to the list should be help
        for moderator approval. When the emergency flag of a mailing list is
        set to True, all the messages posted to list are held for moderator
        approval. By default, it is set to False. However, if the message
        metadata has a ``moderator_approved`` key set, then even if the mailing
        list has its emergency flag set, the message still goes through to the
        membership.""")

    max_message_size = Attribute(
        """The maximum message size that is allowed to be posted to the list.
        Generally, it is used to prevent huge attachements from getting posted
        to the list. Size is to be specified in terms of KB(1024 bytes). If set
        to zero then no size check is performed.""")

    max_num_recipients = Attribute(
        """The maximum number of explicit recipients allowed to be addressed
        by a message. Setting it to zero means any number of recipients are
        allowed.""")

    newsgroup_moderation = Attribute(
        """The moderation policy for the linked newsgroup, if there is one.""")

    # Attributes related to Bounces.

    bounce_matching_headers = Attribute(
        """A particular regular expression used in Suspicious headers rule
        matching. A message that has headers matching to this rule is put on
        hold.""")

    forward_unrecognized_bounces_to = Attribute(
        """What to do when a bounce contains no recognizable addresses.
        This is an enumeration which specifies what to do with such bounce
        messages.  They can be discarded, forward to the list owner, or
        forwarded to the site owner.""")

    process_bounces = Attribute(
        """Whether or not the mailing list processes bounces.""")

    # Attributes related to Notifications.

    admin_immed_notify = Attribute(
        """Flag controlling immediate notification of requests. List
        moderators normally get daily notices about pending administrative
        requests. This flag controls whether moderators also receive immediate
        notification of such pending requests.""")

    admin_notify_mchanges = Attribute(
        """Flag controlling notification of joins and leaves. List moderators
        can receive notifications for every member that joins or leaves their
        mailing lists.  This flag controls those notifications.""")

    goodbye_message_uri = Attribute(
        """URI for the list's goodbye message.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the goodbye
        message is sent.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """)

    send_goodbye_message = Attribute(
        """Flag indicating whether a goodbye message should be sent.""")

    send_welcome_message = Attribute(
        """Flag indicating whether a welcome message should be sent.""")

    welcome_message_uri = Attribute(
        """URI for the list's welcome message.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the welcome
        message is sent.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """)

    # Attributes related to Decorators.

    digest_header_uri = Attribute(
        """URI for the header decorator on digest messages.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the decorator is
        needed.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $host_name        - the mailing list's host name
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $description      - the mailing list's description
        $info             - additional mailing list's information

        Personalized messages will also have these placeholders available:

        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """
        )

    digest_footer_uri = Attribute(
        """URI for the footer decorator on digest messages.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the decorator is
        needed.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $host_name        - the mailing list's host name
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $description      - the mailing list's description
        $info             - additional mailing list's information

        Personalized messages will also have these placeholders available:

        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """
        )

    header_uri = Attribute(
        """URI for the header decorator on regular delivery messages.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the decorator is
        needed.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $host_name        - the mailing list's host name
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $description      - the mailing list's description
        $info             - additional mailing list's information

        Personalized messages will also have these placeholders available:

        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """
        )

    footer_uri = Attribute(
        """URI for the footer decorator on regular delivery messages.

        This can be any URI supported by `urllib2` with the addition of
        `mailman:` URIs, which reference internal default resources.  This is
        a template which can include the following placeholders:

        $listname - the FQDN list name for this mailing list.
        $language - the language code, usually the list's preferred language.

        The resource will be downloaded and cached whenever the decorator is
        needed.  The resource at this URI can contain the following
        placeholders, which are also filled in through values on the mailing
        list:

        $fqdn_listname    - the FQDN list name for this mailing list.
        $list_name        - the human readable name for the mailing list.
        $host_name        - the mailing list's host name
        $listinfo_uri     - the URI to the list's information page.
        $list_requests    - the address to the list's `-request` address.
        $description      - the mailing list's description
        $info             - additional mailing list's information

        Personalized messages will also have these placeholders available:

        $user_name        - the name of the subscribing user.
        $user_address     - the email address of the subscribing user.
        $user_options_uri - the URI to this member's options page.
        """
        )

    # Attributes related to NNTP gateway.

    gateway_to_news = Attribute(
        """Flag which controls whether the messages should be gatewayed to the
        newsgroup or not.""")

    linked_newsgroup = Attribute(
        """The newsgroup to which the messages get gated via the nntp queue.
        """)

    nntp_prefix_subject_too = Attribute(
        """Flag controlling whether news subject should be prefixed too.""")

    # Attributes related to Topics

    topics = Attribute(
        """Topics are named regular expressions whose name can be any arbitrary
        string. The ``Subject:`` and ``Keywords:`` headers of any message
        posted to list are matched against these reglar expressions and if the
        headers match then a ``X-Topics:`` header is added to the message with
        the topic name and the message metadata gets a ``topichits`` key with a
        list of matching topics names.""")

    topics_bodylines_limit = Attribute(
        """The number of body lines that the tagger can scan for ``Subject:``
        and ``Keywords:`` header like lines. When set to zero, no body lines
        are scanned. When set to a negative number, all body lines will be
        scanned.""")

    topics_enabled = Attribute(
        """Flag controlling whether the topics are enabled or not. If set to
        False then even if topics are defined Mailman would not do any topic
        matching.""")

    # Status: Documentation required/Yet To Be Disscussed
    mime_is_default_digest = Attribute('')
    digest_is_default = Attribute('')
    obscure_addresses = Attribute('')
    respond_to_post_requests = Attribute('')
    gateway_to_mail = Attribute('')
    scrub_nondigest = Attribute('')
    bounce_notify_owner_on_disable = Attribute('')
    bounce_score_threshold = Attribute('')
    bounce_you_are_disabled_warnings_interval = Attribute('')
    bounce_notify_owner_on_removal = Attribute('')
    bounce_you_are_disabled_warnings = Attribute('')
    bounce_info_stale_after = Attribute('')
    post_id = Attribute('')
    encode_ascii_prefixes = Attribute('')
    preferred_language = Attribute('')
    info = Attribute('')
    accept_these_nonmembers = Attribute('')
    reject_these_nonmembers = Attribute('')
    hold_these_nonmembers = Attribute('')
    forward_auto_discards = Attribute('')
    nonmember_rejection_notice = Attribute('')
    member_moderation_notice = Attribute('')
    discard_these_nonmembers = Attribute('')
    max_days_to_hold = Attribute('')
