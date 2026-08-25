from django.db import migrations


def season_start_year_for_date(date):
    """Seasons run from July through June (e.g. 24 July 2026 falls in the
    2026-2027 season)."""
    return date.year if date.month >= 7 else date.year - 1


def backfill_game_seasons(apps, schema_editor):
    Game = apps.get_model("matches", "Game")
    Season = apps.get_model("matches", "Season")

    for game in Game.objects.filter(season__isnull=True):
        start_year = season_start_year_for_date(game.date)
        season, _ = Season.objects.get_or_create(
            start_year=start_year, defaults={"end_year": start_year + 1}
        )
        game.season = season
        game.save(update_fields=["season"])


def noop(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0013_game_season'),
    ]

    operations = [
        migrations.RunPython(backfill_game_seasons, noop),
    ]
