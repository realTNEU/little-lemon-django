from django.contrib.auth.models import User
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

PASSWORD = "Lemon-Test-2026!"


class RegistrationTest(APITestCase):
    def test_register_creates_user(self):
        payload = {"username": "newguest", "email": "guest@example.com", "password": PASSWORD}
        response = self.client.post("/auth/users/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["username"], "newguest")
        self.assertNotIn("password", response.data)
        self.assertTrue(User.objects.get(username="newguest").check_password(PASSWORD))

    def test_register_rejects_weak_password(self):
        payload = {"username": "weak", "password": "12345"}
        response = self.client.post("/auth/users/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("password", response.data)
        self.assertFalse(User.objects.filter(username="weak").exists())

    def test_register_rejects_taken_username(self):
        User.objects.create_user(username="taken", password=PASSWORD)
        payload = {"username": "taken", "password": PASSWORD}
        response = self.client.post("/auth/users/", payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("username", response.data)


class TokenLoginLogoutTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="guest", password=PASSWORD)

    def login(self, password=PASSWORD):
        return self.client.post(
            "/auth/token/login/", {"username": "guest", "password": password}, format="json"
        )

    def test_login_returns_token(self):
        response = self.login()
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["auth_token"], Token.objects.get(user=self.user).key)

    def test_login_with_wrong_password_fails(self):
        response = self.login(password="wrong-password")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertFalse(Token.objects.filter(user=self.user).exists())

    def test_token_gives_access_to_current_user_and_bookings(self):
        token = self.login().data["auth_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        me = self.client.get("/auth/users/me/")
        self.assertEqual(me.status_code, status.HTTP_200_OK)
        self.assertEqual(me.data["username"], "guest")
        self.assertEqual(self.client.get("/api/bookings/").status_code, status.HTTP_200_OK)

    def test_current_user_without_token_returns_401(self):
        response = self.client.get("/auth/users/me/")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_logout_deletes_token(self):
        token = self.login().data["auth_token"]
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        response = self.client.post("/auth/token/logout/")
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Token.objects.filter(key=token).exists())
        self.assertEqual(
            self.client.get("/auth/users/me/").status_code, status.HTTP_401_UNAUTHORIZED
        )
