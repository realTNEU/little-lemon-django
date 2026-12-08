from django.shortcuts import get_object_or_404, render

from .models import Menu


def home(request):
    return render(request, "index.html")


def about(request):
    return render(request, "about.html")


def book(request):
    return render(request, "book.html")


def menu(request):
    menu_data = Menu.objects.all()
    return render(request, "menu.html", {"menu": menu_data})


def display_menu_item(request, pk):
    menu_item = get_object_or_404(Menu, pk=pk)
    return render(request, "menu_item.html", {"menu_item": menu_item})
