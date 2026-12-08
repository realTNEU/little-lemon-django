import json

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, render
from django.utils.dateparse import parse_date
from django.views.decorators.http import require_http_methods
from rest_framework import generics, viewsets
from rest_framework.permissions import IsAuthenticated, IsAuthenticatedOrReadOnly

from .models import Booking, Menu
from .serializers import BookingSerializer, MenuSerializer

# Bookable hours: 10 (10:00 AM) to 20 (8:00 PM).
FIRST_SLOT = 10
LAST_SLOT = 20


def home(request):
    return render(request, "index.html")


def about(request):
    return render(request, "about.html")


def format_slot(hour):
    """Turn an hour value like 13 into a readable time like "1:00 PM"."""
    suffix = "AM" if hour < 12 else "PM"
    return f"{(hour - 1) % 12 + 1}:00 {suffix}"


def book(request):
    slots = [(hour, format_slot(hour)) for hour in range(FIRST_SLOT, LAST_SLOT + 1)]
    return render(request, "book.html", {"slots": slots})


def menu(request):
    menu_data = Menu.objects.all()
    return render(request, "menu.html", {"menu": menu_data})


def display_menu_item(request, pk):
    menu_item = get_object_or_404(Menu, pk=pk)
    return render(request, "menu_item.html", {"menu_item": menu_item})


def reservations(request):
    """Show every booking as raw JSON on the page."""
    bookings_data = [booking_to_dict(b) for b in Booking.objects.all()]
    return render(
        request,
        "reservations.html",
        {"bookings_json": json.dumps(bookings_data, indent=2)},
    )


def booking_to_dict(booking):
    return {
        "id": booking.pk,
        "first_name": booking.first_name,
        "reservation_date": booking.reservation_date.isoformat(),
        "reservation_slot": booking.reservation_slot,
    }


def _parse_iso_date(value):
    """Return a date for a YYYY-MM-DD string, or None if it is not valid."""
    if not isinstance(value, str):
        return None
    try:
        return parse_date(value)
    except ValueError:  # well formed but impossible, e.g. 2026-02-30
        return None


def _validate_booking_payload(data):
    """Return (cleaned_values, errors) for a POSTed booking."""
    errors = {}

    first_name = data.get("first_name")
    if not isinstance(first_name, str) or not first_name.strip():
        errors["first_name"] = "First name is required."
    elif len(first_name.strip()) > 200:
        errors["first_name"] = "First name must be 200 characters or fewer."

    reservation_date = _parse_iso_date(data.get("reservation_date"))
    if reservation_date is None:
        errors["reservation_date"] = "Reservation date must be a valid YYYY-MM-DD date."

    slot = data.get("reservation_slot")
    try:
        if isinstance(slot, bool):
            raise TypeError
        slot = int(slot)
    except (TypeError, ValueError):
        slot = None
    if slot is None or not FIRST_SLOT <= slot <= LAST_SLOT:
        errors["reservation_slot"] = (
            f"Reservation slot must be a whole hour from {FIRST_SLOT} to {LAST_SLOT}."
        )

    cleaned = {
        "first_name": first_name.strip() if not errors.get("first_name") else None,
        "reservation_date": reservation_date,
        "reservation_slot": slot,
    }
    return cleaned, errors


def _create_booking(request):
    try:
        data = json.loads(request.body or b"")
    except (json.JSONDecodeError, UnicodeDecodeError):
        return JsonResponse({"error": "Request body must be valid JSON."}, status=400)
    if not isinstance(data, dict):
        return JsonResponse({"error": "Request body must be a JSON object."}, status=400)

    cleaned, errors = _validate_booking_payload(data)
    if errors:
        return JsonResponse(
            {"error": "Invalid booking data.", "errors": errors}, status=400
        )

    duplicate_error = JsonResponse(
        {
            "error": "This slot is already booked for the selected date. "
            "Please choose another time."
        },
        status=409,
    )
    if Booking.objects.filter(
        reservation_date=cleaned["reservation_date"],
        reservation_slot=cleaned["reservation_slot"],
    ).exists():
        return duplicate_error

    try:
        # The unique constraint is the final guard against two requests
        # racing for the same slot.
        with transaction.atomic():
            booking = Booking.objects.create(**cleaned)
    except IntegrityError:
        return duplicate_error

    return JsonResponse(booking_to_dict(booking), status=201)


@require_http_methods(["GET", "POST"])
def bookings(request):
    """JSON API for bookings.

    GET  /bookings                  -> all bookings
    GET  /bookings?date=YYYY-MM-DD  -> bookings on that date
    POST /bookings                  -> create a booking from a JSON body
    """
    if request.method == "POST":
        return _create_booking(request)

    queryset = Booking.objects.all()
    date_param = request.GET.get("date")
    if date_param:
        selected_date = _parse_iso_date(date_param)
        if selected_date is None:
            return JsonResponse(
                {"error": "date must be a valid YYYY-MM-DD date."}, status=400
            )
        queryset = queryset.filter(reservation_date=selected_date)

    return JsonResponse([booking_to_dict(b) for b in queryset], safe=False)


# --- REST API (Django REST Framework) ---------------------------------------


class MenuItemsView(generics.ListCreateAPIView):
    """GET /api/menu/ lists dishes (public). POST adds one (token required)."""

    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class SingleMenuItemView(generics.RetrieveUpdateDestroyAPIView):
    """GET /api/menu/<pk>/ is public. PUT, PATCH and DELETE need a token."""

    queryset = Menu.objects.all()
    serializer_class = MenuSerializer
    permission_classes = [IsAuthenticatedOrReadOnly]


class BookingViewSet(viewsets.ModelViewSet):
    """Full CRUD on /api/bookings/. Every request needs a token."""

    queryset = Booking.objects.all()
    serializer_class = BookingSerializer
    permission_classes = [IsAuthenticated]
