from django.http import HttpRequest, JsonResponse
from django.views.decorators.http import require_GET


@require_GET
def healthz(request: HttpRequest) -> JsonResponse:
    """Sonde de disponibilité pour le reverse proxy et l'orchestrateur."""
    return JsonResponse({"status": "ok"})
