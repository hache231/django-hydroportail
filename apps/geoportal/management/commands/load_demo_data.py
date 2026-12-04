from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.geoportal.importers import import_dataset

DEFAULT_DIRECTORY = Path(settings.BASE_DIR) / "data" / "demo"


class Command(BaseCommand):
    help = "Charge le jeu de données fictif (République démocratique de Drissu). Idempotent."

    def add_arguments(self, parser):
        parser.add_argument(
            "--directory",
            type=Path,
            default=DEFAULT_DIRECTORY,
            help="Dossier contenant les fichiers GeoJSON (par défaut : data/demo).",
        )

    def handle(self, *args, directory: Path, **options):
        if not directory.is_dir():
            raise CommandError(f"Dossier introuvable : {directory}")

        report = import_dataset(directory)
        self.stdout.write(
            self.style.SUCCESS(
                f"{report.provinces} provinces, {report.territories} territoires, "
                f"{report.sectors} secteurs et {report.stations} points de distribution importés."
            )
        )
