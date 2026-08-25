from django.db import migrations


def backfill_game_teams(apps, schema_editor):
    Team = apps.get_model("matches", "Team")
    Game = apps.get_model("matches", "Game")

    team = Team.objects.first()
    if team is None:
        return

    Game.objects.filter(team__isnull=True).update(team=team)


def noop_reverse(apps, schema_editor):
    # Backfilled data doesn't need to be undone; the field itself is removed
    # by reversing the preceding schema migration.
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0018_game_team'),
    ]

    operations = [
        migrations.RunPython(backfill_game_teams, noop_reverse),
    ]
