from apispec import APISpec, BasePlugin
from mailman.rest.wsgiapp import RootedAPI
from mailman.rest.root import Root

def get_apispec():
    """Get Mailman's REST API Spec as OpenAPI specification.
    """
    app = RootedAPI(Root())
    spec = APISpec(
        title='Swagger Petstore',
        version='1.0.0',
        openapi_version='3.0',
        plugins=[
            MailmanFalconPlugin(app),
            ],
        )
    return spec

class MailmanFalconPlugin(BasePlugin):
    """APISpec plugin for Mailman's special object routing."""

    def __init__(self, app) -> None:
        super().__init__()
        self._app = app