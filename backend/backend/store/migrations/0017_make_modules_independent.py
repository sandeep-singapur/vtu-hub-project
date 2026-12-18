from django.db import migrations, models


def merge_same_number_modules(apps, schema_editor):
    Module = apps.get_model('store', 'Module')
    Notes = apps.get_model('store', 'Notes')
    database = schema_editor.connection.alias
    numbers = Module.objects.using(database).values_list('module_number', flat=True).distinct()
    for number in numbers:
        matches = list(Module.objects.using(database).filter(module_number=number).order_by('pk'))
        if not matches:
            continue
        keeper = matches[0]
        for duplicate in matches[1:]:
            Notes.objects.using(database).filter(module_id=duplicate.pk).update(module_id=keeper.pk)
            duplicate.delete()


class Migration(migrations.Migration):
    dependencies = [('store', '0016_module_notes_module')]

    operations = [
        migrations.RunPython(merge_same_number_modules, migrations.RunPython.noop),
        migrations.RemoveConstraint(
            model_name='module',
            name='unique_subject_module_number',
        ),
        migrations.RemoveField(model_name='module', name='subject'),
        migrations.RemoveField(model_name='module', name='module_name'),
        migrations.RemoveField(model_name='module', name='description'),
        migrations.AddConstraint(
            model_name='module',
            constraint=models.UniqueConstraint(fields=('module_number',), name='unique_module_number'),
        ),
    ]
