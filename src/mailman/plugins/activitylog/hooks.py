"""Runtime hooks for compact activity logging."""

import functools

from contextlib import contextmanager
from contextvars import ContextVar
from mailman.config import config
from mailman.interfaces.member import (
    AlreadySubscribedError,
    MemberRole,
    SubscriptionEvent,
    SubscriptionMode,
    UnsubscriptionEvent,
)
from mailman.interfaces.messages import IMessageStore
from mailman.model.bounce import BounceEvent
from mailman.plugins.activitylog.writer import write_entry
from sqlalchemy import desc
from zope import event
from zope.component import getUtility


_installed = False
_plugin_name = 'activitylog'
_activity = ContextVar('activitylog_action', default=None)


def install(plugin_name='activitylog'):
    global _installed, _plugin_name
    _plugin_name = plugin_name
    if _installed:
        return
    event.subscribers.append(_handle_subscription_event)
    event.subscribers.append(_handle_unsubscription_event)
    _patch_add_member_wrappers()
    _patch_delete_member_wrappers()
    _patch_subscription_workflows()
    _patch_rest_member_delete()
    _patch_subscription_services()
    _patch_delivery()
    _patch_member_address()
    _patch_user_preferred_address()
    _installed = True


@contextmanager
def _activity_action(action, override=False, **details):
    current = _activity.get()
    if current is not None and not override:
        yield current
        return
    token = _activity.set(dict(action=action, details=details))
    try:
        yield _activity.get()
    finally:
        _activity.reset(token)


def _handle_subscription_event(evt):
    if not isinstance(evt, SubscriptionEvent):
        return
    if evt.member.role is not MemberRole.member:
        return
    current = _activity.get() or {}
    action = current.get('action', 'SUBSCRIBE')
    if action == 'ADD':
        write_entry(
            _plugin_name, evt.mlist, 'ADD', evt.member.address.email,
            evt.member.display_name)
        return
    write_entry(_plugin_name, evt.mlist, 'SUBSCRIBE', evt.member.address.email)


def _handle_unsubscription_event(evt):
    if not isinstance(evt, UnsubscriptionEvent):
        return
    if evt.member.role is not MemberRole.member:
        return
    current = _activity.get() or {}
    action = current.get('action', 'SIGNOFF')
    details = current.get('details', {})
    if action == 'AUTODEL':
        write_entry(
            _plugin_name, evt.mlist, 'AUTODEL', evt.member.address.email,
            details.get('reason'))
        return
    if action == 'DELETE':
        write_entry(_plugin_name, evt.mlist, 'DELETE', evt.member.address.email)
        return
    write_entry(_plugin_name, evt.mlist, 'SIGNOFF', evt.member.address.email)


def _patch_add_member_wrappers():
    from mailman.app import membership as app_membership
    from mailman.commands import cli_admins
    from mailman.rest import members as rest_members

    def wrapper(original):
        @functools.wraps(original)
        def wrapped(mlist, record, role=MemberRole.member):
            if role is not MemberRole.member:
                return original(mlist, record, role)
            try:
                with _activity_action('ADD'):
                    return original(mlist, record, role)
            except AlreadySubscribedError:
                write_entry(
                    _plugin_name, mlist, 'READD', record.email,
                    record.display_name)
                raise
        return wrapped

    _patch_function(app_membership, 'add_member', wrapper)
    _patch_function(cli_admins, 'add_member', wrapper)
    _patch_function(rest_members, 'add_member', wrapper)


def _patch_delete_member_wrappers():
    from mailman.app import membership as app_membership
    from mailman.app import moderator
    from mailman.app import subscriptions as app_subscriptions
    from mailman.commands import cli_delmembers, cli_syncmembers
    from mailman.model import bounce as bounce_model
    from mailman.model import subscriptions as model_subscriptions

    def delete_wrapper(original):
        @functools.wraps(original)
        def wrapped(mlist, email, admin_notif=None, userack=None):
            with _activity_action('DELETE'):
                return original(mlist, email, admin_notif, userack)
        return wrapped

    def autodel_wrapper(original):
        @functools.wraps(original)
        def wrapped(mlist, email, admin_notif=None, userack=None):
            with _activity_action(
                    'AUTODEL',
                    override=True,
                    reason=_latest_bounce_reason(mlist.list_id, email)):
                return original(mlist, email, admin_notif, userack)
        return wrapped

    _patch_function(app_membership, 'delete_member', delete_wrapper)
    _patch_function(moderator, 'delete_member', delete_wrapper)
    _patch_function(app_subscriptions, 'delete_member', delete_wrapper)
    _patch_function(cli_delmembers, 'delete_member', delete_wrapper)
    _patch_function(cli_syncmembers, 'delete_member', delete_wrapper)
    _patch_function(model_subscriptions, 'delete_member', delete_wrapper)
    _patch_function(bounce_model, 'delete_member', autodel_wrapper)


def _patch_subscription_workflows():
    from mailman.app.subscriptions import SubscriptionWorkflow

    def subscribe_wrapper(original):
        @functools.wraps(original)
        def wrapped(self, *args, **kws):
            action = (
                'ADD'
                if self.pre_verified and self.pre_confirmed and self.pre_approved
                else 'SUBSCRIBE'
            )
            with _activity_action(action):
                return original(self, *args, **kws)
        return wrapped

    def sanity_wrapper(original):
        @functools.wraps(original)
        def wrapped(self, *args, **kws):
            try:
                return original(self, *args, **kws)
            except AlreadySubscribedError:
                display_name = getattr(self.subscriber, 'display_name', '')
                write_entry(
                    _plugin_name, self.mlist, 'READD',
                    self.address.email, display_name)
                raise
        return wrapped

    _patch_callable(SubscriptionWorkflow, '_step_do_subscription',
                    subscribe_wrapper)
    _patch_callable(SubscriptionWorkflow, '_step_sanity_checks', sanity_wrapper)


def _patch_rest_member_delete():
    from mailman.rest.members import AMember

    def wrapper(original):
        @functools.wraps(original)
        def wrapped(self, request, response):
            if (self._member is not None and
                    self._member.role is MemberRole.member):
                with _activity_action('DELETE', override=True):
                    return original(self, request, response)
            return original(self, request, response)
        return wrapped

    _patch_callable(AMember, 'on_delete', wrapper)


def _patch_subscription_services():
    from mailman.model.subscriptions import SubscriptionService

    def leave_wrapper(original):
        @functools.wraps(original)
        def wrapped(self, list_id, email):
            with _activity_action('SIGNOFF', override=True):
                return original(self, list_id, email)
        return wrapped

    def unsubscribe_members_wrapper(original):
        @functools.wraps(original)
        def wrapped(self, *args, **kws):
            with _activity_action('DELETE', override=True):
                return original(self, *args, **kws)
        return wrapped

    _patch_callable(SubscriptionService, 'leave', leave_wrapper)
    _patch_callable(
        SubscriptionService, 'unsubscribe_members', unsubscribe_members_wrapper)


def _patch_delivery():
    from mailman.mta import deliver as delivery

    def wrapper(original):
        @functools.wraps(original)
        def wrapped(mlist, msg, msgdata):
            result = original(mlist, msg, msgdata)
            if msgdata.get('to_list', False):
                sender = (
                    msgdata.get('original_sender') or
                    msgdata.get('original-sender') or
                    msg.sender)
                subject = (
                    msgdata.get('original_subject') or
                    msg.get('subject') or
                    '(no subject)')
                write_entry(_plugin_name, mlist, 'POST', sender, subject)
            return result
        return wrapped

    _patch_function(delivery, 'deliver', wrapper)


def _patch_member_address():
    from mailman.model.member import Member

    prop = Member.address
    if getattr(prop.fset, '__activitylog_wrapped__', False):
        return

    @functools.wraps(prop.fset)
    def setter(self, new_address):
        old_email = self.address.email
        result = prop.fset(self, new_address)
        if (self.role is MemberRole.member and
                old_email != new_address.email):
            write_entry(
                _plugin_name, self.mailing_list, 'CHANGE',
                old_email, new_address.email)
        return result

    setter.__activitylog_wrapped__ = True
    Member.address = property(prop.fget, setter, prop.fdel, prop.__doc__)


def _patch_user_preferred_address():
    from mailman.model.user import User

    prop = User.preferred_address
    if getattr(prop.fset, '__activitylog_wrapped__', False):
        return

    @functools.wraps(prop.fset)
    def setter(self, address):
        old_address = self.preferred_address
        result = prop.fset(self, address)
        if old_address is None or old_address.email == address.email:
            return result
        for member in self.memberships.members:
            if (member.role is MemberRole.member and
                    member.subscription_mode is SubscriptionMode.as_user):
                write_entry(
                    _plugin_name, member.mailing_list, 'CHANGE',
                    old_address.email, address.email)
        return result

    setter.__activitylog_wrapped__ = True
    User.preferred_address = property(prop.fget, setter, prop.fdel, prop.__doc__)


def _patch_function(module, name, factory):
    current = getattr(module, name)
    if getattr(current, '__activitylog_wrapped__', False):
        return
    wrapped = factory(current)
    wrapped.__activitylog_wrapped__ = True
    setattr(module, name, wrapped)


def _patch_callable(obj, name, factory):
    current = getattr(obj, name)
    if getattr(current, '__activitylog_wrapped__', False):
        return
    wrapped = factory(current)
    wrapped.__activitylog_wrapped__ = True
    setattr(obj, name, wrapped)


def _latest_bounce_reason(list_id, email):
    store = config.db.store
    bounce_event = (
        store.query(BounceEvent)
        .filter_by(list_id=list_id, email=email)
        .order_by(desc(BounceEvent.timestamp), desc(BounceEvent.id))
        .first()
    )
    if bounce_event is None:
        return ''
    msg = getUtility(IMessageStore).get_message_by_id(bounce_event.message_id)
    if msg is None:
        return ''
    body = msg.as_string().partition('\n\n')[2]
    return ' '.join(body.split())
