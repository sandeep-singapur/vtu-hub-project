import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('store', '0004_branch_notes_subject_code_subject_subject_code_and_more'),
    ]

    operations = [
        migrations.AlterField(
            model_name='notes',
            name='uploaded_by',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.CASCADE,
                related_name='uploaded_notes',
                to='store.userinfo',
            ),
        ),
    ]
