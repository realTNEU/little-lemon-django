from decimal import Decimal
from io import BytesIO

from django.core.files.base import ContentFile
from django.core.management.base import BaseCommand
from django.utils.text import slugify
from PIL import Image, ImageDraw, ImageFont

from restaurant.models import Menu

SAMPLE_ITEMS = [
    {
        "name": "Doner",
        "price": Decimal("12.50"),
        "description": "Slow-roasted seasoned lamb, thinly sliced and served "
        "in warm flatbread with salad, pickles and garlic yoghurt sauce.",
        "color": (176, 104, 52),
    },
    {
        "name": "Tiramisu",
        "price": Decimal("7.00"),
        "description": "Layers of espresso-soaked savoiardi and whipped "
        "mascarpone cream, dusted with cocoa.",
        "color": (120, 84, 60),
    },
    {
        "name": "Falafel wrap",
        "price": Decimal("9.50"),
        "description": "Crispy chickpea falafel wrapped with hummus, tahini, "
        "tomato, cucumber and fresh herbs.",
        "color": (130, 150, 70),
    },
    {
        "name": "Greek salad",
        "price": Decimal("10.00"),
        "description": "Crisp lettuce, peppers, olives and Chicago-style feta "
        "cheese, garnished with crunchy garlic and rosemary croutons.",
        "color": (73, 94, 87),
    },
]


def _font(size):
    for name in ("arialbd.ttf", "arial.ttf", "DejaVuSans-Bold.ttf"):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def make_placeholder(text, color):
    """Return PNG bytes for a simple coloured placeholder with the item name."""
    img = Image.new("RGB", (800, 500), color)
    draw = ImageDraw.Draw(img)
    draw.ellipse((560, -120, 920, 240), fill=(244, 206, 20))
    font = _font(64)
    left, top, right, bottom = draw.textbbox((0, 0), text, font=font)
    x = (800 - (right - left)) / 2
    y = (500 - (bottom - top)) / 2
    draw.text((x, y), text, font=font, fill=(237, 239, 238))
    buffer = BytesIO()
    img.save(buffer, format="PNG")
    return buffer.getvalue()


class Command(BaseCommand):
    help = "Create (or update) the sample Little Lemon menu items."

    def add_arguments(self, parser):
        parser.add_argument(
            "--no-images",
            action="store_true",
            help="Skip generating placeholder images.",
        )

    def handle(self, *args, **options):
        for data in SAMPLE_ITEMS:
            item, created = Menu.objects.update_or_create(
                name=data["name"],
                defaults={
                    "price": data["price"],
                    "description": data["description"],
                },
            )
            if not options["no_images"] and not item.image:
                filename = f"{slugify(item.name)}.png"
                item.image.save(
                    filename,
                    ContentFile(make_placeholder(item.name, data["color"])),
                    save=True,
                )
            action = "Created" if created else "Updated"
            self.stdout.write(f"{action}: {item.name} (${item.price})")

        self.stdout.write(self.style.SUCCESS("Menu seeded."))
