import pytest


@pytest.fixture(autouse=True)
def enable_plugin_layer(plugin_layer):
    pass