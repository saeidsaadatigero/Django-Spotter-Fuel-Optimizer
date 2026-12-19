
"""apps/fuel/management/commands/import_fuel_prices.py"""
from django.core.management.base import BaseCommand, CommandError

from apps.fuel.importers import FuelPriceCSVImporter


class Command(BaseCommand):
    help = "Import the fuel prices CSV (idempotent: safe to re-run)."

    def add_arguments(self, parser):
        parser.add_argument("--file", required=True, help="Path to the CSV file")

    def handle(self, *args, **options):
        file_path = options["file"]
        try:
            report = FuelPriceCSVImporter().run(file_path)
        except FileNotFoundError as exc:
            raise CommandError(f"File not found: {file_path}") from exc

        self.stdout.write(self.style.SUCCESS("Import complete:"))
        self.stdout.write(f"  Total source records:          {report.total_source_records}")
        self.stdout.write(f"  Full-duplicate rows removed:   {report.full_duplicate_records_removed}")
        self.stdout.write(f"  Excluded (non-US):             {report.excluded_non_us}")
        self.stdout.write(f"  Invalid records:               {report.invalid_records}")
        self.stdout.write(f"  Stations created:              {report.stations_created}")
        self.stdout.write(f"  Stations matched (existing):   {report.stations_updated}")
        self.stdout.write(f"  Prices created:                {report.prices_created}")
        self.stdout.write(f"  Import batch:                  {report.import_batch}")
