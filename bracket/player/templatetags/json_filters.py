from django import template
import json
from django.core.serializers.json import DjangoJSONEncoder
from django.utils.safestring import mark_safe

register = template.Library()

@register.filter(name='json')
def json_filter(value):
    """Convert a value to JSON string and mark it as safe"""
    return mark_safe(json.dumps(value, cls=DjangoJSONEncoder))