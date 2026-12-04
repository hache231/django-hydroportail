from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET
from django.views.generic import TemplateView


class HomeView(TemplateView):
    template_name = "core/home.html"


@require_GET
def healthz(request: HttpRequest) -> JsonResponse:
    """Sonde de disponibilité pour le reverse proxy et l'orchestrateur."""
    return JsonResponse({"status": "ok"})
