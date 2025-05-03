from django import forms
from core.models import TeamPlayer

class TeamRoleForm(forms.Form):
    role = forms.ChoiceField(
        choices=TeamPlayer.TEAM_ROLES,
        label="", 
        widget=forms.Select(attrs={"onchange": "this.form.submit();"})
    )
    player_id = forms.IntegerField(widget=forms.HiddenInput())

    def __init__(self, *args, role="member", player_id=None, **kwargs):
        kwargs.setdefault("initial", {})["role"] = role
        if player_id is not None:
            kwargs["initial"]["player_id"] = player_id
        super().__init__(*args, **kwargs)
