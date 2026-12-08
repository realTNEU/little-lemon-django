from rest_framework import serializers
from rest_framework.validators import UniqueTogetherValidator

from .models import Booking, Menu

# Same bookable hours as the /bookings view: 10 (10:00 AM) to 20 (8:00 PM).
FIRST_SLOT = 10
LAST_SLOT = 20


class MenuSerializer(serializers.ModelSerializer):
    class Meta:
        model = Menu
        fields = ["id", "name", "price", "description", "image"]
        extra_kwargs = {
            "price": {"min_value": 0},
        }


class BookingSerializer(serializers.ModelSerializer):
    class Meta:
        model = Booking
        fields = ["id", "first_name", "reservation_date", "reservation_slot"]
        extra_kwargs = {
            "reservation_slot": {"min_value": FIRST_SLOT, "max_value": LAST_SLOT},
        }
        validators = [
            UniqueTogetherValidator(
                queryset=Booking.objects.all(),
                fields=["reservation_date", "reservation_slot"],
                message="This slot is already booked for the selected date. "
                "Please choose another time.",
            )
        ]
