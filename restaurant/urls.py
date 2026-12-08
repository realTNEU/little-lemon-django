from django.urls import path

from . import views

urlpatterns = [
    path("", views.home, name="home"),
    path("about/", views.about, name="about"),
    path("book/", views.book, name="book"),
    path("menu/", views.menu, name="menu"),
    path("menu_item/<int:pk>/", views.display_menu_item, name="menu_item"),
    path("reservations/", views.reservations, name="reservations"),
    path("bookings", views.bookings, name="bookings"),
    # REST API
    path("api/menu/", views.MenuItemsView.as_view(), name="api-menu"),
    path("api/menu/<int:pk>/", views.SingleMenuItemView.as_view(), name="api-menu-detail"),
]
