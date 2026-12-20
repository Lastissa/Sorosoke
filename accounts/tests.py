from unittest.mock import patch

from django.test import Client, TestCase

from accounts.models import User


class ResendActivationTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            email='unverified@example.com',
            full_name='Unverified User',
            password='password',
        )

    @patch('accounts.views.send_activation_email')
    def test_resends_link_for_unverified_account(self, send_activation_email):
        response = self.client.post('/accounts/resend-activation/', {'email': self.user.email})

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json()['message'],
            'If this address needs confirmation, a new link has been sent.',
        )
        send_activation_email.assert_called_once()

    @patch('accounts.views.send_activation_email')
    def test_sign_in_marks_an_unverified_account_for_resend(self, send_activation_email):
        response = self.client.post(
            '/accounts/sign-in/',
            {'email': self.user.email, 'password': 'password'},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response['X-Sorosoke-Unverified-Email'], self.user.email)
        self.assertEqual(response.content, b'')

    @patch('accounts.views.send_activation_email', return_value=True)
    def test_sign_up_sends_confirmation_before_reporting_success(self, send_activation_email):
        response = self.client.post(
            '/accounts/sign-up/',
            {
                'email': 'new@example.com',
                'full_name': 'New User',
                'password': 'strong-password',
                'password_again': 'strong-password',
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response['HX-Redirect'], '/accounts/sign-in/?check_email=true')
        self.assertIn(b'Your verification email has been sent.', response['HX-Trigger'].encode())
        self.assertTrue(User.objects.filter(email='new@example.com').exists())
        self.assertTrue(send_activation_email.call_args.kwargs['no_async'])

    @patch('accounts.views.send_activation_email', return_value=False)
    def test_sign_up_does_not_create_account_when_confirmation_email_fails(self, send_activation_email):
        response = self.client.post(
            '/accounts/sign-up/',
            {
                'email': 'new@example.com',
                'full_name': 'New User',
                'password': 'strong-password',
                'password_again': 'strong-password',
            },
            HTTP_HX_REQUEST='true',
        )

        self.assertFalse(User.objects.filter(email='new@example.com').exists())
        self.assertIn(b'We could not create your account right now.', response['HX-Trigger'].encode())

    @patch('accounts.views.send_activation_email')
    def test_verified_accounts_do_not_receive_another_link(self, send_activation_email):
        self.user.email_verified = True
        self.user.save(update_fields=['email_verified'])

        response = self.client.post('/accounts/resend-activation/', {'email': self.user.email})

        self.assertEqual(response.status_code, 200)
        send_activation_email.assert_not_called()

    def test_sign_in_accepts_an_email_with_uppercase_letters(self):
        self.user.email_verified = True
        self.user.save(update_fields=['email_verified'])

        response = self.client.post(
            '/accounts/sign-in/',
            {'email': 'UNVERIFIED@EXAMPLE.COM', 'password': 'password'},
            HTTP_HX_REQUEST='true',
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response['HX-Redirect'], '/report/')
