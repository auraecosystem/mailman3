import ast
import inspect
import pdb
import logging

from contextlib import suppress
from mailman.interfaces.usermanager import IUserManager
from mailman.interfaces.member import AlreadySubscribedError
from mailman.interfaces.domain import IDomainManager, BadDomainSpecificationError
from mailman.interfaces.listmanager import IListManager, ListAlreadyExistsError
from mailman.core.api import API30, API31
from mailman.rest.root import Root
from zope.component import getUtility


log = logging.getLogger('api-inspect')

def get_decorators(cls):
    target = cls
    decorators = {}

    def visit_FunctionDef(node):
        decorators[node.name] = []
        for n in node.decorator_list:
            name = ''
            args = []
            if isinstance(n, ast.Call):
                name = n.func.attr if isinstance(n.func, ast.Attribute) else n.func.id
                try:
                    args = [ast.literal_eval(arg) for arg in n.args]
                except Exception:
                    pass
            else:
                name = n.attr if isinstance(n, ast.Attribute) else n.id

            decorators[node.name].append((name, args))

    node_iter = ast.NodeVisitor()
    node_iter.visit_FunctionDef = visit_FunctionDef
    node_iter.visit(ast.parse(inspect.getsource(target)))
    return decorators


class APINode:
    """An API node is a part of the API."""
    #: The name of the node.
    _name = None
    #: A list of supported HTTP methods.
    _supported_methods = None
    #: GET params. {key_name: key_type}
    _get_params = {}
    #: POST params.
    _post_params = {}
    #: PUT params.
    _put_params = {}
    #: PATCH params.
    _patch_params = {}
    #: DELETE params, this should almost always be empty.
    _delete_params = {}
    # Child Nodes.
    _child_nodes = None
    # Class name
    _class_name = None

    def __repr__(self):
        return '<APINode "{0}" class:{1} supporting {2}>'.format(
            self._name,
            self._class_name,
            list(self._supported_methods.keys()),
        )

    def __init__(self, name, class_name, supported_methods):
        self._name = name
        self._class_name = class_name
        self._supported_methods = supported_methods

    @property
    def name(self):
        return self._name

    @property
    def supported_methods(self):
        return self._supported_methods

    @property
    def child_nodes(self):
        return self._child_nodes

    @property
    def class_name(self):
        return self._class_name

    def add_child_node(self, node):
        if not self._child_nodes:
            self._child_nodes = [node]
        else:
            self._child_nodes.append(node)

API = None

FUNCTION_TO_HTTP_METHOD = {
    'on_get': 'GET',
    'on_post': 'POST',
    'on_put': 'PUT',
    'on_patch': 'PATCH',
    'on_delete' :'DELETE',
}

def get_supported_methods(node):
    """Return the HTTP methods supported by this object.

    Falcon uses `on_<METHOD>` functions to check if a method is supported by an
    endpoint, so we will do the same.

    """
    # TODO: This method needs to be a bit more introspective of the source code. There
    # are cases where the `on_get()` and similar methods are implemented in the
    # superclass instead. We might have to go up until type type.
    return {value: node.__dict__[key]
            for key, value in FUNCTION_TO_HTTP_METHOD.items()
            if key in node.__dict__.keys()}


def preseed_data():
    """Create some pre-seeded data to Mailman's database."""
    user_mgr = getUtility(IUserManager)
    auser = user_mgr.make_user('testemail1@example.com', 'Test Person')

    domain_mgr = getUtility(IDomainManager)
    with suppress(BadDomainSpecificationError):
        domain_mgr.add('example.org')

    list_mgr = getUtility(IListManager)
    try:
        mlist = list_mgr.create('mlist@example.org')
    except ListAlreadyExistsError:
        mlist = list_mgr.get('mlist@example.org')

    with suppress(AlreadySubscribedError):
        member = mlist.subscribe(user_mgr.get_address('testemail1@example.com'))

    for mem in mlist.members.members:
        if mem.address.email == 'testemail1@example.com':
            SEGMENT_MAP['<member>'] = mem.member_id


SEGMENT_MAP = {
    '<email>': 'testemail1@example.com',
    '<user>': 'testemail1@example.com',
    '<domain>': 'example.org',
    '<mailinglist>': 'mlist@example.org',
    '<uri>': 'list:user:notice:welcome',
    '<language>': 'en',
    '<template>': 'list:admin:action:post',
}


def create_api_map(node_name, node):
    """Scans through the entire Object routed API and generate a map.

    The primary use case of this API is to generate documentation. We track the
    following for every endpoint.
    - List of supported HTTP methods.
    - All the params supported by an endpoint.
    - The response from every endpoint.

    """
    preseed_data()
    def get_child_with_name(decos):
        res = {}
        for key, value in decos.items():
            for name, args in  value:
                if name == 'child':
                    try:
                        res[key] = args[0]
                    except IndexError:
                        res[key] = key
        return res
    # Let's start from the top level API object.
    # From here we will recursively get all the methods which have a `@child`
    # decorator on it. If the decorator got a parameter, we use that as the
    # name, otherwise, we use the name of the method as the name.
    children_with_decos = get_child_with_name(get_decorators(node.__class__))

    api_node = APINode(
        name=node_name,
        class_name=node.__class__,
        supported_methods=get_supported_methods(node.__class__)
    )

    log.debug('Visited node {0} which supports {1} with children with decorator {2}'.format(
        api_node.name,
        api_node.supported_methods.keys(),
        children_with_decos))

    for child, name in children_with_decos.items():
        child_name = '{0}/{1}'.format(node_name, name)

        if '3.1' in child_name:
            node.api = API31()
        elif '3.0'in child_name:
            node.api = API30()
        else:
            raise ValueError('Unsupported API version')

        allowed_segments = [None]

        if hasattr(node.__class__, '_{}_segments'.format(child)):
            allowed_segments.extend(getattr(node.__class__, '_{}_segments'.format(child)))

        for segment in allowed_segments:
            if not segment:
                segments = []
            else:
                if isinstance(segment, tuple):
                    s = []
                    for key in segment:
                        if key in SEGMENT_MAP:
                            s.append(SEGMENT_MAP[key])
                        else:
                            s.append(key)
                    segment = tuple(s)

                if segment in SEGMENT_MAP:
                    segments = [SEGMENT_MAP[segment]]
                else:
                    segments = [segment]

            print('Visiting child {0} of {1} with segment {2}'.format(
                child, node.__class__.__name__, segment))

            try:
                retval = getattr(node, child)({}, segments)
            except Exception as e:
                print(e)
                continue

            if isinstance(retval, (list, tuple)):
                retclass = retval[0]
            else:
                retclass = retval

            child_node = None

            if segment:
                if isinstance(segment, tuple):
                    child_name_with_seg = '{0}/{1}'.format(child_name, '/'.join(segment))
                else:
                    child_name_with_seg = '{0}/{1}'.format(child_name, segment)
            else:
                child_name_with_seg = child_name

            try:
                child_node = create_api_map(child_name_with_seg, retclass)
            except Exception as e:
                # Ignore the nodes we can't properly parse for now.
                print('Could not visit child {0} of {1}'.format(child, node_name))
                print(e)

            if child_node:
                api_node.add_child_node(child_node)

    return api_node


def print_children(node, space = 0):
    """Given an APINode, print recursively all the children."""
    print(node)
    if node.child_nodes:
        for each in node.child_nodes:
            print_children(each)
