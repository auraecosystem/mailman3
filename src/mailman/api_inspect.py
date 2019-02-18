import ast
import inspect
import pdb
import logging
import traceback
import falcon.testing

from falcon import Request, Response
from contextlib import suppress
from mailman.interfaces.usermanager import IUserManager
from mailman.interfaces.member import AlreadySubscribedError
from mailman.interfaces.domain import IDomainManager, BadDomainSpecificationError
from mailman.interfaces.listmanager import IListManager, ListAlreadyExistsError
from mailman.core.api import API30, API31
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

BUILTIN_TO_SWAGGER = {
    'str': 'string',
    'int': 'integer',
    'bool': 'boolean',
}

SEGMENT_MAP = {
    '<email>': 'testemail1@example.com',
    '<user>': 'testemail1@example.com',
    '<domain>': 'example.org',
    '<mailinglist>': 'mlist@example.org',
    '<uri>': 'list:user:notice:welcome',
    '<language>': 'en',
    '<template>': 'list:admin:action:post',
    '<queue_name>': 'virgin',
    '<file>': 'example.pck',
}

class APINode:
    """An API node is a part of the API."""
    #: The name of the node.
    _name = None
    #: A list of supported HTTP methods.
    _supported_methods = None
    #: GET params. {key_name: key_type}
    _get_params = None
    #: POST params.
    _post_params = None
    #: PUT params.
    _put_params = None
    #: PATCH params.
    _patch_params = None
    #: DELETE params, this should almost always be empty.
    _delete_params = None
    # Child Nodes.
    _child_nodes = None
    # Class name
    _class_name = None
    # tags
    _tag = None
    # API version
    _api_version = None

    def __repr__(self):
        return '<APINode "{0}" class:{1} supporting {2}>'.format(
            self._name,
            self._class_name,
            list(self._supported_methods.keys()),
        )

    def __init__(self, name, class_name, class_node, supported_methods):
        self._name = name
        self._class_name = class_name
        self._supported_methods = supported_methods
        self._class_node = class_node
        self._tag = []
        if '3.1' in self._name:
            self._class_node.api = API31()
            self._api_version = '3.1'
        elif '3.0'in self._name:
            self._class_node.api = API30()
            self._api_version = '3.0'
        all_parts = name.split('/')
        if len(all_parts) >= 4:
            self._tag.append(all_parts[3])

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

    def _get_method_doc(self, method):
        if not self._supported_methods:
            ''
        if method.upper() in self._supported_methods:
            return self._supported_methods[method.upper()].__doc__ or ''

    def _get_schema(self, method):
        method_params_as_str = []
        for key, value in SEGMENT_MAP.items():
            if key in self._name:
                current_param = {'in': 'path',
                                 'name': key[1:-1],
                                 'required': True}
                method_params_as_str.append(current_param)

        if not hasattr(self._class_name, '_{}_params'.format(method.lower())):
            return method_params_as_str

        method_params = getattr(self._class_node,
                                '_{}_params'.format(method.lower()))
        setattr(self, '_{}_params'.format(method.lower()), method_params)

        if not method_params:
            method_params = {}

        for key, value in method_params.items():
            if key == '_optional':
                continue
            required = True
            if '_optional' in method_params:
                if key in method_params['_optional']:
                    required = False
            param_desc = None
            param_enum = None
            param_type = None
            # TODO: Requires parsing of PatchValidators.
            if value in (str, int, bool):
                param_type = BUILTIN_TO_SWAGGER[value.__name__]
            elif (value.__class__.__name__ is 'GetterSetter' and
                  value.decoder in (str, int, bool)):
                param_type = BUILTIN_TO_SWAGGER[value.decoder.__name__]
            elif value.__class__.__name__ is 'GetterSetter':
                try:
                    param_type = value.decoder.__name__
                    param_desc = value.decoder.__doc__.splitlines()[0]
                except AttributeError:
                    param_type = value.decoder.__class__.__name__
                    if 'enum_validator' in repr(value.decoder):
                        param_type = 'string'
                        param_enum = self._get_enum_values(value.decoder._enum_class)
                        param_desc = value.decoder._enum_class.__doc__.splitlines()[0]
            elif 'enum_validator' in repr(value):
                param_type = 'string'
                param_enum = self._get_enum_values(value._enum_class)
                param_desc = value._enum_class.__doc__.splitlines()[0]
            else:
                param_type = 'str'
                param_desc = value.__doc__

            current_param = {'in': 'formData',
                             'name': key,
                             'type': param_type,
                             'required': required}
            if param_desc:
                current_param['description'] = param_desc
            if param_enum:
                current_param['enum'] = param_enum

            method_params_as_str.append(current_param)

        return method_params_as_str

    def _get_enum_values(self, enum_class):
        return list(name for name, _ in enum_class.__members__.items())

    def _get_response(self, method):
        try:
            on_method = getattr(self._class_node, 'on_{}'.format(method.lower()))
            req = Request(env=falcon.testing.create_environ(path=self._name, method=method.upper))
            resp = Response()
            on_method(req, resp)
            return {resp.status: {'description': resp.data}}
        except Exception as e:
            print(e)
            # traceback.print_exc()
            return {'200' : {'description' : 'OK'}}

    def to_dict(self):
        retval =  {self._name: {s.lower(): {'responses': self._get_response(s), # 200 : {'description': 'OK'} },
                                            'description': self._get_method_doc(s)}
                         for s in self.supported_methods.keys()}}

        for method in retval[self._name]:
            schema = self._get_schema(method)
            retval[self._name][method]['tags'] = self._tag
            if schema:
                retval[self._name][method]['consumes'] = ['application/x-www-form-urlencoded']
                retval[self._name][method]['parameters'] = schema

        return retval


FUNCTION_TO_HTTP_METHOD = {
    'on_get': 'GET',
    'on_post': 'POST',
    'on_put': 'PUT',
    'on_patch': 'PATCH',
    'on_delete' :'DELETE',
}

def get_supported_methods(node):
    """Return the HTTP methods supported by this object.

    We use `on_<METHOD>` functions to check if a method is supported by an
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
        class_node=node,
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
                if isinstance(segment, (list, tuple)):
                    s = []
                    for key in segment:
                        if key in SEGMENT_MAP:
                            s.append(SEGMENT_MAP[key])
                        else:
                            s.append(key)
                    segment = tuple(s)
                    # print(segment)

                if segment in SEGMENT_MAP:
                    segments = [SEGMENT_MAP[segment]]
                else:
                    segments = [segment]

            # print('Visiting child {0} of {1} with segment {2}'.format(
            #    child, node.__class__.__name__, segment))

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

            print(segments)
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


def get_openapi_defaults():
    openapi = {
        'swagger': '2.0',
        'info': {
            'title': 'Mailman Core API',
            'version': '3.1',
            'description': 'This is documentation for GNU Mailman Core. '
                           'More examples for this is available at '
                           'https://mailman.readthedocs.io/en/latest/src/mailman/rest/docs/rest.html',
            'contact': {'name': 'Mailman Developers', 'email': 'mailman-users@mailman3.org'},
            'license': {'name': 'GPLv3'},
        },
        'host': 'localhost',
        'paths': {},

    }
    return openapi


def gen_openapi_spec(node, openapi):
    api_path, params = list(node.to_dict().items())[0]
    openapi['paths'][api_path] = params
    if node.child_nodes:
        for child_node in node.child_nodes:
            gen_openapi_spec(child_node, openapi)
