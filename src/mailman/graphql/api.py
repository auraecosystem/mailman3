from graphql_server import (
    HttpQueryError, default_format_error, encode_execution_results,
    json_encode, load_json_body, run_http_query)


class GraphQLAPI():
    """Falcon compatible resource endpoint to serve GraphQL from graphene. """

    def __init__(self, schema, db_session):
        self.schema = schema
        self.db_session = db_session

    def on_post(self, request, response):
        data = self._parse_request(request)
        execution_results, params = run_http_query(
            self.schema, 'post', data,
            context_value={'session': self.db_session})
        result, status_code = encode_execution_results(
            execution_results,
            format_error=default_format_error,
            is_batch=False,
            encode=json_encode)

        response.body = result
        response.status_code = status_code

    def _parse_request(self, request):
        content_type = request.content_type
        if content_type == 'application/graphql':
            return {'query': request.bounded_stream.read().decode('utf-8')}

        elif content_type == 'application/json':
            return load_json_body(request.bounded_stream.read().decode('utf-8'))

        elif content_type in ('application/x-www-form-urlencoded', 'multipart/form-data'):
            return request.form

        return {}
