from django.db import migrations, models


class Migration(migrations.Migration):
    """Waffen, die indirekt feuern: ohne eigene Sichtlinie auf ein Feld, das ein Beobachter sieht."""

    dependencies = [
        ("api", "0010_weapon_requires_preparation"),
    ]

    operations = [
        migrations.AddField(
            model_name="weapon",
            name="indirect_fire",
            field=models.BooleanField(db_default=False, default=False),
        ),
    ]
