from django.conf import settings
from django.contrib.auth.mixins import LoginRequiredMixin
from django.views.generic import TemplateView

# Couleur et libellé de chaque type de point (clé : nom du StationType).
STATION_TYPE_STYLES = {
    "Station-service": {"color": "#0E6E8C", "label": "Station-service"},
    "Dépôt": {"color": "#7C3AED", "label": "Dépôt"},
    "Détaillant": {"color": "#B45309", "label": "Détaillant"},
}
DEFAULT_TYPE_COLOR = "#475569"


class MapView(LoginRequiredMixin, TemplateView):
    """Carte interactive (réservée aux utilisateurs connectés)."""

    template_name = "geoportal/map.html"

    def get_context_data(self, **kwargs):
        context = super().get_context_data(**kwargs)
        context["map_config"] = {
            "api": "/api",
            "tiles": {
                "url": settings.MAP_TILE_URL,
                "attribution": settings.MAP_TILE_ATTRIBUTION,
            },
            "typeStyles": STATION_TYPE_STYLES,
            "defaultTypeColor": DEFAULT_TYPE_COLOR,
        }
        return context
