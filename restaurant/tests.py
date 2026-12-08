from decimal import Decimal
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import Menu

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
