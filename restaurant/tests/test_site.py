import json
from datetime import date
from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.db import IntegrityError, transaction
from django.test import Client, TestCase
from django.urls import reverse

from restaurant.models import Booking, Menu

FOOTER_TEXT = "Opening hours"


class MenuModelTest(TestCase):
    def test_str_returns_name(self):
        item = Menu.objects.create(
            name="Doner", price=Decimal("12.50"), description="Lamb"
        )
        self.assertEqual(str(item), "Doner")


class MenuViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.items = [
            Menu.objects.create(name="Doner", price=Decimal("12.50"), description="Lamb"),
            Menu.objects.create(name="Tiramisu", price=Decimal("7.00"), description="Dessert"),
            Menu.objects.create(name="Falafel wrap", price=Decimal("9.50"), description="Chickpea"),
            Menu.objects.create(name="Greek salad", price=Decimal("10.00"), description="Salad"),
        ]

    def test_menu_page_returns_200(self):
        response = self.client.get(reverse("menu"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "menu.html")

    def test_menu_page_lists_all_items(self):
        response = self.client.get(reverse("menu"))
        self.assertEqual(len(response.context["menu"]), len(self.items))
        for item in self.items:
            self.assertContains(response, item.name)
            self.assertContains(response, f"${item.price}")
            self.assertContains(response, reverse("menu_item", args=[item.pk]))


class MenuItemDetailViewTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.item = Menu.objects.create(
            name="Greek salad",
            price=Decimal("10.00"),
            description="Crisp lettuce, peppers and olives.",
        )

    def test_detail_page_returns_200_for_valid_pk(self):
        response = self.client.get(reverse("menu_item", args=[self.item.pk]))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "menu_item.html")
        self.assertContains(response, self.item.name)
        self.assertContains(response, "$10.00")
        self.assertContains(response, self.item.description)
        self.assertContains(response, reverse("menu"))

    def test_detail_page_returns_404_for_invalid_pk(self):
        response = self.client.get(reverse("menu_item", args=[self.item.pk + 999]))
        self.assertEqual(response.status_code, 404)

    def test_detail_page_hides_image_when_missing(self):
        response = self.client.get(reverse("menu_item", args=[self.item.pk]))
        self.assertNotContains(response, "<img src=\"/media/")


class FooterTest(TestCase):
    def test_footer_on_home_page(self):
        response = self.client.get(reverse("home"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, FOOTER_TEXT)

    def test_footer_on_menu_page(self):
        response = self.client.get(reverse("menu"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, FOOTER_TEXT)


class SeedMenuCommandTest(TestCase):
    def test_seed_menu_creates_four_items_idempotently(self):
        call_command("seed_menu", "--no-images", stdout=StringIO())
        call_command("seed_menu", "--no-images", stdout=StringIO())
        self.assertEqual(Menu.objects.count(), 4)
        self.assertEqual(
            set(Menu.objects.values_list("name", flat=True)),
            {"Doner", "Tiramisu", "Falafel wrap", "Greek salad"},
        )


class BookingModelTest(TestCase):
    def test_slot_defaults_to_10(self):
        booking = Booking.objects.create(
            first_name="Ana", reservation_date=date(2026, 12, 10)
        )
        self.assertEqual(booking.reservation_slot, 10)

    def test_same_date_and_slot_is_rejected_by_database(self):
        Booking.objects.create(
            first_name="Ana", reservation_date=date(2026, 12, 10), reservation_slot=12
        )
        with self.assertRaises(IntegrityError), transaction.atomic():
            Booking.objects.create(
                first_name="Ben", reservation_date=date(2026, 12, 10), reservation_slot=12
            )

    def test_same_slot_on_another_date_is_allowed(self):
        Booking.objects.create(
            first_name="Ana", reservation_date=date(2026, 12, 10), reservation_slot=12
        )
        Booking.objects.create(
            first_name="Ben", reservation_date=date(2026, 12, 11), reservation_slot=12
        )
        self.assertEqual(Booking.objects.count(), 2)


class BookingsApiTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.ana = Booking.objects.create(
            first_name="Ana", reservation_date=date(2026, 12, 10), reservation_slot=12
        )
        cls.ben = Booking.objects.create(
            first_name="Ben", reservation_date=date(2026, 12, 10), reservation_slot=18
        )
        cls.cara = Booking.objects.create(
            first_name="Cara", reservation_date=date(2026, 12, 11), reservation_slot=14
        )

    def post_booking(self, payload, client=None):
        return (client or self.client).post(
            reverse("bookings"), json.dumps(payload), content_type="application/json"
        )

    def test_bookings_url(self):
        self.assertEqual(reverse("bookings"), "/bookings")

    def test_get_returns_all_bookings(self):
        response = self.client.get(reverse("bookings"))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response["Content-Type"], "application/json")
        self.assertEqual(
            [b["first_name"] for b in response.json()], ["Ana", "Ben", "Cara"]
        )
        self.assertEqual(
            response.json()[0],
            {
                "id": self.ana.pk,
                "first_name": "Ana",
                "reservation_date": "2026-12-10",
                "reservation_slot": 12,
            },
        )

    def test_get_filters_by_date(self):
        response = self.client.get(reverse("bookings"), {"date": "2026-12-10"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual([b["first_name"] for b in response.json()], ["Ana", "Ben"])

    def test_get_date_without_bookings_returns_empty_list(self):
        response = self.client.get(reverse("bookings"), {"date": "2027-01-01"})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), [])

    def test_get_invalid_date_returns_400(self):
        for value in ("not-a-date", "2026-02-30"):
            response = self.client.get(reverse("bookings"), {"date": value})
            self.assertEqual(response.status_code, 400)
            self.assertIn("error", response.json())

    def test_post_creates_booking(self):
        response = self.post_booking(
            {"first_name": "Dev", "reservation_date": "2026-12-10", "reservation_slot": 13}
        )
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["first_name"], "Dev")
        self.assertTrue(
            Booking.objects.filter(
                first_name="Dev", reservation_date=date(2026, 12, 10), reservation_slot=13
            ).exists()
        )

    def test_post_duplicate_date_and_slot_is_rejected(self):
        payload = {
            "first_name": "Eve",
            "reservation_date": "2026-12-20",
            "reservation_slot": 15,
        }
        first = self.post_booking(payload)
        second = self.post_booking({**payload, "first_name": "Finn"})

        self.assertEqual(first.status_code, 201)
        self.assertEqual(second.status_code, 409)
        self.assertIn("already booked", second.json()["error"])
        self.assertEqual(
            Booking.objects.filter(
                reservation_date=date(2026, 12, 20), reservation_slot=15
            ).count(),
            1,
        )

    def test_post_invalid_data_returns_400(self):
        response = self.post_booking(
            {"first_name": "", "reservation_date": "tomorrow", "reservation_slot": 9}
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(
            set(response.json()["errors"]),
            {"first_name", "reservation_date", "reservation_slot"},
        )

    def test_post_malformed_json_returns_400(self):
        response = self.client.post(
            reverse("bookings"), "{not json", content_type="application/json"
        )
        self.assertEqual(response.status_code, 400)

    def test_post_requires_csrf_token(self):
        csrf_client = Client(enforce_csrf_checks=True)
        payload = {
            "first_name": "Gus",
            "reservation_date": "2026-12-21",
            "reservation_slot": 11,
        }

        response = self.post_booking(payload, client=csrf_client)
        self.assertEqual(response.status_code, 403)

        # Load the form to get a token, then send it the way book.js does.
        csrf_client.get(reverse("book"))
        token = csrf_client.cookies["csrftoken"].value
        response = csrf_client.post(
            reverse("bookings"),
            json.dumps(payload),
            content_type="application/json",
            headers={"X-CSRFToken": token},
        )
        self.assertEqual(response.status_code, 201)

    def test_other_methods_not_allowed(self):
        self.assertEqual(self.client.delete(reverse("bookings")).status_code, 405)


class ReservationsPageTest(TestCase):
    def test_shows_all_bookings_as_json(self):
        Booking.objects.create(
            first_name="Ana", reservation_date=date(2026, 12, 10), reservation_slot=12
        )
        response = self.client.get(reverse("reservations"))
        self.assertEqual(response.status_code, 200)
        data = json.loads(response.context["bookings_json"])
        self.assertEqual(data[0]["first_name"], "Ana")
        self.assertContains(response, "&quot;reservation_slot&quot;: 12")


class BookPageTest(TestCase):
    def test_form_has_the_three_booking_fields(self):
        response = self.client.get(reverse("book"))
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'name="first_name"')
        self.assertContains(response, 'type="date" id="reservation_date"')
        self.assertContains(response, 'name="reservation_slot"')
        self.assertContains(response, 'data-bookings-url="/bookings"')
        self.assertContains(response, "csrfmiddlewaretoken")
        self.assertContains(response, "js/book.js")

    def test_slot_options_run_from_10_to_20_as_readable_times(self):
        response = self.client.get(reverse("book"))
        self.assertEqual(
            [value for value, _ in response.context["slots"]], list(range(10, 21))
        )
        self.assertContains(response, '<option value="10">10:00 AM</option>', html=True)
        self.assertContains(response, '<option value="13">1:00 PM</option>', html=True)
        self.assertContains(response, '<option value="20">8:00 PM</option>', html=True)
