import segno
from django.conf import settings
from django.urls import reverse
from django.utils.safestring import SafeString, mark_safe


def menu_url() -> str:
    """The full address of the menu: what the QR code holds."""
    return settings.SITE_URL + reverse("home")


def menu_qr_svg() -> SafeString:
    """The QR code of the menu's address, as an <svg> to put inside a page."""
    qr = segno.make_qr(menu_url())
    # Safe: segno draws the SVG from our own settings, with nothing a user typed.
    return mark_safe(qr.svg_inline(scale=8, border=2, light="white"))
