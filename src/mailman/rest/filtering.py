"""Helpers for building SQLAlchemy filters from query parameters."""

from public import public


OPERATORS = ("eq", "ne", "like", "in")
ALLOWED_FIELDS = {"list_id", "list_name", "advertised", "mail_host"}


@public
def build_filters(
        model, query_params, *, ignored_fields=(), field_aliases=None):
    """Build SQLAlchemy expressions from API query parameters.

    :param model: SQLAlchemy model class.
    :param query_params: Mapping of query-string parameters.
    :param ignored_fields: Fields that should not be interpreted as filters.
    :param field_aliases:
        Mapping from API field names to model attribute names.
    :return: list of SQLAlchemy expressions.
    :raises ValueError:
        for unknown fields, malformed values, or bad operators.
    """
    ignored_fields = set(ignored_fields)
    field_aliases = field_aliases or {}
    expressions = []
    for field_name, raw_value in query_params.items():
        if field_name in ignored_fields:
            continue
        if field_name not in ALLOWED_FIELDS:
            raise ValueError('Invalid filter field: {}'.format(field_name))
        model_field_name = field_aliases.get(field_name, field_name)
        column = getattr(model, model_field_name, None)
        if column is None:
            raise ValueError('Invalid filter field: {}'.format(field_name))
        operator, value = _parse_operator_and_value(field_name, raw_value)
        if operator == "eq":
            coerced_value = _coerce_scalar_value(column, field_name, value)
            expressions.append(column == coerced_value)
        elif operator == "ne":
            coerced_value = _coerce_scalar_value(column, field_name, value)
            expressions.append(column != coerced_value)
        elif operator == "like":
            expressions.append(column.like('%{}%'.format(value)))
        elif operator == "in":
            expressions.append(column.in_([
                _coerce_scalar_value(column, field_name, item)
                for item in _parse_in_values(field_name, value)
            ]))
        else:
            raise ValueError('Unsupported operator for {}: {}'.format(
                field_name, operator))
    return expressions


def _parse_operator_and_value(field_name, raw_value):
    if not isinstance(raw_value, str):
        raise ValueError('Malformed filter value for {}: {}'.format(
            field_name, raw_value))
    operator, sep, value = raw_value.partition(':')
    if sep != ':':
        raise ValueError(
            'Malformed filter value for {}: expected operator:value'.format(
                field_name))
    if operator not in OPERATORS:
        raise ValueError('Invalid filter operator for {}: {}'.format(
            field_name, operator))
    return operator, value


def _parse_in_values(field_name, value):
    values = [item for item in value.split(',') if item != '']
    if len(values) == 0:
        raise ValueError(
            'Invalid "in" filter value for {}: expected comma-separated '
            'values'.format(field_name))
    return values


def _coerce_scalar_value(column, field_name, value):
    python_type = _python_type(column)
    if python_type is None:
        return value
    if python_type is bool:
        normalized = value.lower()
        if normalized in ("1", "true", "yes", "on"):
            return True
        if normalized in ("0", "false", "no", "off"):
            return False
        raise ValueError(
            'Invalid boolean filter value for {}: {}'.format(
                field_name, value))
    return value


def _python_type(column):
    try:
        return column.property.columns[0].type.python_type
    except (AttributeError, IndexError, NotImplementedError):
        return None
