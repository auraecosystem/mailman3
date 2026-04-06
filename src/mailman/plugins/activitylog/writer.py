"""Write compact activity log entries."""

import os

from mailman.plugins.activitylog.config import get_settings
from mailman.utilities.datetime import now
from mailman.utilities.filesystem import makedirs


def write_entry(plugin_name, mlist, action, *fields, when=None):
    settings = get_settings(plugin_name)
    if not settings.is_enabled_for(mlist):
        return
    timestamp = now() if when is None else when
    directory = settings.directory_for(mlist)
    path = os.path.join(directory, settings.filename_for(mlist, timestamp))
    makedirs(directory)
    new_file = not os.path.exists(path)
    stamp = timestamp.strftime('%Y%m%d%H%M%S')
    lines = []
    if new_file:
        lines.append(f'{stamp} SUBCOUNT {_subscriber_count(mlist)}')
    payload = ' '.join(
        part for part in (_normalize(field) for field in fields)
        if len(part) > 0)
    lines.append(
        f'{stamp} {action}' if len(payload) == 0
        else f'{stamp} {action} {payload}')
    with open(path, 'a', encoding='utf-8') as fp:
        for line in lines:
            fp.write(line)
            fp.write('\n')


def _normalize(value):
    if value is None:
        return ''
    return ' '.join(str(value).split())


def _subscriber_count(mlist):
    return sum(1 for _member in mlist.regular_members.members)
