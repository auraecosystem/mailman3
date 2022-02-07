# Copyright (C) 2009-2022 by the Free Software Foundation, Inc.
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

"""Start the administrative HTTP server."""


import uvicorn
import signal
from contextlib import suppress
from mailman.core.runner import Runner
from mailman.interfaces.runner import RunnerInterrupt
from mailman.rest.gunicorn import make_gunicorn_server
from mailman.rest.asgi import create_app
from public import public
from threading import Thread

@public
class RESTRunner(Runner):

    is_queue_runner = False

    def run(self):
        """See `IRunner`."""
        asgi_app = create_app()
        self.thread = Thread(
            target=uvicorn.run,
            args=(asgi_app,),
            kwargs=dict(host="127.0.0.1", port=8002, log_level="debug"))
        self.thread.start()
        with suppress(RunnerInterrupt):
            make_gunicorn_server().run()
        self.thread.join()

    def set_signals(self):
        super().set_signals()
        signal.signal(signal.SIGTERM, self.terminate_asgi_thread)

    def terminate_asgi_thread(self):
        os.kill(signal.SIGTERM, self.thread.get_native_id)
