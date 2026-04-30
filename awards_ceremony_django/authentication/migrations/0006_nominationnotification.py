# Generated manually for NominationNotification model

from django.db import migrations, models
import django.db.models.deletion
import django.utils.timezone


class Migration(migrations.Migration):

    dependencies = [
        ('nominations', '0008_nomination_field_updates'),
        ('authentication', '0005_alter_userprofile_role'),
    ]

    operations = [
        migrations.CreateModel(
            name='NominationNotification',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('notification_type', models.CharField(choices=[('status_update', 'Status Update'), ('feedback_received', 'Feedback Received'), ('document_request', 'Document Request'), ('reminder', 'Reminder'), ('decision', 'Final Decision')], max_length=20)),
                ('title', models.CharField(max_length=200)),
                ('message', models.TextField()),
                ('is_read', models.BooleanField(default=False)),
                ('created_at', models.DateTimeField(auto_now_add=True)),
                ('read_at', models.DateTimeField(blank=True, null=True)),
                ('nomination', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='notifications', to='nominations.nomination')),
                ('user', models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='nomination_notifications', to='auth.user')),
            ],
            options={
                'ordering': ['-created_at'],
            },
        ),
        migrations.AlterModelOptions(
            name='fileupload',
            options={},
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='file_id',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='file_path',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='file_type',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='mime_type',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='original_filename',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='review_notes',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='reviewed_at',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='reviewed_by',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='status',
        ),
        migrations.RemoveField(
            model_name='fileupload',
            name='uploaded_at',
        ),
        migrations.AddField(
            model_name='fileupload',
            name='description',
            field=models.TextField(blank=True),
        ),
        migrations.AddField(
            model_name='fileupload',
            name='file',
            field=models.FileField(default='', upload_to='uploads/'),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='fileupload',
            name='filename',
            field=models.CharField(default='', max_length=255),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='fileupload',
            name='file_size',
            field=models.IntegerField(default=0),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='fileupload',
            name='file_type',
            field=models.CharField(default='', max_length=50),
            preserve_default=False,
        ),
        migrations.AddField(
            model_name='fileupload',
            name='uploaded_at',
            field=models.DateTimeField(auto_now_add=True, default=django.utils.timezone.now),
            preserve_default=False,
        ),
        migrations.AlterField(
            model_name='fileupload',
            name='user',
            field=models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name='file_uploads', to='auth.user'),
        ),
    ] 