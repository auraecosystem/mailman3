# Copyright (C) 2019 by the Free Software Foundation, Inc.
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
# GNU Mailman.  If not, see <http://www.gnu.org/licenses/>.

"""Generate API specification."""

import sys
import click
import yaml

from mailman.api_inspect import create_api_map, get_openapi_defaults, gen_openapi_spec
from mailman.core.i18n import _
from mailman.interfaces.command import ICLISubCommand
from mailman.rest.root import Root
from mailman.utilities.options import I18nCommand
from public import public
from zope.interface import implementer


@click.command(
    cls=I18nCommand,
    help=_('Generates OpenAPI specification for REST API.'))
@click.option(
    '--spec-file', '-f',
    default='mailman-spec.yaml'
)
@click.pass_context
def gen_api_spec(ctx, spec_file):
    api_map = create_api_map('/api', Root())
    openapi = get_openapi_defaults()
    gen_openapi_spec(api_map, openapi)
    with open(spec_file, 'w+') as fd:
        fd.write(yaml.dump(openapi))


@public
@implementer(ICLISubCommand)
class GenAPISpec:
    name = 'genspec'
    command = gen_api_spec
