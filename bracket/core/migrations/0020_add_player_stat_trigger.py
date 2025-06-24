from django.db import migrations

def load_sql_file(schema_editor, filepath):
    with open(filepath, "r") as file:
        sql = file.read()
        schema_editor.execute(sql)

def apply_aggregation_setup(apps, schema_editor):
    load_sql_file(schema_editor, "core/sql/aggregation_tables.sql")
    load_sql_file(schema_editor, "core/sql/triggers.sql")

class Migration(migrations.Migration):

    dependencies = [
        ('core', '0019_rename_team_teamstategame_tournament_team_and_more'),
    ]

    operations = [
        migrations.RunPython(apply_aggregation_setup),
    ]
