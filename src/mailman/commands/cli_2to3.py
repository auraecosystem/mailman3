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
# GNU Mailman.  If not, see <https://www.gnu.org/licenses/>.

"""Importing list data into Mailman 3."""

import os
import click
import regex
import subprocess

from mailman.commands.cli_import import import_list
from mailman.core.i18n import _
from mailman.interfaces.address import InvalidEmailAddressError
from mailman.interfaces.command import ICLISubCommand
from mailman.interfaces.domain import (
    BadDomainSpecificationError, IDomainManager)
from mailman.interfaces.listmanager import IListManager, ListAlreadyExistsError
from mailman.utilities.options import I18nCommand
from public import public
from zope.component import getUtility
from zope.interface import implementer


# Template command to import archives into Hyperkitty.
HK_IMPORT_CMD = '{django_command} hyperkitty_import -l {listname} {mbox_path}'


def get_all_lists(bin_path):
    """Get a list of MailingLists from Mailman2.

    :param bin_path: bin/ path for Mailman2 installation.  This is where all
        the Mailman 2.1 scripts are expected to be.
    :returns: A list of mailing lists in Mailman 2.1.
    """
    command = [os.path.join(bin_path, 'list_lists'), '--bare']
    all_lists = subprocess.run(command, check=True, capture_output=True)
    return all_lists.stdout.decode().split()


def delete_mailman2_list(bin_path, mlist):
    """Delete a Mailman 2.1 list.

    :param bin_path: bin/ path for Mailman2 installation.  This where the
        `rmlist` command should be to delete the MailingList.
    :param mlist: Name of the mailing list to delete.
    """
    command = [os.path.join(bin_path, 'rmlist'), mlist]
    try:
        subprocess.run(command, check=True, capture_output=False)
        return True
    except subprocess.CalledProcessError:
        return False


def get_var_path(bin_path):
    """Get the var path for Mailman 2.1.

    :param bin_path: Return var_prefix for Mailman 2.1 where all the list info
        and archives are stored.
    :returns: $var_prefix value from Mailman 2.1
    """
    command = [os.path.join(bin_path, 'mailman-config')]
    try:
        output = subprocess.run(command, check=True, capture_output=True)
    except subprocess.CalledProcessError:
        return None
    match = regex.search(r'var_prefix:\s+(.*)', output.decode())
    return match.group(0)


def get_config_pck(mlist, var_path):
    """Return config.pck for a Mailman 2.1 mailinglist.

    :param mlist: Name of the mailinglist, without the domain part.
    :param var_path: $var_prefix for Mailman 2.1 where all list config is
        stored.

    :returns: The full path to the config.pck for the MailingList if the path
              exists or None otherwise.
    """
    pck_path = os.path.join(var_path, 'lists', mlist, 'config.pck')
    return pck_path, os.path.exists(pck_path)


def verbose_print(verbose, value):
    """Control print with verbose flag."""
    if verbose:
        print(value)


def get_mbox_path(ml, var_path):
    """Get full path to mbox file to import.

    :param ml: The mailing list to get mbox archives for.
    :param var_path: The var_prefix configuration in Mailman 2.1.
    """
    mbox_path = os.path.join(var_path, 'archives', '{}.mbox'.format(ml))
    if os.path.exists(mbox_path):
        return mbox_path + '/*'
    return None


@click.command(
    cls=I18nCommand,
    help=_("""\
    Import Mailman 2.1 Lists.

    Tries to import all List from Mailman 2.1.x. The rough process involves
    getting a list of all the mailing lists using the `list_lists -b`
    command. Then, get the $var_prefix of Mailman 2.1 installation to figure
    out the path to all the configurations.

    Finally, import each configuration to Mailman 3. If the mailing list
    doesn't exist, a new one is created and the config is them imported.
    """))
@click.option('--domain', '-d',
              required=True,
              help=_('Default domain for Mailman 2.1 installation.'))
@click.option('--create-domain/--no-create-domain',
              default=True,
              help=_(""""Automatically create the domain specified by --domain
                     if it doesn't already exist."""))
@click.option('--mailman2-bin-path', '-bp',
              required=True,
              help=_('Path to Mailman 2.1 bin/ directory.'))
@click.option('--mailman2-var-path', '-vp',
              help=_("""Path to var_prefix in Mailman 2.1 configuration.  If
                     not specified, it will be parsed from `mailman-config`
                     command in Mailman 2.1."""))
@click.option('--list', '-l',
              multiple=True,
              help=_("""Name of the MailingList to import, without the domain.
                     Multiple lists can be specified with more than one --list
                     option on each invocation.  If not specified,
                     import all the MailingList from Mailman 2.1."""))
@click.option('--delete/--no-delete',
              default=True,
              help=_("""Delete Mailman 2 MailingList after the successful
                     import.  If the import fails, the list won't be deleted.
                     Please makes sure that you have setup Mailman 3 with the
                     MTA to avoid any downtime for your Mailing list."""))
@click.option('--verbose', '-v',
              is_flag=True,
              help=_('Control the verbosity of the output.'))
@click.option('--dry-run',
              help=_("""Do not make any changes, just emulate the import
                     process to check everything works okay except the actual
                     config import and deleting."""))
@click.option('--django-admin-command',
              help=_("""Full command to invoke `django-admin`
                     (or `python manage.py`) for the installation of Hyperkitty
                     so that a list of commands to be run for import of
                     archives can be created."""))
@click.pass_context
def import2to3(ctx, domain, create_domain, mailman2_bin_path,
               mailman2_var_path, lists, delete, verbose, dry_run,
               django_admin_command):
    # First, get the var directory for Mailman 2 using `mailman-config`
    # command.
    if not mailman2_var_path:
        mailman2_var_path = get_var_path(mailman2_bin_path)
        if not mailman2_var_path:
            ctx.fail(
                _('Unable to determine var_prefix for Mailman 2.'
                  ' Please specify using --mailman2-var-path'))
    # Get a list of mailing lists to import if not specified.
    if not lists:
        lists = get_all_lists(mailman2_bin_path)
        if not lists:
            ctx.fail(
                _('Unable to get a list of MailingLists from Mailman2.'
                  ' Please specify all the lists using --list'))

    domain_manager = getUtility(IDomainManager)
    if domain_manager.get(domain) is None:
        if dry_run:
            print(_('Domain {} does not exist, skipping due to --dry-run'
                    ).format(domain))
        elif create_domain:
            domain_manager.add(domain)
        else:
            ctx.fail(
                _('Domain {} does not exist. Please create it first or'
                  ' specify --create-domain to automatically create one.'))

    if verbose:
        print(_('Importing {} lists.').format(len(lists)))

    list_mgr = getUtility(IListManager)
    success = []
    failed = []
    for mlist in lists:
        listspec = '{}.{}'.format(mlist, domain)
        mailing_list = list_mgr.get_by_list_id(listspec)
        if not mailing_list and not dry_run:
            try:
                mailing_list = list_mgr.create(listspec)
            except InvalidEmailAddressError as e:
                failed.add((mlist, e))
                verbose_print(verbose,
                              _('Invalid mailinglist name {}').format(mlist))
                continue
            except ListAlreadyExistsError:
                mailing_list = list_mgr.get_by_list_id(listspec)
            except BadDomainSpecificationError as e:
                # XXX: There is no reason we should ever reach here, but I am
                # still catching this error since we don't want to stop the
                # process of importing lists.
                failed.add((mlist, e))
                continue
                verbose_print(
                    verbose,
                    _('Bad domain specified by --domain, skipping...'))
        config_path, exists = get_config_pck(mlist, mailman2_var_path)
        if not exists:
            failed.add(
                (mlist,
                 _('config.pck was not found at {}').format(config_path)))
            continue
        with open(config_path, 'rb') as fd:
            verbose_print(verbose,
                          _('Importing configuration for {}').format(mlist))
            import_success = import_list(mailing_list, fd, dry_run)
            if import_success:
                success.add(mailing_list)
                if delete:
                    delete_mailman2_list(mailman2_bin_path, mlist)
                    verbose_print(verbose,
                                  _('Deleting {} in Mailman 2.').format(mlist))
                else:
                    print(_('{} will not be deleted in Mailman 2. '
                            'Please delete the list in Mailman 2 to switch.'))
            else:
                failed.add((mailing_list, _('Failed to import config.pck')))

    print(_('Successfully import {} lists.').format(len(success)))
    click.secho('Failed to import {} lists.'.format(len(failed)), color='red')
    for ml, reason in failed:
        click.secho('{} - {}'.format(ml, str(reason)))

    print(_('To import the archives, run the following commands:'))
    missing = []
    for ml in success:
        mbox_path = get_mbox_path(ml, mailman2_var_path)
        if mbox_path is not None:
            print(HK_IMPORT_CMD.format(django_command=django_admin_command,
                                       listname='{}@{}'.format(ml, domain),
                                       mbox_path=mbox_path))
        else:
            missing.append(ml)


@public
@implementer(ICLISubCommand)
class Import2to3:
    name = '2to3'
    command = import2to3
