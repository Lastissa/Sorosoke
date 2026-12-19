from django.db import migrations


CATEGORIES = (
    ('Pothole and bad road', 'pothole-and-bad-road', 'road'),
    ('Blocked drainage', 'blocked-drainage', 'droplet'),
    ('Dump site', 'dump-site', 'trash'),
    ('Street light', 'street-light', 'lightbulb'),
    ('Flooding', 'flooding', 'waves'),
    ('Other', 'other', 'grid'),
)


def seed_categories(apps, schema_editor):
    Category = apps.get_model('reports', 'Category')
    database = schema_editor.connection.alias
    categories = Category.objects.using(database)

    for name, slug, icon in CATEGORIES:
        if not categories.filter(name=name).exists() and not categories.filter(slug=slug).exists():
            categories.create(name=name, slug=slug, icon=icon)


class Migration(migrations.Migration):

    dependencies = [
        ('reports', '0003_remove_categoryagencymapping_unique_category_agency_default_and_more'),
    ]

    operations = [
        migrations.RunPython(seed_categories, migrations.RunPython.noop),
    ]
