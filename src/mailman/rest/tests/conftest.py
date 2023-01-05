import pytest

from mailman.testing.helpers import reset_the_world


@pytest.fixture(autouse=True, scope='function')
def rest_setup(rest_layer):
    yield
    reset_the_world()
