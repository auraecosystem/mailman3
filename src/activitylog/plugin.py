"""Plugin entry point exposed as a top-level package."""

from mailman.plugins.activitylog.plugin import ActivityLogPlugin


__all__ = ['ActivityLogPlugin']
