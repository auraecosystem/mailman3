"""Configuration helpers for the compact activity log plugin."""

import os

from configparser import Error as ConfigError
from lazr.config import as_boolean
from mailman.config import config
from mailman.config.config import external_configuration


DEFAULT_PLUGIN_NAME = 'activitylog'
DEFAULT_SECTION = 'activitylog'
DEFAULT_ROTATION = 'yearly'


class ActivityLogSettings:
    def __init__(self, *, active=False, path=None, rotation=DEFAULT_ROTATION,
                 use_domain_dirs=True, default_enabled=True,
                 include_lists=None, exclude_lists=None):
        self.active = active
        self.path = path or os.path.join(config.LOG_DIR, DEFAULT_PLUGIN_NAME)
        self.rotation = rotation
        self.use_domain_dirs = use_domain_dirs
        self.default_enabled = default_enabled
        self.include_lists = include_lists or set()
        self.exclude_lists = exclude_lists or set()

    def is_enabled_for(self, mlist):
        if not self.active:
            return False
        identifiers = {
            mlist.fqdn_listname,
            mlist.list_id,
            mlist.list_name,
        }
        if identifiers & self.exclude_lists:
            return False
        if self.include_lists:
            return bool(identifiers & self.include_lists)
        return self.default_enabled

    def directory_for(self, mlist):
        if self.use_domain_dirs:
            return os.path.join(self.path, _safe_component(mlist.mail_host))
        return self.path

    def filename_for(self, mlist, when):
        suffix = str(when.year)
        if self.rotation == 'monthly':
            suffix = f'{suffix}-{when.month:02d}'
        base = _safe_component(mlist.list_name)
        if self.use_domain_dirs:
            return f'{base}.changelog-{suffix}'
        host = _safe_component(mlist.mail_host)
        return f'{base}.{host}.changelog-{suffix}'


def get_settings(plugin_name=DEFAULT_PLUGIN_NAME):
    plugin_config = _get_plugin_config(plugin_name)
    if plugin_config is None:
        return ActivityLogSettings()
    settings = ActivityLogSettings(active=True)
    external_path = plugin_config['configuration'].strip()
    if not external_path:
        return settings
    try:
        parser = external_configuration(external_path)
    except (ConfigError, OSError):
        return settings
    if not parser.has_section(DEFAULT_SECTION):
        return settings
    section = parser[DEFAULT_SECTION]
    path = section.get('path', fallback=settings.path).strip()
    rotation = section.get('rotation', fallback=settings.rotation).strip()
    if rotation not in ('yearly', 'monthly'):
        rotation = DEFAULT_ROTATION
    return ActivityLogSettings(
        active=True,
        path=path or settings.path,
        rotation=rotation,
        use_domain_dirs=_get_bool(
            section, 'use_domain_dirs', settings.use_domain_dirs),
        default_enabled=_get_bool(
            section, 'default_enabled', settings.default_enabled),
        include_lists=_split_items(section.get('lists', fallback='')),
        exclude_lists=_split_items(section.get('exclude_lists', fallback='')),
    )


def _get_plugin_config(plugin_name):
    for name, plugin_config in config.plugin_configs:
        if name == plugin_name:
            return plugin_config
    return None


def _get_bool(section, name, default):
    raw_value = section.get(name, fallback=None)
    if raw_value is None:
        return default
    try:
        return as_boolean(raw_value)
    except ValueError:
        return default


def _split_items(raw_value):
    items = set()
    for line in raw_value.replace(',', '\n').splitlines():
        item = line.strip()
        if item:
            items.add(item)
    return items


def _safe_component(value):
    return value.replace(os.sep, '_').replace('\0', '_')
