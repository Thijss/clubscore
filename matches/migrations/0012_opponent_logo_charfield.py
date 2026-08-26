from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0011_opponent'),
    ]

    operations = [
        migrations.AlterField(
            model_name='opponent',
            name='logo',
            field=models.CharField(
                blank=True,
                default='',
                max_length=255,
                help_text='Path relative to the static root, e.g. assets/team_logos/DES.png',
            ),
            preserve_default=False,
        ),
    ]
