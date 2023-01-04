import os
import ssl
import pytest
import shutil
import logging
import tempfile

from contextlib import ExitStack
from importlib_resources import files, path, read_text
from mailman.app.lifecycle import create_list
from mailman.config import config
from mailman.core import initialize
from mailman.core.initialize import INHIBIT_CONFIG_FILE
from mailman.core.logging import get_handler
from mailman.database.transaction import transaction
from mailman.interfaces.domain import IDomainManager
from mailman.testing import layers
from mailman.testing.documentation import (
    call_http,
    cli,
    dump_json,
    dump_list,
    dump_msgdata,
    run_mailman,
    stop,
)
from mailman.testing.helpers import (
    get_lmtp_client,
    get_queue_messages,
    hackenv,
    reset_the_world,
    specialized_message_from_string,
    subscribe,
    TestableMaster,
    wait_for_webservice,
)
from mailman.testing.mta import (
    ConnectionCountingController,
    ConnectionCountingSSLController,
    ConnectionCountingSTARTTLSController,
)
from mailman.utilities.datetime import factory
from textwrap import dedent
from zope.component import getUtility


def pytest_generate_tests(metafunc):
    os.environ['MAILMAN_TESTING_MODE'] = '1'

def pytest_configure(config):
    layers.testing = True
    os.environ['MAILMAN_TESTING_MODE'] = '1'

@pytest.fixture(scope='function')
def mocking_initialize():
    yield
    factory.reset()


@pytest.fixture(scope='session')
def config_initialize():
    # Set up the basic configuration stuff.  Turn off path creation until
    # we've pushed the testing config.
    config.create_paths = False
    initialize.initialize_1(INHIBIT_CONFIG_FILE)
    # Calculate a temporary VAR_DIR directory so that run-time artifacts
    # of the tests won't tread on the installation's data.  This also
    # makes it easier to clean up after the tests are done, and insures
    # isolation of test suite runs.
    var_dir = tempfile.mkdtemp()
    # We need a test configuration both for the foreground process and any
    # child processes that get spawned.  lazr.config would allow us to do
    # it all in a string that gets pushed, and we'll do that for the
    # foreground, but because we may be spawning processes (such as
    # runners) we'll need a file that we can specify to the with the -C
    # option.  Craft the full test configuration string here, push it, and
    # also write it out to a temp file for -C.
    #
    # Create a dummy postfix.cfg file so that the test suite doesn't try
    # to run the actual postmap command, which may not exist anyway.
    postfix_cfg = os.path.join(var_dir, 'postfix.cfg')
    with open(postfix_cfg, 'w') as fp:
        print(dedent("""
        [postfix]
        postmap_command: true
        transport_file_type: hash
        """), file=fp)
        test_config = dedent("""
        [mailman]
        layout: testing
        [paths.testing]
        var_dir: {}
        [devmode]
        testing: yes
        [mta]
        configuration: {}
        """.format(var_dir, postfix_cfg))
            # Read the testing config and push it.
    test_config += read_text('mailman.testing', 'testing.cfg')
    config.create_paths = True
    config.push('test config', test_config)
    # Initialize everything else.
    initialize.initialize_2(testing=True)
    initialize.initialize_3()
    # When stderr debugging is enabled, subprocess root loggers should
    # also be more verbose.
    # if stderr:
    #     test_config += dedent("""
    #     [logging.root]
    #     level: debug
    #     """)
    #     # Enable log message propagation and reset the log paths so that the
    #     # doctests can check the output.
    for logger_config in config.logger_configs:
        sub_name = logger_config.name.split('.')[-1]
        if sub_name == 'root':
            continue
        logger_name = 'mailman.' + sub_name
        log = logging.getLogger(logger_name)
        # log.propagate = stderr
        # Reopen the file to a new path that tests can get at.  Instead of
        # using the configuration file path though, use a path that's
        # specific to the logger so that tests can find expected output
        # more easily.
        path = os.path.join(config.LOG_DIR, sub_name)
        get_handler(sub_name).reopen(path)
        log.setLevel(logging.DEBUG)
        # If stderr debugging is enabled, make sure subprocesses are also
        # more verbose.  In general though, we still don't want SQLAlchemy
        # debugging because it's just too verbose.  Unfortunately, if you
        # do want that level of debugging you currently have to manually
        # modify this conditional.
        # if stderr and sub_name != 'database':
        #     test_config += expand(dedent("""
        #     [logging.$name]
        #     propagate: yes
        #     level: debug
        #     """), None, dict(name=sub_name, path=path))
    # The root logger will already have a handler, but it's not the right
    # handler.  Remove that and set our own.
    # if stderr:
    #     console = logging.StreamHandler(sys.stderr)
    #     formatter = logging.Formatter(config.logging.root.format,
    #                                   config.logging.root.datefmt)
    #     console.setFormatter(formatter)
    #     root = logging.getLogger()
    #     del root.handlers[:]
    #     root.addHandler(console)
    # Write the configuration file for subprocesses and set up the config
    # object to pass that properly on the -C option.
    config_file = os.path.join(var_dir, 'test.cfg')
    with open(config_file, 'w') as fp:
        fp.write(test_config)
        print(file=fp)
        config.filename = config_file

    # Run the actual test.
    yield
    reset_the_world()
    # Destroy the test database after the tests are done so that there is
    # no data in case the tests are rerun with a database layer like mysql
    # or postgresql which are not deleted in teardown.
    shutil.rmtree(var_dir)
    # Prevent the bit of post-processing on the .pop() that creates
    # directories.  We're basically shutting down everything and we don't
    # need the directories created.  Plus, doing so leaves a var directory
    # turd in the source tree's top-level directory.  We do it this way
    # rather than shutil.rmtree'ing the resulting var directory because
    # it's possible the user created a valid such directory for
    # operational or test purposes.
    config.create_paths = False
    config.pop('test config')


@pytest.fixture(scope='function', autouse=True)
def config_layer(config_initialize, mocking_initialize):
    # Add an example domain.
    with transaction():
        getUtility(IDomainManager).add('example.com', 'An example domain.')
    yield
    reset_the_world()


@pytest.fixture(scope='class')
def smtp_initialize(config_initialize):
    host = config.mta.smtp_host
    port = int(config.mta.smtp_port)
    smtpd = ConnectionCountingController(host, port)
    smtpd.start()
    # Run the test
    yield smtpd
    smtpd.clear()
    smtpd.stop()


@pytest.fixture(scope='function')
def smtp_layer(smtp_initialize):
    yield smtp_initialize
    smtp_initialize.reset()
    smtp_initialize.clear()


@pytest.fixture(scope='class')
def smtps_initialize(config_initialize):
    # Use a different port than the SMTP layer, since that one might
    # still be in use.
    config.push('smtps', """
    [mta]
    smtp_port: 9465
    smtp_secure_mode: smtps
    """)
    test_cert_path = files('mailman.testing') / 'ssl_test_cert.crt'
    test_key_path = files('mailman.testing') / 'ssl_test_key.key'

    client_context = ssl.create_default_context()
    client_context.load_verify_locations(cafile=test_cert_path)

    server_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    server_context.load_cert_chain(test_cert_path, test_key_path)

    host = config.mta.smtp_host
    port = int(config.mta.smtp_port)
    smtpd = ConnectionCountingSSLController(
        host, port,
        client_context=client_context,
        server_context=server_context)
    smtpd.start()
    yield smtpd
    smtpd.clear()
    smtpd.stop()
    config.pop('smtps')


@pytest.fixture(scope='function')
def smtps_layer(smtps_initialize):
    yield smtps_initialize
    smtps_initialize.reset()
    smtps_initialize.clear()


@pytest.fixture(scope='class')
def starttls_initialize(config_initialize):
    config.push('starttls', """
    [mta]
    smtp_port: 9587
    smtp_secure_mode: starttls
    """)
    test_cert_path = files('mailman.testing') / 'ssl_test_cert.crt'
    test_key_path = files('mailman.testing') / 'ssl_test_key.key'

    client_context = ssl.create_default_context()
    client_context.load_verify_locations(cafile=test_cert_path)

    server_context = ssl.create_default_context(ssl.Purpose.CLIENT_AUTH)
    server_context.load_cert_chain(test_cert_path, test_key_path)

    host = config.mta.smtp_host
    port = int(config.mta.smtp_port)

    smtpd = ConnectionCountingSTARTTLSController(
        host, port,
        client_context=client_context,
        server_context=server_context)
    smtpd.start()
    yield smtpd
    smtpd.clear()
    smtpd.stop()
    config.pop('starttls')


@pytest.fixture(scope='function')
def starttls_layer(starttls_initialize):
    yield starttls_initialize
    starttls_initialize.reset()
    starttls_initialize.clear()


@pytest.fixture(scope='class')
def lmtp_layer(config_initialize):
    def _wait_for_lmtp_server():
        get_lmtp_client(quiet=True)
    lmtpd = TestableMaster(_wait_for_lmtp_server)
    lmtpd.start('lmtp')
    yield lmtpd
    lmtpd.stop()

@pytest.fixture(scope='class')
def rest_layer(config_initialize, request):
    if 'skip_rest_layer' in request.keywords:
        return
    server = TestableMaster(wait_for_webservice)
    server.start('rest')
    yield server
    server.stop()


@pytest.fixture(scope='class')
def rest_and_lmtp_layer():
    def _wait_for_both():
        get_lmtp_client(quiet=True)
        wait_for_webservice()
    server = TestableMaster(_wait_for_both)
    server.start('lmtp', 'rest')
    yield
    server.stop()


@pytest.fixture(scope='class')
def plugin_rest_layer():
    with ExitStack() as resources:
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
        yield


@pytest.fixture
def disabled_capsys(capsys):
    with capsys.disabled():
        yield


@pytest.fixture(autouse=True)
def doctest_add(doctest_namespace, smtp_initialize):
    """Test setup."""
    # In general, I don't like adding convenience functions, since I think
    # doctests should do the imports themselves.  It makes for better
    # documentation that way.  However, a few are really useful, or help to
    # hide some icky test implementation details.
    doctest_namespace['call_http'] = call_http
    doctest_namespace['cli'] = cli
    doctest_namespace['config'] = config
    doctest_namespace['create_list'] = create_list
    doctest_namespace['dump_json'] = dump_json
    doctest_namespace['dump_list'] = dump_list
    doctest_namespace['dump_msgdata'] = dump_msgdata
    doctest_namespace['get_queue_messages'] = get_queue_messages
    doctest_namespace['message_from_string'] = specialized_message_from_string
    doctest_namespace['run'] = run_mailman
    doctest_namespace['smtpd'] = smtp_initialize
    doctest_namespace['stop'] = stop
    doctest_namespace['subscribe'] = subscribe
    doctest_namespace['transaction'] = config.db
    # Add this so that cleanups can be automatically added by the doctest.
    doctest_namespace['cleanups'] = ExitStack()
    yield
    doctest_namespace['cleanups'].close()
