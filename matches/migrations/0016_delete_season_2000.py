from django.db import migrations


def delete_2000_season(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.filter(start_year=2000, end_year=2001).delete()


def recreate_2000_season(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.get_or_create(start_year=2000, end_year=2001)


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0015_game_season_required'),
    ]

    operations = [
        migrations.RunPython(delete_2000_season, recreate_2000_season),
    ]
