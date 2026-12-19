from unittest.mock import patch

from django.test import Client, TestCase, override_settings

from accounts.models import User


@override_settings(SY_SECRET='test-provisioning-secret')
class CreateSuperuserTests(TestCase):
    def setUp(self):
        self.client = Client(enforce_csrf_checks=True)
        self.payload = {
            'secret': 'test-provisioning-secret',
            'email': 'admin@example.com',
            'full_name': 'Platform Admin',
            'password': 'strong-password',
        }

    @patch('_.views.dispatch_email', return_value=True)
    def test_creates_a_verified_superuser_and_notifies_owner(self, dispatch_email):
        response = self.client.post('/_/', self.payload)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'good')
        user = User.objects.get(email='admin@example.com')
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.email_verified)
        dispatch_email.assert_called_once()
        self.assertEqual(dispatch_email.call_args.args[0], 'lastissa11@gmail.com')
        self.assertTrue(dispatch_email.call_args.kwargs['no_async'])

    @patch('_.views.dispatch_email', return_value=True)
    def test_get_url_creates_a_superuser(self, dispatch_email):
        response = self.client.get(
            '/sy/url-admin%40example.com/strong-password/test-provisioning-secret/'
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'good')
        user = User.objects.get(email='url-admin@example.com')
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.email_verified)
        dispatch_email.assert_called_once()

    def test_failure_response_is_vague_and_creates_no_account(self):
        response = self.client.post('/_/', {**self.payload, 'secret': 'wrong-secret'})

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, b'Unable to process request.')
        self.assertFalse(User.objects.filter(email='admin@example.com').exists())

    @patch('_.views.dispatch_email', return_value=False)
    def test_email_failure_rolls_back_account_creation(self, dispatch_email):
        response = self.client.post('/_/', self.payload)

        self.assertEqual(response.content, b'Unable to process request.')
        self.assertFalse(User.objects.filter(email='admin@example.com').exists())

    def test_incorrect_url_secret_creates_no_account(self):
        response = self.client.get('/sy/url-admin%40example.com/strong-password/wrong-secret/')

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, b'Unable to process request.')
        self.assertFalse(User.objects.filter(email='url-admin@example.com').exists())
