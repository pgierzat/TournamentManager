from django import template

register = template.Library()


@register.filter
def enumerate_items(sequence):
    """Return an enumerated version of a sequence"""
    return __builtins__["enumerate"](sequence)


@register.filter
def team_exists(team_id, teams_queryset):
    """Check if a team ID exists in the teams queryset"""
    if team_id is None:
        return False
    try:
        team_id = int(team_id)
        for team in teams_queryset:
            if team.team.id == team_id:
                return True
        return False
    except (ValueError, TypeError):
        return False


@register.filter
def dict_has_key_prefix(dictionary, prefix):
    """Check if a dictionary has any keys starting with the given prefix"""
    if not dictionary:
        return False
    return any(key.startswith(prefix) for key in dictionary.keys())


@register.filter
def replace(value, arg):
    """Replace one string with another in a given value"""
    old, new = arg.split(":")
    return value.replace(old, new)
