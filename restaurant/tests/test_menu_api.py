from decimal import Decimal

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from restaurant.models import Menu
from restaurant.serializers import MenuSerializer


class MenuApiTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="tester", password="Lemon-Test-2026!")
        cls.token = Token.objects.create(user=cls.user)
        cls.salad = Menu.objects.create(
            name="Greek Salad", price=Decimal("12.50"), description="Tomato, feta, olives"
        )
        cls.bruschetta = Menu.objects.create(
            name="Bruschetta", price=Decimal("7.99"), description="Grilled bread, garlic"
        )

    def authenticate(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def detail_url(self, item):
        return reverse("api-menu-detail", args=[item.pk])

    def test_urls(self):
        self.assertEqual(reverse("api-menu"), "/api/menu/")
        self.assertEqual(self.detail_url(self.salad), f"/api/menu/{self.salad.pk}/")

    def test_list_is_public_and_returns_every_item(self):
        response = self.client.get(reverse("api-menu"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        expected = MenuSerializer(Menu.objects.all(), many=True).data
        self.assertEqual(response.data, expected)
        self.assertEqual(len(response.data), 2)

    def test_retrieve_is_public(self):
        response = self.client.get(self.detail_url(self.salad))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["name"], "Greek Salad")
        self.assertEqual(response.data["price"], "12.50")
        self.assertEqual(response.data["description"], "Tomato, feta, olives")

    def test_retrieve_missing_item_returns_404(self):
        response = self.client.get(reverse("api-menu-detail", args=[9999]))
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    def test_create_with_token(self):
        self.authenticate()
        payload = {"name": "Lemon Dessert", "price": "5.00", "description": "Lemon cake"}
        response = self.client.post(reverse("api-menu"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["name"], "Lemon Dessert")
        self.assertTrue(Menu.objects.filter(name="Lemon Dessert").exists())

    def test_create_rejects_negative_price(self):
        self.authenticate()
        payload = {"name": "Free?", "price": "-1.00", "description": "No"}
        response = self.client.post(reverse("api-menu"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("price", response.data)

    def test_create_without_token_returns_401(self):
        payload = {"name": "Soup", "price": "6.00", "description": "Lentil"}
        response = self.client.post(reverse("api-menu"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertFalse(Menu.objects.filter(name="Soup").exists())

    def test_create_with_invalid_token_returns_401(self):
        self.client.credentials(HTTP_AUTHORIZATION="Token not-a-real-token")
        payload = {"name": "Soup", "price": "6.00", "description": "Lentil"}
        response = self.client.post(reverse("api-menu"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)

    def test_full_update_with_token(self):
        self.authenticate()
        payload = {"name": "Big Greek Salad", "price": "14.00", "description": "Large"}
        response = self.client.put(self.detail_url(self.salad), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.salad.refresh_from_db()
        self.assertEqual(self.salad.name, "Big Greek Salad")
        self.assertEqual(self.salad.price, Decimal("14.00"))

    def test_partial_update_with_token(self):
        self.authenticate()
        response = self.client.patch(
            self.detail_url(self.salad), {"price": "13.00"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.salad.refresh_from_db()
        self.assertEqual(self.salad.price, Decimal("13.00"))
        self.assertEqual(self.salad.name, "Greek Salad")

    def test_update_without_token_returns_401(self):
        response = self.client.patch(
            self.detail_url(self.salad), {"price": "1.00"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.salad.refresh_from_db()
        self.assertEqual(self.salad.price, Decimal("12.50"))

    def test_delete_with_token(self):
        self.authenticate()
        response = self.client.delete(self.detail_url(self.bruschetta))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Menu.objects.filter(pk=self.bruschetta.pk).exists())

    def test_delete_without_token_returns_401(self):
        response = self.client.delete(self.detail_url(self.bruschetta))
        self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertTrue(Menu.objects.filter(pk=self.bruschetta.pk).exists())
