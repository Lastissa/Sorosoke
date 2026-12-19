from django import forms

from agencies.models import Agency


class AgencyClaimForm(forms.Form):
    """Validate an agency claim submission before it is saved for review."""

    agency = forms.ModelChoiceField(
        queryset=Agency.objects.exclude(status=Agency.Status.SUSPENDED).order_by('name'),
        empty_label='Choose an agency',
        label='Agency',
    )
    email = forms.EmailField(label='Official email')
    description = forms.CharField(
        max_length=4000,
        label='Description',
        widget=forms.Textarea(attrs={
            'rows': 4,
            'placeholder': 'Describe what your agency does and the services it is responsible for.',
        }),
    )
    note = forms.CharField(
        required=False,
        max_length=4000,
        label='Additional note (optional)',
        widget=forms.Textarea(attrs={
            'rows': 3,
            'placeholder': 'Share any other information you think we should know.',
        }),
    )

    def clean_email(self):
        return self.cleaned_data['email'].strip().lower()
