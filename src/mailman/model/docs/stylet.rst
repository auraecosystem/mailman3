=======
Stylets
=======

A stylet may be defined as a partial set of attributes which can be used to 
compose styles.  It is uniquely identified in the system by an integer known 
as stylet_id.

    >>> from zope.component import getUtility
    >>> from mailman.interfaces.styletmanager import IStyletManager
    >>> stylet = getUtility(IStyletManager).register(
    ...     'stylet', {'advertised': True,
    ...                'send_goodbye_message': False,
    ...                'max_message_size': 5})
    >>> print(stylet.stylet_id)
    1
    >>> print(stylet.name)
    stylet


Viewability and naming
======================

A stylet may have three level of viewabilities:
1: System-wide: A stylet having this level of viewability is viewable to all
the lists.

    >>> system_stylet = getUtility(IStyletManager).register(
    ...     'test_stylet', {'advertised': True,
    ...                     'send_goodbye_message': False,
    ...                     'max_message_size': 5})

2: Domain-wide: A stylet having this level of viewability is viewable to all 
the lists within a particular domain to which it is associated.

    >>> domain_stylet = getUtility(IStyletManager).register(
    ...     'test_stylet', {'advertised': True,
    ...                     'send_goodbye_message': False,
    ...                     'max_message_size': 5}, domain='example.com')

3: List-specific: A stylet having this level of viewability is viewable only 
to a particular list to which it is associated.

    >>> list_stylet = getUtility(IStyletManager).register(
    ...     'test_stylet', {'advertised': True,
    ...                     'send_goodbye_message': False,
    ...                     'max_message_size': 5}, list_id='test.example.com')

Name of a stylet needs not to be unique system wide but must be unique 
within the level of its viewability.  For example, for a style having a 
domain level viewability, there should not be any style with domain level 
viewability within the same domain having same name as it.  Similarly, for 
a style having list­-specific viewability there shouldn't be a stylet within 
the same list having same name.  Same is the case with a stylet having 
system-wide viewability, i.e., we cannot have two system-wide stylets having 
same name. But stylets can have same name if they have different viewabilities 
just like we have registered three stylets having same name 'test_stylet' but 
different viewabilities.

    >>> try:
    ...     new_stylet = getUtility(IStyletManager).register(
    ...         'test_stylet', {'max_message_size': 2}, domain='example.com')
    ... except Exception as e:
    ...     print(e)
    A stylet with same name and viewability already exists.

But we can register a stylet having the name 'test_stylet but associated to 
some other domain.

    >>> try:
    ...     new_stylet = getUtility(IStyletManager).register(
    ...         'test_stylet', {'max_message_size': 2}, domain='example.org')
    ... except Exception as e:
    ...     print(e)
    ... else:
    ...     print('Registered successfully.')
    Registered successfully.


Stylet renaming
===============

A stylet can be renamed to have a new name.  The new name should also follow 
the existing rules for the naming of a stylet.

    >>> print(stylet.name)
    stylet
    >>> stylet.rename('changed_name')
    >>> print(stylet.name)
    changed_name


Immutability
============

A stylet can be made immutable.  Once set immutable it can't be edited by
anyone(even it can't be made mutable).

    >>> print(stylet.is_immutable)
    False
    >>> stylet.is_immutable = True
    >>> try:
    ...     stylet.advertised = False
    ... except Exception as e:
    ...     print(e)
    An immutable stylet cannot be changed.

An immutable can't be renamed as well.

    >>> try:
    ...     stylet.rename('no_change')
    ... except Exception as e:
    ...     print(e)
    An immutable stylet cannot be changed.


Attributes of a stylet
======================

All the styleable attributes for which a stylet defines a value can be 
accessed using the 'attributes' attribute.  Its a dict containning all 
the styleable attributes for which this stylet defines a value as key 
value pairs.

    >>> print(stylet.attributes == {'advertised': True,
    ...                             'send_goodbye_message': False,
    ...                             'max_message_size': 5})
    True
