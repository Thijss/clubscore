from django.db import migrations


def backfill_game_players(apps, schema_editor):
    Game = apps.get_model("matches", "Game")
    Player = apps.get_model("matches", "Player")
    for game in Game.objects.all():
        if not game.players.exists():
            game.players.set(Player.objects.filter(team_id=game.team_id))


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0009_game_players'),
    ]

    operations = [
        migrations.RunPython(backfill_game_players, noop_reverse),
    ]
