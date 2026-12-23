TRUE_VALUES = ("1", "true", "yes", "on")
FALSE_VALUES = ("0", "false", "no", "off")


def parse_flag(value, name: str) -> bool:
    """
    Parse a boolean configuration flag strictly
    :param value: bool, 0/1 or one of TRUE_VALUES/FALSE_VALUES (case-insensitive)
    :param name: setting name, used in the error message
    :return: bool
    :raises ValueError: on any other value, so a misspelled flag never silently disables TLS
    """
    flag = str(value).strip().lower()
    if flag in TRUE_VALUES:
        return True
    if flag in FALSE_VALUES:
        return False
    raise ValueError(
        "invalid {} value '{}'; use one of: {}".format(
            name, value, ", ".join(TRUE_VALUES + FALSE_VALUES)
        )
    )
