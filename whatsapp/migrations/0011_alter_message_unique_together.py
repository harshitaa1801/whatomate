# Generated migration file

from django.db import migrations


class Migration(migrations.Migration):

    dependencies = [
        ('whatsapp', '0010_message_status_message_whatsapp_me_status_e526fc_idx'),
    ]

    operations = [
        migrations.AlterUniqueTogether(
            name='message',
            unique_together={('session', 'msg_id')},
        ),
    ]
