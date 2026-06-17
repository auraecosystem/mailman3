# Copyright (C) 2010-2025 by the Free Software Foundation, Inc.
#
# This file is part of GNU Mailman.
#
# GNU Mailman is free software: you can redistribute it and/or modify it under
# the terms of the GNU General Public License as published by the Free
# Software Foundation, either version 3 of the License, or (at your option)
# any later version.
#
# GNU Mailman is distributed in the hope that it will be useful, but WITHOUT
# ANY WARRANTY; without even the implied warranty of MERCHANTABILITY or
# FITNESS FOR A PARTICULAR PURPOSE.  See the GNU General Public License for
# more details.
#
# You should have received a copy of the GNU General Public License along with
# GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

"""REST batch (atomic composite) operations."""

import json

from falcon import (
    HTTPBadRequest,
    HTTPError,
    HTTPMethodNotAllowed,
    HTTPNotFound,
    Request,
    Response,
)
from falcon.testing import create_environ
from mailman.config import config
from mailman.rest.helpers import CONTENT_TYPE_JSON, get_request_params, okay
from public import public


SUPPORTED_METHODS = {'GET', 'POST', 'PUT', 'PATCH', 'DELETE'}


def _api_prefix(request_path):
    """Return API and batch prefixes from request path."""
    segments = request_path.split('/')
    if len(segments) < 3 or not segments[1]:
        raise HTTPBadRequest(
            title='400 Bad Request',
            description='Could not determine API version from request path')
    api_version = segments[1]
    return '/{}/'.format(api_version), '/{}/system/batch'.format(api_version)


def _response_status_code(sub_response):
    return int(sub_response.status.split()[0])


def _response_body(sub_response):
    if not sub_response.text:
        return None
    try:
        return json.loads(sub_response.text)
    except ValueError:
        return sub_response.text


def _error_message_from_response(sub_response):
    body = _response_body(sub_response)
    if isinstance(body, dict):
        return body.get('description') or body.get('title') or str(body)
    if body:
        return str(body)
    return 'Operation failed'


def _raise_batch_failure(index, method, path, message):
    # Falcon HTTP errors are handled inside the framework and do not propagate
    # to @api_transaction; abort explicitly so partial writes are discarded.
    config.db.abort()
    raise HTTPBadRequest(
        title='400 Bad Request',
        description={
            'error': {
                'operation_index': index,
                'method': method,
                'path': path,
                'message': message,
                }
            })


@public
class Batch:
    """Resource for atomic composite REST operations.

    POST accepts a JSON payload:
        {"operations": [{"method": "...", "path": "...", "body": {...}}, ...]}

    All operations execute sequentially in a single transaction.  If any
    fails, the entire batch is rolled back.
    """

    def on_post(self, request, response):
        """Process a batch of operations atomically."""
        # Import locally to avoid circular import:
        # root -> batch -> wsgiapp -> root
        from mailman.rest.root import Root
        from mailman.rest.wsgiapp import ObjectRouter

        params = get_request_params(request)
        if not isinstance(params, dict):
            raise HTTPBadRequest(
                title='400 Bad Request',
                description='Request body must be a JSON object')
        operations = params.get('operations')
        if operations is None:
            raise HTTPBadRequest(
                title='400 Bad Request',
                description='Missing required field: operations')
        if not isinstance(operations, list):
            raise HTTPBadRequest(
                title='400 Bad Request',
                description='Field "operations" must be a list')

        router = ObjectRouter(Root())
        results = []
        api_prefix, disallowed_batch_prefix = _api_prefix(request.path)
        incoming_accept = request.get_header('accept') or 'application/json'

        for index, operation in enumerate(operations):
            if not isinstance(operation, dict):
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description='Operation {} must be an object'.format(index))
            method = operation.get('method')
            path = operation.get('path')
            body = operation.get('body')
            if method is None or path is None:
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} must contain "method" and '
                                 '"path"').format(index))
            if not isinstance(method, str) or not isinstance(path, str):
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} "method" and "path" must be '
                                 'strings').format(index))
            if 'body' in operation and not isinstance(body, dict):
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} "body" must be an object when '
                                 'provided').format(index))
            method = method.upper()
            if method not in SUPPORTED_METHODS:
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} has unsupported method: {}'
                                 ).format(index, method))
            if not path.startswith(api_prefix):
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} path must start with {}'
                                 ).format(index, api_prefix))
            if (path == disallowed_batch_prefix or
                    path.startswith(disallowed_batch_prefix + '/')):
                raise HTTPBadRequest(
                    title='400 Bad Request',
                    description=('Operation {} recursive calls to '
                                 '/system/batch are not allowed').format(
                                     index))

            resource, method_map, route_params = router.find(path)
            if resource is None or method_map is None:
                raise HTTPNotFound(
                    title='404 Not Found',
                    description=('Operation {} path not found: {}').format(
                        index, path))

            handler = (
                method_map.get(method) or method_map.get(method.lower()))
            if handler is None:
                allowed_methods = sorted({
                    key.upper() for key, value in method_map.items()
                    if callable(value)
                    })
                raise HTTPMethodNotAllowed(
                    allowed_methods=allowed_methods,
                    description=('Operation {} method {} is not allowed for '
                                 'path {}').format(index, method, path))
            sub_headers = {'Accept': incoming_accept}
            sub_body = None
            if body is not None:
                sub_headers['Content-Type'] = CONTENT_TYPE_JSON
                sub_body = json.dumps(body).encode('utf-8')
            # We invoke existing handlers in-process to avoid external HTTP
            # and keep all operations in a single request transaction.
            environ = create_environ(
                path=path,
                method=method,
                headers=sub_headers,
                body=sub_body,
                )
            sub_request = Request(environ)
            sub_response = Response()
            try:
                handler(sub_request, sub_response, **route_params)
            except HTTPError as error:
                _raise_batch_failure(
                    index, method, path, error.description)
            status_code = _response_status_code(sub_response)
            if status_code >= 400:
                # Some handlers report errors by writing a 4xx/5xx response
                # instead of raising; treat these as batch failures too.
                _raise_batch_failure(
                    index, method, path,
                    _error_message_from_response(sub_response))
            results.append({
                'status': status_code,
                'body': _response_body(sub_response),
                })

        response.content_type = CONTENT_TYPE_JSON
        okay(response, json.dumps(dict(results=results)))
