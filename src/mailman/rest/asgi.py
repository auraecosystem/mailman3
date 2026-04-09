# Copyright (C) 2022 by the Free Software Foundation, Inc.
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

"""ASGI app for Falcon."""

import asyncio
import falcon.asgi


async def stream_events():
    while True:
        yield b'Ping!\n'
        await asyncio.sleep(1)


class EventStreamer:

    async def on_get(self, req, resp):
        resp.stream = stream_events()


def create_app():
    app = falcon.asgi.App()
    app.add_route('/events', EventStreamer())

    return app
