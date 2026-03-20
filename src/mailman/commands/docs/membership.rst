============================
Membership changes via email
============================

Membership changes such as joining and leaving a mailing list, can be effected
via the email interface.  The Mailman email commands ``join``, ``leave``, and
``confirm`` are used.


Joining a mailing list
======================

The mail command ``join`` subscribes an email address to the mailing list.
``subscribe`` is an alias for ``join``.

    >>> from mailman.commands.eml_membership import Join
    >>> from mailman.utilities.string import wrap
    >>> join = Join()
    >>> print(join.name)
    join
    >>> print(wrap(join.description))
    You will be asked to confirm your subscription request and you may be
    issued a provisional password.
    <BLANKLINE>
    By using the 'digest' option, you can specify whether you want digest
    delivery or not.  If not specified, the mailing list's default
    delivery mode will be used.  You can use the 'address' option to
    request subscription of an address other than the sender of the command.

    >>> print(join.argument_description)
    [digest=<no|mime|plain>] [address=user@example.com]


No address to join
------------------

    >>> from mailman.app.lifecycle import create_list
    >>> mlist = create_list('alpha@example.com')
    >>> mlist.send_welcome_message = False

When no address argument is given, the message's From address will be used.
If that's missing though, then an error is returned.
::

    >>> from mailman.runners.command import Results
    >>> results = Results()

    >>> from mailman.email.message import Message
    >>> print(join.process(mlist, Message(), {}, (), results))
    ContinueProcessing.no
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    join: No valid address found to subscribe
    <BLANKLINE>

The ``subscribe`` command is an alias.

    >>> from mailman.commands.eml_membership import Subscribe
    >>> subscribe = Subscribe()
    >>> print(subscribe.name)
    subscribe
    >>> results = Results()
    >>> print(subscribe.process(mlist, Message(), {}, (), results))
    ContinueProcessing.no
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    subscribe: No valid address found to subscribe
    <BLANKLINE>


Joining the sender
------------------

When the message has a ``From`` field, that address will be subscribed.

    >>> from mailman.testing.helpers import (specialized_message_from_string
    ...   as message_from_string)
    >>> msg = message_from_string("""\
    ... From: Anne Person <anne@example.com>
    ...
    ... """)
    >>> results = Results()
    >>> print(join.process(mlist, msg, {}, (), results))
    ContinueProcessing.yes
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmation email sent to Anne Person <anne@example.com>
    <BLANKLINE>

Anne is not yet a member of the mailing list because she must confirm her
subscription request first.

    >>> print(mlist.members.get_member('anne@example.com'))
    None

Mailman has sent her the confirmation message.

    >>> from mailman.testing.helpers import get_queue_messages
    >>> items = get_queue_messages('virgin')
    >>> len(items)
    1
    >>> print(items[0].msg.as_string())
    MIME-Version: 1.0
    ...
    Subject: Your confirmation ...
    From: alpha-confirm+...@example.com
    To: anne@example.com
    ...
    <BLANKLINE>
    Email Address Registration Confirmation
    <BLANKLINE>
    Hello, this is the GNU Mailman server at example.com.
    <BLANKLINE>
    We have received a registration request for the email address
    <BLANKLINE>
        anne@example.com
    <BLANKLINE>
    Before you can start using GNU Mailman at this site, you must first confirm
    that this is your email address.  You can do this by replying to this me...
    <BLANKLINE>
    Or you should include the following line -- and only the following
    line -- in a message to alpha-request@example.com:
    <BLANKLINE>
        confirm ...
    <BLANKLINE>
    Note that simply sending a `reply' to this message should work from
    most mail readers.
    <BLANKLINE>
    If you do not wish to register this email address, simply disregard this
    message.  If you think you are being maliciously subscribed to the list, or
    have any other questions, you may contact
    <BLANKLINE>
        alpha-owner@example.com
    <BLANKLINE>

Anne confirms her registration.
::

    >>> import re
    >>> def extract_token(message):
    ...     return re.sub(r'^.*\+([^+@]*)@.*$', r'\1', 
    ...                   str(message['from']))
    >>> token = extract_token(items[0].msg)

    >>> from mailman.commands.eml_confirm import Confirm
    >>> confirm = Confirm()
    >>> msg = message_from_string("""\
    ... To: alpha-confirm+{token}@example.com
    ... From: anne@example.com
    ... Subject: Re: confirm {token}
    ...
    ... """.format(token=token))

    >>> results = Results()
    >>> print(confirm.process(mlist, msg, {}, (token,), results))
    ContinueProcessing.no
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmed
    <BLANKLINE>

Anne is now a member of the mailing list.

    >>> mlist.members.get_member('anne@example.com')
    <Member: Anne Person <anne@example.com>
             on alpha@example.com as MemberRole.member>


Joining a second list
---------------------

    >>> mlist_2 = create_list('baker@example.com')
    >>> msg = message_from_string("""\
    ... From: Anne Person <anne@example.com>
    ...
    ... """)
    >>> print(join.process(mlist_2, msg, {}, (), Results()))
    ContinueProcessing.yes

Anne is not a member of the mailing list.

    >>> print(mlist_2.members.get_member('anne@example.com'))
    None

One Anne confirms this subscription, she becomes a member of the mailing
list.
::

    >>> items = get_queue_messages('virgin')
    >>> len(items)
    1
    >>> token = extract_token(items[0].msg)
    >>> msg = message_from_string("""\
    ... To: baker-confirm+{token}@example.com
    ... From: anne@example.com
    ... Subject: Re: confirm {token}
    ...
    ... """.format(token=token))

    >>> results = Results()
    >>> print(confirm.process(mlist_2, msg, {}, (token,), results))
    ContinueProcessing.no
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmed
    <BLANKLINE>

    >>> print(mlist_2.members.get_member('anne@example.com'))
    <Member: Anne Person <anne@example.com>
             on baker@example.com as MemberRole.member>


Leaving a mailing list
======================

The mail command ``leave`` unsubscribes an email address from the mailing
list.  ``unsubscribe`` is an alias for ``leave``.

    >>> from mailman.commands.eml_membership import Leave
    >>> leave = Leave()
    >>> print(leave.name)
    leave
    >>> print(leave.description)
    Leave this mailing list.
    <BLANKLINE>
    You can use the 'address' option to request unsubscription
    of an address other than the sender of the command. 
    You may be asked to confirm your request.

If an invalid argument is provided to the leave command, an error occurs.
::

    >>> temp_results = Results()
    >>> print(leave.process(mlist, msg, {}, ('badarg',), temp_results))
    ContinueProcessing.no
    >>> print(temp_results)
    The results of your email command are provided below.
    <BLANKLINE>
    leave bad argument: badarg
    <BLANKLINE>

If no address is provided and the message lacks a sender, an error also occurs.
::

    >>> temp_results = Results()
    >>> print(leave.process(mlist, Message(), {}, (), temp_results))
    ContinueProcessing.no
    >>> print(temp_results)
    The results of your email command are provided below.
    <BLANKLINE>
    leave: No valid email address found to unsubscribe
    <BLANKLINE>

Anne is a member of the ``baker@example.com`` mailing list, when she decides
to leave it.  Because the mailing list allows for *open* unsubscriptions
(i.e. no confirmation is needed), when she sends a message to the ``-leave``
address for the list, she is immediately removed.

    >>> from mailman.interfaces.mailinglist import SubscriptionPolicy
    >>> mlist_2.unsubscription_policy = SubscriptionPolicy.open
    >>> mlist.unsubscription_policy = SubscriptionPolicy.open
    >>> results = Results()
    >>> print(leave.process(mlist_2, msg, {}, (), results))
    ContinueProcessing.yes
    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Anne Person <anne@example.com> left baker@example.com
    <BLANKLINE>

Anne is no longer a member of the mailing list.

    >>> print(mlist_2.members.get_member('anne@example.com'))
    None

Anne does not need to leave a mailing list with the same email address she's
subscribe with.  Any of her registered, linked, and validated email addresses
will do.
::

    >>> from mailman.interfaces.usermanager import IUserManager
    >>> from zope.component import getUtility
    >>> anne = getUtility(IUserManager).get_user('anne@example.com')
    >>> address = anne.register('anne.person@example.org')

    >>> results = Results()
    >>> print(mlist.members.get_member('anne@example.com'))
    <Member: Anne Person <anne@example.com>
             on alpha@example.com as MemberRole.member>

    >>> msg = message_from_string("""\
    ... To: alpha-leave@example.com
    ... From: anne.person@example.org
    ...
    ... """)

Since Anne's alternative address has not yet been verified, it can't be used
to unsubscribe Anne from the alpha mailing list.
::

    >>> print(leave.process(mlist, msg, {}, (), results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Invalid or unverified email address: anne.person@example.org
    <BLANKLINE>

    >>> print(mlist.members.get_member('anne@example.com'))
    <Member: Anne Person <anne@example.com>
             on alpha@example.com as MemberRole.member>

Once Anne has verified her alternative address though, it can be used to
unsubscribe her from the list.
::

    >>> from mailman.utilities.datetime import now
    >>> address.verified_on = now()

    >>> results = Results()
    >>> print(leave.process(mlist, msg, {}, (), results))
    ContinueProcessing.yes

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Anne Person <anne.person@example.org> left alpha@example.com
    <BLANKLINE>

    >>> print(mlist.members.get_member('anne@example.com'))
    None


Confirmations
=============

Bart wants to join the alpha list, so he sends his subscription request.
::

    >>> msg = message_from_string("""\
    ... From: Bart Person <bart@example.com>
    ...
    ... """)

    >>> print(join.process(mlist, msg, {}, (), Results()))
    ContinueProcessing.yes

There are two messages in the virgin queue, one of which is the confirmation
message.

    >>> for item in get_queue_messages('virgin'):
    ...     if str(item.msg['subject']).startswith('Your confirmation is '):
    ...         break
    ... else:
    ...     raise AssertionError('No confirmation message')
    >>> token = extract_token(item.msg)

Bart replies to the original message, specifically keeping the Subject header
intact except for any prefix.  Mailman matches the token and confirms Bart as
a user of the system.
::

    >>> msg = message_from_string("""\
    ... From: Bart Person <bart@example.com>
    ... To: alpha-confirm+{token}@example.com
    ... Subject: Re: confirm {token}
    ...
    ... """.format(token=token))

    >>> results = Results()
    >>> print(confirm.process(mlist, msg, {}, (token,), results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmed
    <BLANKLINE>

Now Bart is now a member of the mailing list.

    >>> print(mlist.members.get_member('bart@example.com'))
    <Member: Bart Person <bart@example.com>
             on alpha@example.com as MemberRole.member>

Users can also unsubscribe an address that contains an equals sign (like VERP addresses), ensuring the parser splits the argument correctly.
::

    >>> msg = message_from_string("""\
    ... From: bart@example.com
    ... To: alpha-leave@example.com
    ... Subject: leave address=localpart=adomain.net@bdomain.com
    ...
    ... """)
    >>> results = Results()
    >>> print(leave.process(mlist, msg, {}, 
    ...                     ('address=localpart=adomain.net@bdomain.com',), 
    ...                     results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    No registered user for email address: localpart=adomain.net@bdomain.com
    <BLANKLINE>

Similarly, users can unsubscribe using exceptionally long plus-addresses.
::

    >>> msg = message_from_string("""\
    ... From: bart@example.com
    ... To: alpha-leave@example.com
    ... Subject: leave address=localpart+0123456789abcdef0123456789abcdef01234567@domain.com
    ...
    ... """)
    >>> results = Results()
    >>> print(leave.process(mlist, msg, {}, 
    ...                     ('address=localpart+0123456789abcdef0123456789abcdef01234567@domain.com',), 
    ...                     results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    No registered user for email address: localpart+0123456789abcdef0123456789abcdef01234567@domain.com
    <BLANKLINE>

Unsubscribing a different address
=================================

Bart can specify a different email address to unsubscribe by passing the
``address=`` argument. This is particularly useful for users managing
plus-addressing or forwarded accounts.
::

    >>> msg = message_from_string("""\
    ... From: bart@example.com
    ... To: alpha-leave@example.com
    ... Subject: leave address=different-target@example.com
    ...
    ... """)

    >>> results = Results()
    >>> print(leave.process(mlist, msg, {}, 
    ...                     ('address=different-target@example.com',), 
    ...                     results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    No registered user for email address: different-target@example.com
    <BLANKLINE>

Once Bart registers and verifies this alternative address, he can use the
``address=`` argument to unsubscribe it, even while emailing from his
primary account. First, let's link, verify, and subscribe that address.
::

    >>> bart = getUtility(IUserManager).get_user('bart@example.com')
    >>> alt_address = bart.register('different-target@example.com')
    >>> alt_address.verified_on = now()
    >>> _ = mlist.subscribe(alt_address)

Now Bart sends the exact same leave command as before.
::

    >>> results = Results()
    >>> print(leave.process(mlist, msg, {}, 
    ...                     ('address=different-target@example.com',), 
    ...                     results))
    ContinueProcessing.yes

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Bart Person <different-target@example.com> left alpha@example.com
    <BLANKLINE>

The alternative address has been successfully removed from the mailing list, 
while his primary address remains untouched.
::

    >>> print(mlist.members.get_member('different-target@example.com'))
    None
    >>> print(mlist.members.get_member('bart@example.com'))
    <Member: Bart Person <bart@example.com>
             on alpha@example.com as MemberRole.member>

Joining a different address
===========================

Similar to leaving, a user can request to subscribe a different email
address using the ``address=`` argument. To prevent malicious subscriptions,
Mailman will send the confirmation email to the target address, not
the sender.

Bart wants to invite his friend Lisa to the list.
::

    >>> msg = message_from_string("""\
    ... From: bart@example.com
    ... To: alpha-join@example.com
    ... Subject: join address=crispin@example.com
    ...
    ... """)

    >>> results = Results()
    >>> print(join.process(mlist, msg, {}, 
    ...                    ('address=crispin@example.com',), 
    ...                    results))
    ContinueProcessing.yes

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmation email sent to crispin@example.com
    <BLANKLINE>

Crispin is not a member yet, as he needs to confirm the request himself.
::

    >>> print(mlist.members.get_member('crispin@example.com'))
    None

We can verify that the confirmation message was generated and addressed 
directly to Crispin.
::

    >>> items = get_queue_messages('virgin')
    >>> len(items)
    2
    >>> print(items[1].msg['to'])
    crispin@example.com

Crispin receives the email, extracts the token, and replies to confirm his
new subscription.
::

    >>> token = extract_token(items[1].msg)
    >>> msg = message_from_string("""\
    ... From: crispin@example.com
    ... To: alpha-confirm+{token}@example.com
    ... Subject: Re: confirm {token}
    ...
    ... """.format(token=token))

    >>> results = Results()
    >>> print(confirm.process(mlist, msg, {}, (token,), results))
    ContinueProcessing.no

    >>> print(results)
    The results of your email command are provided below.
    <BLANKLINE>
    Confirmed
    <BLANKLINE>

Now Crispin is a fully subscribed member of the mailing list.
::

    >>> print(mlist.members.get_member('crispin@example.com'))
    <Member: crispin@example.com on alpha@example.com as MemberRole.member>