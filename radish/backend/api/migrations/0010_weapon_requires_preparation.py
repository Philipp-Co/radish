from django.db import migrations, models


class Migration(migrations.Migration):
    """Waffen, die nur feuern, wenn ihre Einheit vorbereitet ist."""

    dependencies = [
        ("api", "0009_sprite_prepare_animations"),
    ]

    operations = [
        migrations.AddField(
            model_name="weapon",
            name="requires_preparation",
            field=models.BooleanField(db_default=False, default=False),
        ),
    ]
