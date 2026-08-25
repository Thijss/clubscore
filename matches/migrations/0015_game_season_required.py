from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0014_backfill_game_seasons'),
    ]

    operations = [
        migrations.AlterField(
            model_name='game',
            name='season',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='games',
                to='matches.season',
            ),
        ),
    ]
