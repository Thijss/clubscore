from django.db import migrations


def create_2000_season(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.get_or_create(start_year=2000, end_year=2001)


def remove_2000_season(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.filter(start_year=2000, end_year=2001).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0011_default_seasons'),
    ]

    operations = [
        migrations.RunPython(create_2000_season, remove_2000_season),
    ]
