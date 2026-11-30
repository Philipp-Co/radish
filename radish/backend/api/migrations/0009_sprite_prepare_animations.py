from django.db import migrations, models


class Migration(migrations.Migration):
    """Aufbau und Abbau als freiwillige Animationen eines Einheitenbildes."""

    dependencies = [
        ("api", "0008_weapon_restrictions"),
    ]

    operations = [
        migrations.AlterField(
            model_name="unitspriteatlas",
            name="animation",
            field=models.CharField(
                choices=[
                    ("turn", "Drehen"),
                    ("aim", "Zielen"),
                    ("move", "Ziehen"),
                    ("fire", "Schiessen"),
                    ("destroyed", "Zerstoert"),
                    ("prepare", "Aufbauen"),
                    ("unprepare", "Abbauen"),
                ],
                max_length=16,
            ),
        ),
    ]
