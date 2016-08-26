==============
Stylet Manager
==============

The ``IStyletManager`` is how we create, delete, edit as well as retrieve 
stylets.

    >>> from mailman.interfaces.styletmanager import IStyletManager
    >>> from zope.component import getUtility
    >>> stylet_manager = getUtility(IStyletManager)


Populating the database
=======================

Style Manager is responsible for populating the database with default 
stylets at startup.  Default stylets are populated into the database only 
if the stylet table is empty.  If stylet table is not empty then no changes 
are made to it, even if the default stylets are not present.

    >>> for stylet in stylet_manager.stylets:
    ...     print(stylet.name)

    >>> from mailman.interfaces.stylemanager import IStyleManager
    >>> getUtility(IStyleManager).populate()
    >>> for stylet in stylet_manager.stylets:
    ...     print(stylet.name)
    Announcement
    BasicOperation
    Bounces
    Discussion
    Identity
    Moderation
    Public

Registering a stylet
====================

A new stylet can be registered using the ``IStyletManager``.  Registering a 
stylet returns the new 'IStylet' object.

    >>> test_stylet = stylet_manager.register(
    ...     'test_stylet', {'advertised': True,
    ...                     'max_message_size': 2})
    >>> print(test_stylet.name)
    test_stylet

Similarly, a domain or list level stylets can be registered.

    >>> list_specific = stylet_manager.register(
    ...     'list_specific', {'admin_immed_notify': True},
    ...     list_id='test.example.com')
    >>> print(list_specific.name)
    list_specific


Unregistering a stylet
======================

A stylet can be unregistered using the ``IStyletManager``.

    >>> for stylet in stylet_manager.stylets:
    ...     print(stylet.name)
    Announcement
    BasicOperation
    Bounces
    Discussion
    Identity
    Moderation
    Public
    test_stylet
    list_specific
    >>> stylet_manager.unregister(test_stylet.stylet_id)
    >>> for stylet in stylet_manager.stylets:
    ...     print(stylet.name)
    Announcement
    BasicOperation
    Bounces
    Discussion
    Identity
    Moderation
    Public
    list_specific

Unregistering a stylet which is being used by some style results in a 
``StyletInUseError``.

    >>> from mailman.interfaces.stylemanager import IStyleManager
    >>> from zope.component import getUtility
    >>> test_style = getUtility(IStyleManager).register(
    ...     'test_style', [list_specific.stylet_id])
    >>> try:
    ...     stylet_manager.unregister(list_specific.stylet_id)
    ... except Exception as e:
    ...     print(e)
    This stylet is in use and hence can not be deleted.


Querying for stylets
====================

You can use ``IStyletManager`` to query for stylets.  For example, to get 
a list of all the stylets associated to a particular list you can use the 
following syntax:

    >>> list_stylets = stylet_manager.get_by_list_id(
    ...     list_id='test.example.com')
    >>> for stylet in list_stylets:
    ...     print(stylet.name)
    list_specific

Similarly, if you want to query stylets by name then you can also do that.  You 
will get a list of stylets having that name(stylet names are unique within the 
level of their viewability).  Stylets are returned in order sorted by their 
``stylet_id``.
