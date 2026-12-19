"""Transactional email delivery for SOROSOKE.

Emails are fire-and-forget by default. The shared thread pool keeps slow mail
delivery off request threads. Callers that need delivery confirmation can pass
no_async=True.
"""

import logging
from concurrent.futures import ThreadPoolExecutor

import resend
from django.conf import settings
from django.urls import reverse

logger = logging.getLogger(__name__)

_EMAIL_EXECUTOR = ThreadPoolExecutor(max_workers=4, thread_name_prefix='email-send')


def _send(receiver, subject, html_message):
    """Send one email and never raise to the caller."""
    try:
        api_key = getattr(settings, 'RESEND_API_KEY', '')
        if not api_key:
            logger.error('Email not sent: RESEND_API_KEY is not configured')
            return False

        resend.api_key = api_key
        if getattr(settings, 'DEBUG', False):
            receiver = getattr(settings, 'RESEND_DEBUG_RECEIVER', '') or receiver

        resend.Emails.send({
            'from': f"SOROSOKE <{getattr(settings, 'RESEND_FROM_EMAIL', 'noreply@resend.dev')}>",
            'to': [receiver],
            'subject': subject,
            'html': html_message,
        })
        logger.info('Email dispatched to %s subject=%s', receiver, subject)
        return True
    except Exception as exc:
        logger.exception('Email send failed subject=%s error=%s', subject, exc)
        return False


def dispatch_email(receiver, subject, html_message, no_async=False):
    """Dispatch an email asynchronously unless no_async is True."""
    if no_async:
        return _send(receiver, subject, html_message)
    _EMAIL_EXECUTOR.submit(_send, receiver, subject, html_message)
    return None


def build_email(title, message_html, action_url='', action_label=''):
    """Build the shared SOROSOKE transactional email layout."""
    action = ''
    if action_url:
        action = (
            f'<p style="margin:28px 0 8px;"><a href="{action_url}" '
            'style="display:inline-block;background:#0B6B3A;color:#fff;text-decoration:none;'
            'padding:12px 18px;border-radius:4px;font-weight:700;">'
            f'{action_label or "Continue"}</a></p>'
        )
    return f"""<!doctype html>
<html><body style="margin:0;background:#F4F4F0;font-family:Arial,sans-serif;color:#1B2A22;">
<table role="presentation" width="100%" cellpadding="0" cellspacing="0" style="padding:24px 12px;">
<tr><td align="center"><table role="presentation" width="600" cellpadding="0" cellspacing="0"
style="max-width:600px;width:100%;background:#fff;border:1px solid #DDD7C8;">
<tr><td style="padding:24px;border-bottom:1px solid #DDD7C8;font-size:20px;font-weight:800;">SOROSOKE</td></tr>
<tr><td style="padding:32px;">
<h1 style="margin:0 0 16px;font-size:22px;">{title}</h1>
<div style="font-size:15px;line-height:1.6;">{message_html}</div>
{action}
</td></tr>
<tr><td style="padding:20px 32px;background:#F7F7F3;font-size:12px;color:#4A5A51;">
SOROSOKE · Kwara State
</td></tr>
</table></td></tr></table></body></html>"""


def send_activation_email(user, activation_url, no_async=False):
    """Send an account-confirmation link, optionally before continuing a request."""
    html = build_email(
        'Confirm your email',
        '<p>Use this link to activate your SOROSOKE account.</p>'
        '<p>If you did not create this account, you can ignore this email.</p>',
        activation_url,
        'Activate account',
    )
    return dispatch_email(
        user.email,
        'Activate your SOROSOKE account',
        html,
        no_async=no_async,
    )


def send_password_reset_email(user, reset_url):
    html = build_email(
        'Reset your password',
        '<p>Use this link to choose a new password.</p>'
        '<p>If you did not request a reset, you can ignore this email.</p>',
        reset_url,
        'Reset password',
    )
    dispatch_email(user.email, 'Reset your SOROSOKE password', html)


def send_report_created_email(user, report):
    html = build_email(
        'Report received',
        f'<p>Your report <strong>{report.client_id}</strong> was received.</p>'
        '<p>It is now waiting for routing. You can follow it from My reports.</p>',
        settings.SITE_URL + reverse('report_detail', args=[report.client_id]),
        'View report',
    )
    dispatch_email(user.email, f'Report {report.client_id} received', html)


def send_agency_report_email(agency, report):
    """Email an agency about a routed report when its official address exists."""
    if not agency.official_email:
        return
    html = build_email(
        'New community report',
        f'<p>A report has been routed to {agency.name}.</p>'
        f'<p>Reference: <strong>{report.client_id}</strong></p>'
        f'<p>{report.description or "No description was added."}</p>',
    )
    dispatch_email(agency.official_email, f'New report {report.client_id}', html)


def send_status_email(user, report, status_label):
    html = build_email(
        'Report update',
        f'<p>Report <strong>{report.client_id}</strong> is now <strong>{status_label}</strong>.</p>',
        settings.SITE_URL + reverse('report_detail', args=[report.client_id]),
        'View report',
    )
    dispatch_email(user.email, f'Report {report.client_id}: {status_label}', html)
