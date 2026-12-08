from django.db import migrations, models


class Migration(migrations.Migration):
    """Replace the original Booking model with the reservation-system fields.

    The old columns (name, no_of_guests, booking_date) do not map onto the new
    ones, so the table is recreated rather than altered.
    """

    dependencies = [
        ("restaurant", "0001_initial"),
    ]

    operations = [
        migrations.DeleteModel(
            name="Booking",
        ),
        migrations.CreateModel(
            name="Booking",
            fields=[
                (
                    "id",
                    models.BigAutoField(
                        auto_created=True,
                        primary_key=True,
                        serialize=False,
                        verbose_name="ID",
                    ),
                ),
                ("first_name", models.CharField(max_length=200)),
                ("reservation_date", models.DateField()),
                ("reservation_slot", models.SmallIntegerField(default=10)),
            ],
            options={
                "ordering": ["reservation_date", "reservation_slot"],
                "constraints": [
                    models.UniqueConstraint(
                        fields=("reservation_date", "reservation_slot"),
                        name="unique_booking_date_slot",
                    )
                ],
            },
        ),
    ]
