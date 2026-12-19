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

    def submit(self, path, payload):
        self.client.get(path)
        csrf_token = self.client.cookies['csrftoken'].value
        return self.client.post(path, payload, HTTP_X_CSRFTOKEN=csrf_token)

    @patch('_.views.dispatch_email', return_value=True)
    def test_creates_a_verified_superuser_and_notifies_owner(self, dispatch_email):
        response = self.submit('/_/', self.payload)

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
    def test_post_admin_route_creates_a_superuser(self, dispatch_email):
        response = self.submit('/sy/admin/', self.payload)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b'good')
        user = User.objects.get(email='admin@example.com')
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.is_staff)
        self.assertTrue(user.email_verified)
        dispatch_email.assert_called_once()

    @patch('_.views.dispatch_email', return_value=True)
    def test_existing_account_is_promoted_without_replacing_its_password_or_name(self, dispatch_email):
        user = User.objects.create_user(
            email='admin@example.com',
            full_name='Existing Admin',
            password='strong-password',
        )

        response = self.submit('/sy/admin/', self.payload)

        self.assertEqual(response.status_code, 200)
        user.refresh_from_db()
        self.assertTrue(user.is_staff)
        self.assertTrue(user.is_superuser)
        self.assertTrue(user.email_verified)
        self.assertEqual(user.full_name, 'Existing Admin')
        self.assertTrue(user.check_password('strong-password'))
        dispatch_email.assert_called_once()

    @patch('_.views.dispatch_email', return_value=True)
    def test_existing_account_requires_its_current_password(self, dispatch_email):
        user = User.objects.create_user(
            email='admin@example.com',
            full_name='Existing User',
            password='different-password',
        )

        response = self.submit('/sy/admin/', self.payload)

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, b'Unable to process request.')
        user.refresh_from_db()
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        dispatch_email.assert_not_called()

    @patch('_.views.dispatch_email', return_value=False)
    def test_email_failure_does_not_roll_back_account_creation(self, dispatch_email):
        response = self.submit('/sy/admin/', self.payload)

        self.assertEqual(response.status_code, 202)
        self.assertIn(b'Administrator access was granted', response.content)
        self.assertTrue(User.objects.filter(email='admin@example.com', is_superuser=True).exists())

    def test_wrong_secret_creates_no_account(self):
        response = self.submit('/sy/admin/', {
            **self.payload,
            'secret': 'wrong-secret',
        })

        self.assertEqual(response.status_code, 400)
        self.assertEqual(response.content, b'Unable to process request.')
        self.assertFalse(User.objects.filter(email='admin@example.com').exists())

    def test_get_renders_form_but_does_not_create_an_account(self):
        response = self.client.get('/sy/admin/')

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Provisioning secret')
        self.assertFalse(User.objects.filter(email='admin@example.com').exists())
