from django.db import migrations, models


OLD_CONSTRAINTS = (
    'unique_category_agency_area',
    'unique_category_agency_nationwide',
    'unique_category_agency_state',
)


def merge_legacy_scopes(apps, schema_editor):
    CategoryAgencyMapping = apps.get_model('reports', 'CategoryAgencyMapping')
    database = schema_editor.connection.alias
    groups = {}

    mappings = list(
        CategoryAgencyMapping.objects.using(database).order_by('pk'),
    )
    for mapping in mappings:
        key = (mapping.category_id, mapping.agency_id)
        group = groups.setdefault(key, {
            'primary': mapping,
            'states': set(),
            'areas': set(),
            'nationwide': False,
            'duplicates': [],
        })
        if mapping.pk != group['primary'].pk:
            group['duplicates'].append(mapping.pk)

        if mapping.area_id:
            group['areas'].add(mapping.area_id)
        elif mapping.state_id:
            group['states'].add(mapping.state_id)
        else:
            group['nationwide'] = True

    for group in groups.values():
        if not group['nationwide']:
            primary = group['primary']
            primary.states.add(*group['states'])
            primary.areas.add(*group['areas'])
        if group['duplicates']:
            CategoryAgencyMapping.objects.using(database).filter(
                pk__in=group['duplicates'],
            ).delete()


def restore_legacy_scopes(apps, schema_editor):
    CategoryAgencyMapping = apps.get_model('reports', 'CategoryAgencyMapping')
    LocalGovernmentArea = apps.get_model('agencies', 'LocalGovernmentArea')
    database = schema_editor.connection.alias

    mappings = list(
        CategoryAgencyMapping.objects.using(database).order_by('pk'),
    )
    for mapping in mappings:
        scopes = [
            ('state', state_id)
            for state_id in mapping.states.values_list('pk', flat=True)
        ]
        scopes.extend(
            ('area', area_id)
            for area_id in mapping.areas.values_list('pk', flat=True)
        )
        if not scopes:
            scopes = [(None, None)]

        first_scope, first_id = scopes[0]
        if first_scope == 'state':
            mapping.state_id, mapping.area_id = first_id, None
        elif first_scope == 'area':
            mapping.area_id = first_id
            mapping.state_id = LocalGovernmentArea.objects.using(database).get(
                pk=first_id,
            ).state_id
        else:
            mapping.state_id = mapping.area_id = None
        mapping.save(using=database, update_fields=['state', 'area'])

        for scope, scope_id in scopes[1:]:
            if scope == 'state':
                state_id, area_id = scope_id, None
            else:
                area_id = scope_id
                state_id = LocalGovernmentArea.objects.using(database).get(
                    pk=scope_id,
                ).state_id
            CategoryAgencyMapping.objects.using(database).create(
                category_id=mapping.category_id,
                agency_id=mapping.agency_id,
                state_id=state_id,
                area_id=area_id,
            )


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0004_seed_default_report_categories'),
    ]

    operations = [
        migrations.AddField(
            model_name='categoryagencymapping',
            name='states',
            field=models.ManyToManyField(
                blank=True,
                help_text='Each selected state includes all of its local government areas.',
                related_name='category_agency_mappings',
                to='agencies.state',
            ),
        ),
        migrations.AddField(
            model_name='categoryagencymapping',
            name='areas',
            field=models.ManyToManyField(
                blank=True,
                help_text='Selected LGAs add coverage beyond any selected whole states.',
                related_name='category_mappings',
                to='agencies.localgovernmentarea',
            ),
        ),
        migrations.RunPython(merge_legacy_scopes, restore_legacy_scopes),
        migrations.RemoveConstraint(
            model_name='categoryagencymapping',
            name=OLD_CONSTRAINTS[0],
        ),
        migrations.RemoveConstraint(
            model_name='categoryagencymapping',
            name=OLD_CONSTRAINTS[1],
        ),
        migrations.RemoveConstraint(
            model_name='categoryagencymapping',
            name=OLD_CONSTRAINTS[2],
        ),
        migrations.RemoveField(
            model_name='categoryagencymapping',
            name='state',
        ),
        migrations.RemoveField(
            model_name='categoryagencymapping',
            name='area',
        ),
        migrations.AddConstraint(
            model_name='categoryagencymapping',
            constraint=models.UniqueConstraint(
                fields=('category', 'agency'),
                name='unique_category_agency_mapping',
            ),
        ),
    ]
