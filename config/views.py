from django.http import HttpRequest, HttpResponse
from django.shortcuts import render


def home(request: HttpRequest) -> HttpResponse:
    """A placeholder at `/`. Issue 006 replaces it with the menu (same name)."""
    return render(request, "home.html")
