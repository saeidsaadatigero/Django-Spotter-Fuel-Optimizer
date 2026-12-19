
"""
apps/fuel/management/commands/geocode_stations.py

Resumable, rate-limited geocoding against Nominatim (OpenStreetMap).
Re-running only processes stations still in "pending" status, so it is
safe to Ctrl+C and restart. Respects Nominatim's usage policy: one
request per second, a real User-Agent header, and only as many requests
as there are stations (never re-geocodes a success/failure).
"""
import time

import requests
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone

from apps.fuel.models import FuelStation

NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"


class Command(BaseCommand):
    help = "Geocode FuelStation records with geocoding_status='pending'."

    def add_arguments(self, parser):
        parser.add_argument("--limit", type=int, default=None, help="Max stations to process this run")
        parser.add_argument("--delay", type=float, default=1.0, help="Seconds between requests (Nominatim policy: >=1)")

    def handle(self, *args, **options):
        qs = FuelStation.objects.filter(geocoding_status=FuelStation.GEOCODING_PENDING).order_by("id")
        if options["limit"]:
            qs = qs[: options["limit"]]

        total = qs.count()
        self.stdout.write(f"Geocoding {total} pending station(s)...")

        user_agent = getattr(settings, "GEOCODING_USER_AGENT", "spotter-fuel-route-assessment")
        delay = max(options["delay"], 1.0)

        done = 0
        for station in qs.iterator():
            query = f"{station.address}, {station.city}, {station.state}, USA"
            try:
                resp = requests.get(
                    NOMINATIM_URL,
                    params={"q": query, "format": "json", "limit": 1, "countrycodes": "us"},
                    headers={"User-Agent": user_agent},
                    timeout=10,
                )
                resp.raise_for_status()
                results = resp.json()
                if not results:
                    station.geocoding_status = FuelStation.GEOCODING_FAILED
                    station.geocoding_error = "No results from Nominatim"
                else:
                    station.latitude = float(results[0]["lat"])
                    station.longitude = float(results[0]["lon"])
                    station.geom = f"SRID=4326;POINT({station.longitude} {station.latitude})"
                    station.geocoding_status = FuelStation.GEOCODING_SUCCESS
                    station.geocoding_error = ""
            except Exception as exc:  # noqa: BLE001 -- log and continue, never crash the whole batch
                station.geocoding_status = FuelStation.GEOCODING_FAILED
                station.geocoding_error = str(exc)[:500]

            station.geocoded_at = timezone.now()
            station.save(update_fields=[
                "latitude", "longitude", "geom", "geocoding_status", "geocoding_error", "geocoded_at",
            ])
            done += 1
            if done % 50 == 0:
                self.stdout.write(f"  ...{done}/{total}")
            time.sleep(delay)

        self.stdout.write(self.style.SUCCESS(f"Done. Processed {done} station(s)."))
