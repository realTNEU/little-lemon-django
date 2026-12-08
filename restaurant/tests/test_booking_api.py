from datetime import date

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework import status
from rest_framework.authtoken.models import Token
from rest_framework.test import APITestCase

from restaurant.models import Booking

DUPLICATE_MESSAGE = (
    "This slot is already booked for the selected date. Please choose another time."
)


class BookingApiTest(APITestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(username="tester", password="Lemon-Test-2026!")
        cls.token = Token.objects.create(user=cls.user)
        cls.ana = Booking.objects.create(
            first_name="Ana", reservation_date=date(2031, 5, 1), reservation_slot=12
        )

    def setUp(self):
        self.client.credentials(HTTP_AUTHORIZATION=f"Token {self.token.key}")

    def detail_url(self, booking):
        return reverse("booking-detail", args=[booking.pk])

    def test_urls(self):
        self.assertEqual(reverse("booking-list"), "/api/bookings/")
        self.assertEqual(self.detail_url(self.ana), f"/api/bookings/{self.ana.pk}/")

    def test_list(self):
        response = self.client.get(reverse("booking-list"))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(
            response.data,
            [
                {
                    "id": self.ana.pk,
                    "first_name": "Ana",
                    "reservation_date": "2031-05-01",
                    "reservation_slot": 12,
                }
            ],
        )

    def test_retrieve(self):
        response = self.client.get(self.detail_url(self.ana))
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data["first_name"], "Ana")

    def test_create(self):
        payload = {"first_name": "Ben", "reservation_date": "2031-05-01", "reservation_slot": 18}
        response = self.client.post(reverse("booking-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertEqual(response.data["first_name"], "Ben")
        self.assertTrue(
            Booking.objects.filter(reservation_date=date(2031, 5, 1), reservation_slot=18).exists()
        )

    def test_create_duplicate_date_and_slot_is_rejected(self):
        payload = {"first_name": "Ben", "reservation_date": "2031-05-01", "reservation_slot": 12}
        response = self.client.post(reverse("booking-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["non_field_errors"], [DUPLICATE_MESSAGE])
        self.assertEqual(Booking.objects.count(), 1)

    def test_same_slot_on_another_date_is_allowed(self):
        payload = {"first_name": "Ben", "reservation_date": "2031-05-02", "reservation_slot": 12}
        response = self.client.post(reverse("booking-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)

    def test_create_rejects_slot_outside_opening_hours(self):
        payload = {"first_name": "Ben", "reservation_date": "2031-05-01", "reservation_slot": 23}
        response = self.client.post(reverse("booking-list"), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertIn("reservation_slot", response.data)

    def test_full_update(self):
        payload = {"first_name": "Ana", "reservation_date": "2031-05-01", "reservation_slot": 19}
        response = self.client.put(self.detail_url(self.ana), payload, format="json")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.reservation_slot, 19)

    def test_update_into_a_taken_slot_is_rejected(self):
        Booking.objects.create(
            first_name="Ben", reservation_date=date(2031, 5, 1), reservation_slot=18
        )
        response = self.client.patch(
            self.detail_url(self.ana), {"reservation_slot": 18}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)
        self.assertEqual(response.data["non_field_errors"], [DUPLICATE_MESSAGE])

    def test_partial_update(self):
        response = self.client.patch(
            self.detail_url(self.ana), {"first_name": "Anna"}, format="json"
        )
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.first_name, "Anna")

    def test_delete(self):
        response = self.client.delete(self.detail_url(self.ana))
        self.assertEqual(response.status_code, status.HTTP_204_NO_CONTENT)
        self.assertFalse(Booking.objects.exists())

    def test_every_method_without_token_returns_401(self):
        self.client.credentials()
        list_url = reverse("booking-list")
        detail_url = self.detail_url(self.ana)
        payload = {"first_name": "X", "reservation_date": "2031-06-01", "reservation_slot": 10}
        responses = [
            self.client.get(list_url),
            self.client.post(list_url, payload, format="json"),
            self.client.get(detail_url),
            self.client.put(detail_url, payload, format="json"),
            self.client.patch(detail_url, {"first_name": "X"}, format="json"),
            self.client.delete(detail_url),
        ]
        for response in responses:
            self.assertEqual(response.status_code, status.HTTP_401_UNAUTHORIZED)
        self.assertEqual(Booking.objects.get().first_name, "Ana")
