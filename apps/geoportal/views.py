from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView


class MapView(LoginRequiredMixin, TemplateView):
    """Carte interactive (réservée aux utilisateurs connectés)."""

    template_name = "geoportal/map.html"
