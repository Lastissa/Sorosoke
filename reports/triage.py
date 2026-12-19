"""AI triage and fallback routing for citizen reports."""

import base64
import io
import json
import logging
import threading
from math import asin, cos, radians, sin, sqrt

import requests
from django.conf import settings
from django.db import transaction
from django.utils import timezone
from PIL import Image

from agencies.models import Agency
from reports.models import Category, CategoryAgencyMapping, Report, TriageResult
from reports.services import change_status
from SERVICE_INTERNAL.email import send_agency_report_email

logger = logging.getLogger(__name__)


TRIAGE_SYSTEM_PROMPT = """You triage SOROSOKE citizen reports.
Analyse the report text and photo. Return only one JSON object with exactly:
language_detected, category_slug, severity, agency_id, confidence, needs_details,
question_for_citizen, summary.
severity must be low, medium, urgent or hazard.
category_slug and agency_id must come from allowed values or be null. Choose an
agency only from the provided candidates and use its description and coverage.
confidence is 0 to 1. summary is a formal English complaint.
"""


def _distance_metres(first, second):
    """Return the great-circle distance in metres for two latitude/longitude points."""
    lat1, lon1 = radians(float(first[0])), radians(float(first[1]))
    lat2, lon2 = radians(float(second[0])), radians(float(second[1]))
    hav = sin((lat2 - lat1) / 2) ** 2 + cos(lat1) * cos(lat2) * sin((lon2 - lon1) / 2) ** 2
    return 6371000 * 2 * asin(sqrt(hav))


def _photo_data_url(report):
    """Resize the first report photo and return a base64 data URL."""
    photo = report.media.filter(kind='report').first()
    if not photo:
        return None
    try:
        with Image.open(photo.image.path) as image:
            image.thumbnail((1024, 1024))
            if image.mode not in ('RGB', 'L'):
                image = image.convert('RGB')
            output = io.BytesIO()
            image_format = 'JPEG' if image.format != 'PNG' else 'PNG'
            image.save(output, format=image_format, quality=82)
            mime = 'image/jpeg' if image_format == 'JPEG' else 'image/png'
            return f'data:{mime};base64,{base64.b64encode(output.getvalue()).decode("ascii")}'
    except (OSError, ValueError):
        logger.exception("Could not prepare report photo report_id=%s", report.pk)
        return None


def _fallback_agency(report):
    """Return a mapped agency only when the most specific rule is unambiguous."""
    if not report.category_id:
        return None
    mappings = _matching_mappings(report).filter(agency__status='verified')
    agency_ids = list(mappings.values_list('agency_id', flat=True).distinct())
    if len(agency_ids) != 1:
        return None
    return Agency.objects.get(pk=agency_ids[0])


def _matching_mappings(report, category=None):
    """Find mappings by geographic specificity, then category hierarchy."""
    category = category or report.category
    if category is None:
        return CategoryAgencyMapping.objects.none()

    categories = category.get_ancestors()
    state_id = report.state_id or (
        report.area.state_id if report.area_id else None
    )

    if report.area_id:
        for category in categories:
            area_mappings = CategoryAgencyMapping.objects.filter(
                category=category,
                areas__pk=report.area_id,
            ).distinct()
            if area_mappings.exists():
                return area_mappings

    if state_id:
        for category in categories:
            state_mappings = CategoryAgencyMapping.objects.filter(
                category=category,
                states__pk=state_id,
            ).distinct()
            if state_mappings.exists():
                return state_mappings

    for category in categories:
        nationwide_mappings = CategoryAgencyMapping.objects.filter(
            category=category,
            states__isnull=True,
            areas__isnull=True,
        ).distinct()
        if nationwide_mappings.exists():
            return nationwide_mappings
    return CategoryAgencyMapping.objects.none()


def _eligible_agencies(report, category=None):
    """Return verified agencies matched by the most specific category/location rule."""
    mappings = _matching_mappings(report, category)
    return Agency.objects.filter(
        pk__in=mappings.values('agency_id'),
        status='verified',
    ).select_related('parent').order_by('name')


def _save_triage_result(report, result, source, failure_note=''):
    """Create or update one triage result for a report."""
    TriageResult.objects.update_or_create(
        report=report,
        defaults={
            'category': result.get('category'),
            'severity': result.get('severity'),
            'agency': result.get('agency'),
            'confidence': result.get('confidence'),
            'summary': result.get('summary', ''),
            'source': source,
            'failure_note': failure_note,
        },
    )


def _merge_duplicate(report):
    """Merge a nearby report of the same category and return the parent, if found."""
    if not report.category_id or report.latitude is None or report.longitude is None:
        return None
    candidates = Report.objects.filter(
        category=report.category,
        merged_into__isnull=True,
        closed_at__isnull=True,
    ).exclude(status=Report.Status.REJECTED).exclude(pk=report.pk)
    for candidate in candidates:
        if candidate.latitude is None or candidate.longitude is None:
            continue
        if _distance_metres((report.latitude, report.longitude), (candidate.latitude, candidate.longitude)) <= settings.DUPLICATE_RADIUS_METRES:
            return candidate
    return None


def _call_openrouter(report, model):
    """Call OpenRouter and return parsed JSON, or raise a short error."""
    categories = list(Category.objects.filter(children__isnull=True).order_by('name'))
    mappings_by_id = {}
    for category in categories:
        for mapping in _matching_mappings(report, category).select_related(
            'category',
            'agency',
            'agency__parent',
        ).prefetch_related(
            'states',
            'areas__state',
        ).filter(agency__status='verified'):
            mappings_by_id[mapping.pk] = mapping

    agency_details = {}
    for mapping in mappings_by_id.values():
        agency = mapping.agency
        details = agency_details.setdefault(agency.pk, {
            'id': agency.pk,
            'name': agency.name,
            'description': agency.description,
            'parent_agency': agency.parent.name if agency.parent else None,
            'responsibilities': [],
            'coverage': [],
        })
        responsibility = mapping.category.full_name
        if responsibility not in details['responsibilities']:
            details['responsibilities'].append(responsibility)
        coverage = [state.name for state in mapping.states.all()]
        coverage.extend(
            f'{area.name}, {area.state.name}'
            for area in mapping.areas.all()
        )
        if not coverage:
            coverage = ['all Nigeria']
        for location in coverage:
            if location not in details['coverage']:
                details['coverage'].append(location)
    user_text = {
        'report': {
            'description': report.description,
            'landmark': report.landmark,
            'state': report.state.name if report.state else None,
            'area': report.area.name if report.area else None,
            'chosen_category': report.category.name if report.category else 'Not sure',
        },
        'allowed_categories': [
            {'slug': category.slug, 'name': category.full_name}
            for category in categories
        ],
        'allowed_agencies': list(agency_details.values()),
    }
    content = [{'type': 'text', 'text': json.dumps(user_text)}]
    photo = _photo_data_url(report)
    if photo:
        content.append({'type': 'image_url', 'image_url': {'url': photo}})
    response = requests.post(
        settings.OPENROUTER_URL,
        headers={
            'Authorization': f"Bearer {settings.OPENROUTER_API_KEY}",
            'Content-Type': 'application/json',
        },
        json={
            'model': model,
            'messages': [
                {'role': 'system', 'content': TRIAGE_SYSTEM_PROMPT},
                {'role': 'user', 'content': content},
            ],
            'temperature': 0.2,
            'max_tokens': 500,
            'response_format': {'type': 'json_object'},
        },
        timeout=settings.TRIAGE_TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    reply = response.json()['choices'][0]['message']['content']
    return json.loads(reply)


def triage_report(report_id):
    """Triage one report, use fallback when AI is unavailable, and route or ask for details."""
    try:
        report = Report.objects.select_related('category', 'state', 'area').get(pk=report_id)
    except Report.DoesNotExist:
        return
    if hasattr(report, 'triage'):
        return

    ai_result = None
    failure_note = ''
    if not settings.TRIAGE_FORCE_FALLBACK and settings.OPENROUTER_API_KEY and settings.TRIAGE_MODEL:
        for model in [settings.TRIAGE_MODEL, settings.TRIAGE_BACKUP_MODEL]:
            if not model:
                continue
            try:
                ai_result = _call_openrouter(report, model)
                break
            except Exception as exc:
                failure_note = exc.__class__.__name__
    if ai_result is not None:
        try:
            category = Category.objects.filter(
                slug=ai_result['category_slug'],
                children__isnull=True,
            ).first()
            eligible_agency_ids = _eligible_agencies(report, category).values_list('pk', flat=True)
            agency = Agency.objects.filter(
                pk=ai_result['agency_id'],
                pk__in=eligible_agency_ids,
                status='verified',
            ).first()
            confidence = float(ai_result['confidence'])
            severity = ai_result['severity']
            if severity not in dict(Report.Severity.choices) or category is None or agency is None:
                raise ValueError('Invalid AI selection')
        except (KeyError, TypeError, ValueError):
            ai_result = None

    if ai_result is None:
        agency = _fallback_agency(report)
        if agency is None:
            result = {
                'category': report.category,
                'severity': Report.Severity.MEDIUM,
                'agency': None,
                'confidence': None,
                'summary': 'No automatic route was found.',
            }
            _save_triage_result(report, result, 'fallback', failure_note or 'No route found')
            return
        result = {
            'category': report.category,
            'severity': Report.Severity.MEDIUM,
            'agency': agency,
            'confidence': None,
            'summary': (
                f"A resident reported {report.category.name if report.category else 'a community problem'} "
                f"at {report.landmark or 'the listed location'}, {report.area.name if report.area else 'the reported location'}."
            ),
        }
        _save_triage_result(report, result, 'fallback', failure_note)
    else:
        if ai_result.get('needs_details') or confidence < settings.TRIAGE_CONFIDENCE_THRESHOLD:
            result = {
                'category': category,
                'severity': ai_result.get('severity'),
                'agency': agency,
                'confidence': confidence,
                'summary': ai_result.get('summary', ''),
            }
            _save_triage_result(report, result, 'ai', '')
            question = ai_result.get('question_for_citizen') or 'Which category best describes this problem?'
            change_status(report, Report.Status.NEEDS_DETAILS, actor=None, note=question, message=question)
            return
        result = {
            'category': category,
            'severity': ai_result.get('severity'),
            'agency': agency,
            'confidence': confidence,
            'summary': ai_result.get('summary', ''),
        }
        _save_triage_result(report, result, 'ai', '')

    if report.status == Report.Status.RECEIVED:
        duplicate = _merge_duplicate(report)
        if duplicate:
            report.merged_into = duplicate
            report.save(update_fields=['merged_into'])
            return

        report.category = result['category']
        report.severity = result['severity']
        report.agency = result['agency']
        report.save(update_fields=['category', 'severity', 'agency'])
        change_status(report, Report.Status.ROUTED, actor=None, message=f"Your report was sent to {result['agency'].name}.")
        send_agency_report_email(result['agency'], report)


def start_triage(report_id):
    """Start triage in one daemon thread after the report has been committed."""
    thread = threading.Thread(target=triage_report, args=(report_id,), daemon=True)
    thread.start()
