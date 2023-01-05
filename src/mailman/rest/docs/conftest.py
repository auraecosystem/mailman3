import pytest


@pytest.fixture(autouse=True, scope='function')
def rest_setup(rest_layer):
    pass
