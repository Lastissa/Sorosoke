from django.db import migrations, models
import django.db.models.deletion


STATES = (
    'Abia', 'Adamawa', 'Akwa Ibom', 'Anambra', 'Bauchi', 'Bayelsa',
    'Benue', 'Borno', 'Cross River', 'Delta', 'Ebonyi', 'Edo', 'Ekiti',
    'Enugu', 'Federal Capital Territory', 'Gombe', 'Imo', 'Jigawa',
    'Kaduna', 'Kano', 'Katsina', 'Kebbi', 'Kogi', 'Kwara', 'Lagos',
    'Nasarawa', 'Niger', 'Ogun', 'Ondo', 'Osun', 'Oyo', 'Plateau',
    'Rivers', 'Sokoto', 'Taraba', 'Yobe', 'Zamfara',
)

KWARA_LGAS = (
    'Asa', 'Baruten', 'Edu', 'Ekiti', 'Ifelodun', 'Ilorin East',
    'Ilorin South', 'Ilorin West', 'Irepodun', 'Isin', 'Kaiama', 'Moro',
    'Offa', 'Oke Ero', 'Oyun', 'Patigi',
)


def seed_locations(apps, schema_editor):
    State = apps.get_model('agencies', 'State')
    LocalGovernmentArea = apps.get_model('agencies', 'LocalGovernmentArea')
    database = schema_editor.connection.alias

    for name in STATES:
        State.objects.using(database).get_or_create(name=name)

    kwara = State.objects.using(database).get(name='Kwara')
    LocalGovernmentArea.objects.using(database).filter(
        state__isnull=True,
    ).update(state=kwara)
    for name in KWARA_LGAS:
        LocalGovernmentArea.objects.using(database).get_or_create(state=kwara, name=name)


class Migration(migrations.Migration):

    dependencies = [
        ('agencies', '0004_state_alter_localgovernmentarea_name_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_locations, migrations.RunPython.noop),
        migrations.AlterField(
            model_name='localgovernmentarea',
            name='state',
            field=models.ForeignKey(
                on_delete=django.db.models.deletion.PROTECT,
                related_name='local_government_areas',
                to='agencies.state',
            ),
        ),
    ]
