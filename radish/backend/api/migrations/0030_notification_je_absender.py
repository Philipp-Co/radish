from django.db import migrations, models


class Migration(migrations.Migration):
    # Legt die Tabelle neu an, statt sie zu aendern: wartende Hinweise sind fertige
    # Saetze statt JSON, und je Absender koennen es mehrere sein. Sie gehen verloren.

    dependencies = [
        ('api', '0029_forum_attachment'),
    ]

    operations = [
        migrations.DeleteModel(name='Notification'),
        migrations.CreateModel(
            name='Notification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('sender', models.TextField()),
                ('receiver', models.BigIntegerField()),
                ('valid_until', models.DateTimeField()),
                ('payload', models.TextField()),
            ],
            options={
                'db_table': 'notifications_notification',
                'indexes': [models.Index(fields=['valid_until'], name='notification_valid_until_idx')],
                'constraints': [models.UniqueConstraint(fields=('receiver', 'sender'), name='notification_unique_sender')],
            },
        ),
    ]
