from django.db import migrations, models


def copy_usernames(apps, schema_editor):
    Notes = apps.get_model('store', 'Notes')
    userinfo = apps.get_model('store', 'userinfo')

    for note in Notes.objects.all().iterator():
        uploaded_by_id = getattr(note, 'uploaded_by_id', None)
        if uploaded_by_id:
            username = userinfo.objects.filter(pk=uploaded_by_id).values_list('username', flat=True).first()
            if username:
                Notes.objects.filter(pk=note.pk).update(uploaded_by_name=username)


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0005_alter_notes_uploaded_by'),
    ]

    operations = [
        migrations.AddField(
            model_name='notes',
            name='uploaded_by_name',
            field=models.CharField(default='', max_length=100),
        ),
        migrations.RunPython(copy_usernames, migrations.RunPython.noop),
        migrations.RemoveField(
            model_name='notes',
            name='uploaded_by',
        ),
        migrations.RenameField(
            model_name='notes',
            old_name='uploaded_by_name',
            new_name='uploaded_by',
        ),
    ]
