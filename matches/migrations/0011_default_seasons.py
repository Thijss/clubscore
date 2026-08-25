from django.db import migrations

START_YEAR = 2026
NUMBER_OF_SEASONS = 10


def create_default_seasons(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.bulk_create(
        [
            Season(start_year=START_YEAR + offset, end_year=START_YEAR + offset + 1)
            for offset in range(NUMBER_OF_SEASONS)
        ]
    )


def remove_default_seasons(apps, schema_editor):
    Season = apps.get_model("matches", "Season")
    Season.objects.filter(
        start_year__gte=START_YEAR,
        start_year__lt=START_YEAR + NUMBER_OF_SEASONS,
    ).delete()


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0010_season'),
    ]

    operations = [
        migrations.RunPython(create_default_seasons, remove_default_seasons),
    ]
