import base64
from http import HTTPStatus
from io import BytesIO
from tempfile import TemporaryDirectory

from django.contrib.auth import get_user_model
from django.test import TestCase, override_settings
from PIL import Image
from rest_framework.authtoken.models import Token
from rest_framework.test import APIClient

from .models import Cat


class CatsAPITestCase(TestCase):
    def setUp(self):
        User = get_user_model()
        self.user = User.objects.create_user(username='auth_user')
        self.client = APIClient()
        self.client.force_authenticate(user=self.user)

    def test_list_exists(self):
        """Список котиков доступен авторизованному пользователю."""
        response = self.client.get('/api/cats/')
        self.assertEqual(response.status_code, HTTPStatus.OK)


class RegistrationAndMediaTests(TestCase):
    def setUp(self):
        self.client = APIClient()
        self.media_dir = TemporaryDirectory()
        self.addCleanup(self.media_dir.cleanup)
        media_settings = override_settings(MEDIA_ROOT=self.media_dir.name)
        media_settings.enable()
        self.addCleanup(media_settings.disable)

    def test_registration_login_and_token(self):
        credentials = {
            'username': 'kitty_friend',
            'password': 'StrongKittyPassword-452!',
        }
        response = self.client.post('/api/users/', credentials)
        self.assertEqual(response.status_code, HTTPStatus.CREATED)
        response = self.client.post('/api/token/login/', credentials)
        self.assertEqual(response.status_code, HTTPStatus.OK)
        token = response.data['auth_token']
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token}')
        self.assertEqual(
            self.client.get('/api/users/me/').data['username'],
            credentials['username'],
        )

    def test_create_and_edit_cat_with_image(self):
        user = get_user_model().objects.create_user(username='cat_owner')
        token = Token.objects.create(user=user)
        self.client.credentials(HTTP_AUTHORIZATION=f'Token {token.key}')
        image_buffer = BytesIO()
        Image.new('RGB', (2, 2), 'red').save(image_buffer, format='PNG')
        encoded = base64.b64encode(image_buffer.getvalue()).decode()
        response = self.client.post(
            '/api/cats/',
            {
                'name': 'Мурзик',
                'color': '#ff0000',
                'birth_year': 2020,
                'image': f'data:image/png;base64,{encoded}',
                'achievements': [{'achievement_name': 'Спит'}],
            },
            format='json',
        )
        self.assertEqual(response.status_code, HTTPStatus.CREATED)
        cat = Cat.objects.get(pk=response.data['id'])
        self.assertTrue(cat.image.storage.exists(cat.image.name))
        self.assertTrue(response.data['image_url'].startswith('/media/'))
        response = self.client.patch(
            f'/api/cats/{cat.pk}/', {'name': 'Барсик'}, format='json',
        )
        self.assertEqual(response.status_code, HTTPStatus.OK)
        cat.refresh_from_db()
        self.assertEqual(cat.name, 'Барсик')
        self.assertTrue(cat.image.storage.exists(cat.image.name))
