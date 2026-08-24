# Generated manually to add the Assist -> Goal one-to-one link.

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('matches', '0005_assist_goal_delete_event'),
    ]

    operations = [
        migrations.AddField(
            model_name='assist',
            name='goal',
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='assist',
                to='matches.goal',
                null=True,
            ),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='assist',
            name='goal',
            field=models.OneToOneField(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='assist',
                to='matches.goal',
            ),
        ),
    ]
