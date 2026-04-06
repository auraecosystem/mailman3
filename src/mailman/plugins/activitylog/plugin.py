"""Plugin entry point for compact activity logging."""

from mailman.interfaces.plugin import IPlugin
from mailman.plugins.activitylog import hooks
from public import public
from zope.interface import implementer


@public
@implementer(IPlugin)
class ActivityLogPlugin:
    def pre_hook(self):
        pass

    def post_hook(self):
        hooks.install(getattr(self, 'name', 'activitylog'))

    @property
    def resource(self):
        return None
