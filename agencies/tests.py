from django.core.exceptions import ValidationError
from django.test import TestCase
from django.urls import reverse

from accounts.models import AgencyClaimRequest
from agencies.models import Agency, LocalGovernmentArea, State
from reports.models import Category, CategoryAgencyMapping


class NigerianLocationSeedTests(TestCase):
    def test_state_list_includes_nigeria_and_kwara_lgas(self):
        kwara = State.objects.get(name='Kwara')

        self.assertTrue(State.objects.filter(name='Lagos').exists())
        self.assertTrue(State.objects.filter(name='Federal Capital Territory').exists())
        self.assertEqual(kwara.local_government_areas.count(), 16)

    def test_default_report_categories_are_available(self):
        self.assertSetEqual(
            set(Category.objects.values_list('slug', flat=True)),
            {
                'pothole-and-bad-road',
                'blocked-drainage',
                'dump-site',
                'street-light',
                'flooding',
                'other',
            },
        )


class AgencyHierarchyTests(TestCase):
    def test_category_exposes_hierarchical_name_and_ancestors(self):
        parent = Category.objects.create(name='Waste', slug='waste', icon='waste')
        child = Category.objects.create(
            name='Illegal dumping',
            slug='illegal-dumping',
            icon='dump',
            parent=parent,
        )

        self.assertEqual(child.full_name, 'Waste / Illegal dumping')
        self.assertEqual(child.get_ancestors(), [child, parent])

    def test_category_rejects_parent_cycles(self):
        parent = Category.objects.create(name='Public works', slug='public-works', icon='works')
        child = Category.objects.create(
            name='Roads',
            slug='roads',
            icon='road',
            parent=parent,
        )
        parent.parent = child

        with self.assertRaises(ValidationError):
            parent.full_clean()

    def test_multiple_agencies_can_map_to_same_category_and_area(self):
        category = Category.objects.create(name='Waste', slug='waste', icon='waste')
        state = State.objects.create(name='Test State')
        area = LocalGovernmentArea.objects.create(name='Test LGA', state=state)
        first = Agency.objects.create(name='First Waste Office', slug='first-waste-office')
        second = Agency.objects.create(name='Second Waste Office', slug='second-waste-office')

        first_mapping = CategoryAgencyMapping.objects.create(category=category, agency=first)
        second_mapping = CategoryAgencyMapping.objects.create(category=category, agency=second)
        first_mapping.areas.add(area)
        second_mapping.areas.add(area)

        self.assertEqual(
            CategoryAgencyMapping.objects.filter(category=category, areas=area).count(),
            2,
        )

    def test_agency_cannot_be_its_own_ancestor(self):
        parent = Agency.objects.create(name='Waste Authority', slug='waste-authority')
        child = Agency.objects.create(
            name='District Waste Office',
            slug='district-waste-office',
            parent=parent,
        )
        parent.parent = child

        with self.assertRaises(ValidationError):
            parent.full_clean()


class AgencyClaimPageTests(TestCase):
    def setUp(self):
        self.agency = Agency.objects.create(
            name='Kwara Waste Management',
            slug='kwara-waste-management',
            official_email='office@example.gov.ng',
        )
        self.url = reverse('agency_claim')

    def test_claim_page_explains_name_description_and_note(self):
        response = self.client.get(self.url)

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'reserves the right to determine the final name')
        self.assertContains(response, 'description is required')
        self.assertContains(response, 'note is only for additional information')

    def test_description_is_required(self):
        response = self.client.post(self.url, {
            'agency': self.agency.pk,
            'email': 'staff@example.gov.ng',
            'description': '   ',
            'note': '',
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(AgencyClaimRequest.objects.exists())
        self.assertContains(response, 'This field is required')

    def test_claim_submission_saves_required_description_and_optional_note(self):
        response = self.client.post(self.url, {
            'agency': self.agency.pk,
            'email': 'Staff@Example.gov.ng',
            'description': 'We manage waste collection across the district.',
            'note': 'Please contact our public liaison office.',
        })

        claim = AgencyClaimRequest.objects.get()
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'submitted for administrator review')
        self.assertEqual(claim.agency, self.agency)
        self.assertEqual(claim.entered_email, 'staff@example.gov.ng')
        self.assertEqual(claim.description, 'We manage waste collection across the district.')
        self.assertEqual(claim.note, 'Please contact our public liaison office.')
        self.assertEqual(claim.status, AgencyClaimRequest.Status.RECEIVED)

    def test_claim_submission_accepts_an_empty_optional_note(self):
        response = self.client.post(self.url, {
            'agency': self.agency.pk,
            'email': 'staff@example.gov.ng',
            'description': 'We manage waste collection across the district.',
        })

        self.assertEqual(response.status_code, 200)
        claim = AgencyClaimRequest.objects.get()
        self.assertEqual(claim.note, '')
