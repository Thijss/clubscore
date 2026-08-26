from django.db import migrations, models
import django.db.models.deletion


def set_opponent_to_ares(apps, schema_editor):
    Game = apps.get_model("matches", "Game")
    Opponent = apps.get_model("matches", "Opponent")
    if not Game.objects.exists():
        return
    ares, _ = Opponent.objects.get_or_create(
        name="Amsterdamsche Footballclub Ares 1"
    )
    Game.objects.update(opponent_fk=ares.pk)


def noop_reverse(apps, schema_editor):
    pass


class Migration(migrations.Migration):

    dependencies = [
        ("matches", "0012_opponent_logo_charfield"),
    ]

    operations = [
        migrations.RenameField(
            model_name="game",
            old_name="opponent",
            new_name="opponent_name",
        ),
        migrations.AddField(
            model_name="game",
            name="opponent_fk",
            field=models.ForeignKey(
                to="matches.opponent",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="games",
                null=True,
            ),
        ),
        migrations.RunPython(set_opponent_to_ares, noop_reverse),
        migrations.RemoveField(
            model_name="game",
            name="opponent_name",
        ),
        migrations.RenameField(
            model_name="game",
            old_name="opponent_fk",
            new_name="opponent",
        ),
        migrations.AlterField(
            model_name="game",
            name="opponent",
            field=models.ForeignKey(
                to="matches.opponent",
                on_delete=django.db.models.deletion.PROTECT,
                related_name="games",
            ),
        ),
    ]
