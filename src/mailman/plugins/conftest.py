"""REST layer for plugins."""

import os
import pytest

from contextlib import ExitStack
from importlib_resources import path
from mailman.testing.helpers import (
    hackenv,
    TestableMaster,
    wait_for_webservice,
)


@pytest.fixture()
def plugin_layer(smtp_layer):
    resources = ExitStack()
    plugin_dir = str(resources.enter_context(
        path('mailman.plugins', '__init__.py')))
    plugin_path = os.path.join(os.path.dirname(plugin_dir), 'testing')
    config_file = str(resources.enter_context(
        path('mailman.plugins.testing', 'rest.cfg')))
    resources.enter_context(
        hackenv('MAILMAN_CONFIG_FILE', config_file))
    resources.enter_context(
        hackenv('PYTHONPATH', plugin_path))
    server = TestableMaster(wait_for_webservice)
    server.start('rest')
    resources.callback(server.stop)
    yield server
    resources.close()