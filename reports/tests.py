import json
from unittest.mock import Mock, patch

from django.test import TestCase
from django.urls import reverse

from accounts.models import User
from agencies.models import Agency, LocalGovernmentArea, State
from reports.models import Category, CategoryAgencyMapping, Report
from reports.triage import (
    _call_openrouter,
    _eligible_agencies,
    _fallback_agency,
    _matching_mappings,
)


class CategoryAgencyRoutingTests(TestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(
            email='citizen@example.com',
            full_name='Citizen',
            password='test-password',
            email_verified=True,
        )
        self.state = State.objects.create(name='Routing Test State')
        self.other_state = State.objects.create(name='Other Test State')
        self.area = LocalGovernmentArea.objects.create(
            name='Routing Test LGA',
            state=self.state,
        )
        self.parent_category = Category.objects.create(
            name='Waste',
            slug='waste',
            icon='waste',
        )
        self.category = Category.objects.create(
            name='Illegal dumping',
            slug='illegal-dumping',
            icon='dump',
            parent=self.parent_category,
        )
        self.report = Report.objects.create(
            reporter=self.reporter,
            category=self.category,
            state=self.state,
            area=self.area,
        )

    def create_verified_agency(self, name, slug):
        return Agency.objects.create(
            name=name,
            slug=slug,
            status=Agency.Status.VERIFIED,
        )

    def create_mapping(self, category, agency, states=(), areas=()):
        mapping = CategoryAgencyMapping.objects.create(category=category, agency=agency)
        if states:
            mapping.states.add(*states)
        if areas:
            mapping.areas.add(*areas)
        return mapping

    def test_parent_category_mapping_applies_to_leaf_report(self):
        agency = self.create_verified_agency('Waste Authority', 'waste-authority')
        self.create_mapping(
            category=self.parent_category,
            agency=agency,
            areas=(self.area,),
        )

        self.assertEqual(_fallback_agency(self.report), agency)
        self.assertEqual(list(_eligible_agencies(self.report)), [agency])

    def test_ambiguous_mapping_does_not_choose_an_arbitrary_agency(self):
        first = self.create_verified_agency('First Waste Office', 'first-waste-office')
        second = self.create_verified_agency('Second Waste Office', 'second-waste-office')
        self.create_mapping(
            category=self.category,
            agency=first,
            areas=(self.area,),
        )
        self.create_mapping(
            category=self.category,
            agency=second,
            areas=(self.area,),
        )

        self.assertIsNone(_fallback_agency(self.report))
        self.assertCountEqual(_eligible_agencies(self.report), [first, second])

    def test_area_specific_mapping_takes_precedence_over_default_mapping(self):
        area_agency = self.create_verified_agency('Area Waste Office', 'area-waste-office')
        state_agency = self.create_verified_agency('State Waste Office', 'state-waste-office')
        nationwide_agency = self.create_verified_agency(
            'Nationwide Waste Office',
            'nationwide-waste-office',
        )
        self.create_mapping(
            category=self.category,
            agency=area_agency,
            areas=(self.area,),
        )
        self.create_mapping(
            category=self.category,
            agency=state_agency,
            states=(self.state,),
        )
        self.create_mapping(
            category=self.category,
            agency=nationwide_agency,
        )

        self.assertEqual(_fallback_agency(self.report), area_agency)

    def test_state_mapping_precedes_nationwide_mapping(self):
        state_agency = self.create_verified_agency('State Road Office', 'state-road-office')
        nationwide_agency = self.create_verified_agency(
            'Nationwide Road Office',
            'nationwide-road-office',
        )
        self.create_mapping(
            category=self.category,
            agency=state_agency,
            states=(self.state,),
        )
        self.create_mapping(
            category=self.category,
            agency=nationwide_agency,
        )

        self.report.area = None
        self.report.save(update_fields=['area'])
        self.assertEqual(_fallback_agency(self.report), state_agency)

    def test_nationwide_mapping_applies_when_no_state_mapping_matches(self):
        agency = self.create_verified_agency('National Office', 'national-office')
        self.create_mapping(category=self.category, agency=agency)

        self.report.state = self.other_state
        self.report.area = None
        self.report.save(update_fields=['state', 'area'])
        self.assertEqual(_fallback_agency(self.report), agency)

    def test_one_mapping_covers_multiple_states_and_lgas(self):
        agency = self.create_verified_agency('Regional Waste Office', 'regional-waste-office')
        third_state = State.objects.create(name='Third Test State')
        fourth_state = State.objects.create(name='Fourth Test State')
        other_area = LocalGovernmentArea.objects.create(
            name='Other State LGA',
            state=self.other_state,
        )
        third_area = LocalGovernmentArea.objects.create(
            name='Third State LGA',
            state=third_state,
        )
        fourth_area = LocalGovernmentArea.objects.create(
            name='Fourth State LGA',
            state=fourth_state,
        )
        self.create_mapping(
            self.category,
            agency,
            states=(self.state, self.other_state),
            areas=(third_area, fourth_area),
        )

        self.assertEqual(_fallback_agency(self.report), agency)
        self.report.state = self.other_state
        self.report.area = other_area
        self.report.save(update_fields=['state', 'area'])
        self.assertEqual(_fallback_agency(self.report), agency)
        self.report.state = third_state
        self.report.area = third_area
        self.report.save(update_fields=['state', 'area'])
        self.assertEqual(_fallback_agency(self.report), agency)
        self.report.state = fourth_state
        self.report.area = fourth_area
        self.report.save(update_fields=['state', 'area'])
        self.assertEqual(_fallback_agency(self.report), agency)

    @patch('reports.triage.requests.post')
    def test_ai_receives_hierarchical_categories_and_mapped_agency_descriptions(self, post):
        organization = self.create_verified_agency('Waste Authority', 'waste-authority')
        agency = Agency.objects.create(
            name='District Waste Office',
            slug='district-waste-office',
            status=Agency.Status.VERIFIED,
            parent=organization,
            description='Coordinates waste collection in the district.',
        )
        self.create_mapping(
            category=self.parent_category,
            agency=agency,
            areas=(self.area,),
        )
        unrelated_category = Category.objects.create(
            name='Roads',
            slug='roads',
            icon='road',
        )
        unrelated_agency = self.create_verified_agency('Road Office', 'road-office')
        self.create_mapping(
            category=unrelated_category,
            agency=unrelated_agency,
            areas=(self.area,),
        )
        unmapped_agency = self.create_verified_agency('Unmapped Office', 'unmapped-office')
        response = Mock()
        response.json.return_value = {'choices': [{'message': {'content': '{}'}}]}
        post.return_value = response

        _call_openrouter(self.report, 'test-model')

        request_payload = post.call_args.kwargs['json']
        user_payload = json.loads(request_payload['messages'][1]['content'][0]['text'])
        self.assertEqual(user_payload['report']['state'], self.state.name)
        self.assertEqual(user_payload['report']['area'], self.area.name)
        categories_by_slug = {
            item['slug']: item['name']
            for item in user_payload['allowed_categories']
        }
        self.assertEqual(categories_by_slug['illegal-dumping'], 'Waste / Illegal dumping')
        self.assertEqual(categories_by_slug['roads'], 'Roads')
        agencies_by_id = {item['id']: item for item in user_payload['allowed_agencies']}
        self.assertEqual(
            agencies_by_id[agency.pk],
            {
                'id': agency.pk,
                'name': 'District Waste Office',
                'description': 'Coordinates waste collection in the district.',
                'parent_agency': 'Waste Authority',
                'responsibilities': ['Waste'],
                'coverage': [f'{self.area.name}, {self.state.name}'],
            },
        )
        self.assertIn(unrelated_agency.pk, agencies_by_id)
        self.assertNotIn(unmapped_agency.pk, agencies_by_id)


class ReportLocationFormTests(TestCase):
    def setUp(self):
        self.reporter = User.objects.create_user(
            email='location-citizen@example.com',
            full_name='Citizen',
            password='test-password',
            email_verified=True,
        )
        self.client.force_login(self.reporter)
        self.state = State.objects.create(name='Location Test State')
        self.other_state = State.objects.create(name='Another Test State')
        self.area = LocalGovernmentArea.objects.create(
            name='Location Test LGA',
            state=self.state,
        )
        self.category = Category.objects.create(
            name='Road damage',
            slug='road-damage',
            icon='road',
        )
        self.url = reverse('report_create')

    def test_report_form_lists_states_and_state_linked_lgas(self):
        response = self.client.get(self.url)

        self.assertContains(response, 'Location Test State')
        self.assertContains(response, f'data-state-id="{self.state.pk}"')
        self.assertContains(response, 'Pothole and bad road')

    @patch('reports.views.send_report_created_email')
    @patch('reports.views.start_triage')
    def test_report_saves_selected_state_and_lga(self, start_triage, send_email):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(self.url, {
                'category': self.category.pk,
                'state': self.state.pk,
                'area': self.area.pk,
                'description': 'A damaged road.',
            })

        report = Report.objects.get()
        self.assertRedirects(
            response,
            reverse('report_detail', kwargs={'client_id': report.client_id}),
        )
        self.assertEqual(report.state, self.state)
        self.assertEqual(report.area, self.area)
        send_email.assert_called_once()
        start_triage.assert_called_once_with(report.pk)

    def test_report_rejects_an_lga_from_another_state(self):
        other_area = LocalGovernmentArea.objects.create(
            name='Other State LGA',
            state=self.other_state,
        )
        response = self.client.post(self.url, {
            'category': self.category.pk,
            'state': self.state.pk,
            'area': other_area.pk,
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Report.objects.exists())
        self.assertContains(response, 'Choose an LGA that belongs to the selected state.')

    def test_report_requires_a_state(self):
        response = self.client.post(self.url, {
            'category': self.category.pk,
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Report.objects.exists())
        self.assertContains(response, 'Choose a state.')

    def test_report_requires_a_category(self):
        response = self.client.post(self.url, {
            'state': self.state.pk,
        })

        self.assertEqual(response.status_code, 200)
        self.assertFalse(Report.objects.exists())
        self.assertContains(response, 'Choose a report category.')

    @patch('reports.views.send_report_created_email')
    @patch('reports.views.start_triage')
    def test_htmx_report_submission_returns_success_redirect(self, start_triage, send_email):
        with self.captureOnCommitCallbacks(execute=True):
            response = self.client.post(
                self.url,
                {
                    'category': self.category.pk,
                    'state': self.state.pk,
                    'area': self.area.pk,
                    'description': 'A damaged road.',
                },
                HTTP_HX_REQUEST='true',
            )

        report = Report.objects.get()
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response['HX-Redirect'],
            reverse('report_detail', kwargs={'client_id': report.client_id}),
        )
        send_email.assert_called_once()
        start_triage.assert_called_once_with(report.pk)
