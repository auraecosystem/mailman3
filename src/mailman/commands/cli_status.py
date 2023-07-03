# Copyright (C) 2010-2023 by the Free Software Foundation, Inc.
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

"""The `mailman status` subcommand."""

import click
import os
import pickle
import socket
import subprocess
import sys

from mailman.bin.master import master_state, WatcherState
from mailman.config import config
from mailman.core.i18n import _
from mailman.interfaces.command import ICLISubCommand
from mailman.utilities.options import I18nCommand
from public import public
from zope.interface import implementer


@click.command(
    cls=I18nCommand,
    help=_('Show the current running status of the Mailman system.'))
def status():
    messageCh = ''
    status, lock = master_state()
    if status is WatcherState.none:
        message = _('GNU Mailman is not running')
    elif status is WatcherState.conflict:
        hostname, pid, tempfile = lock.details
        message = _('GNU Mailman is running (master pid: ${pid})')
        CHPID_FILE =  config.PID_FILE.replace('master.pid','children.pids')
        try:
            fp = open(CHPID_FILE, 'rb')
            ChildInfo = pickle.load(fp)
            ChildDeaths = []
            for pid, info in ChildInfo.items():
                try:
                    # See if the process exists by calling kill with a signal 0.
                    os.kill(pid, 0)
                except ProcessLookupError:
                    # print('ProcessLookupError from os.kill(', pid, ')',
                    #       '  info = ', str(info))
                    # No matching process id.
                    ChildDeaths.append(info)
                rc = subprocess.run(
                           ["ps", "--no-headers", str(pid)],
                           capture_output=True )
                # print('rc.returncode = ', rc.returncode,
                #       'rc.stdout = ', rc.stdout)
                if rc.returncode == 0:
                    if str(rc.stdout).strip('("\'\\n)').rpartition(' ')[2] \
                           == '<defunct>':
                        ChildDeaths.append(info)
                else:
                    # ChildDeaths.append(info)
                    # duplicate information with ProcessLookupError above  
                    pass
            if ChildDeaths:
                if len(ChildDeaths) == 1:
                    #messageCh = _(' but the ' + str(ChildDeaths[0]) + \
                    #              ' runner process is defunct or has died.')
                    messageCh = ' but the ' + str(ChildDeaths[0]) + \
                                ' runner process is defunct or has died.'
                else:		 
                    #messageCh = _(' but the ' + str(ChildDeaths[:]) + \
                    #           ' runner processes are defunct or have died.')
                    messageCh = ' but the ' + str(ChildDeaths[:]) + \
                                ' runner processes are defunct or have died.'
        except FileNotFoundError:
            messageCh = (' but no runner processes found?')                    
    elif status is WatcherState.stale_lock:
        hostname, pid, tempfile = lock.details
        message = _('GNU Mailman is stopped (stale pid: ${pid})')
    else:
        hostname, pid, tempfile = lock.details
        fqdn_name = socket.getfqdn()                         # noqa: F841
        assert status is WatcherState.host_mismatch, (
            'Invalid enum value: %s' % status)
        message = _('GNU Mailman is in an unexpected state '
                    '(${hostname} != ${fqdn_name})')
    print(message)
    if len(messageCh) > 0:
        print(messageCh)    
    sys.exit(status.value)


@public
@implementer(ICLISubCommand)
class Status:
    name = 'status'
    command = status
