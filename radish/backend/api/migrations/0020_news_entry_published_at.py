import django.utils.timezone
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('api', '0019_news_entry'),
    ]

    operations = [
        # Nur vorhandene Zeilen bekommen den Default, also den Zeitpunkt der Migration.
        migrations.AddField(
            model_name='newsentry',
            name='published_at',
            field=models.DateTimeField(default=django.utils.timezone.now),
            preserve_default=False,
        ),
    ]
