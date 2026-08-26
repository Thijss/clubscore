from django.db import migrations


def remove_editors_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.filter(name="editors").delete()


def recreate_editors_group(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    Group.objects.get_or_create(name="editors")


class Migration(migrations.Migration):

    dependencies = [
        ("matches", "0005_rename_team_userpreferences_edit_team_and_more"),
    ]

    operations = [
        migrations.RunPython(remove_editors_group, recreate_editors_group),
    ]
