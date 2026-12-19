
"""
apps/fuel/importers.py

Idempotent CSV importer implementing the rules from
docs/requirements-analysis.md: exact-duplicate-row removal, US-only
scope, (opis_id, address) as the station identity key, and every valid
price row preserved (never overwritten).
"""
from __future__ import annotations

import csv
import uuid
from dataclasses import dataclass, field

from .models import FuelPrice, FuelStation

US_STATES = {
    "AL", "AK", "AZ", "AR", "CA", "CO", "CT", "DE", "FL", "GA", "HI", "ID", "IL", "IN", "IA",
    "KS", "KY", "LA", "ME", "MD", "MA", "MI", "MN", "MS", "MO", "MT", "NE", "NV", "NH", "NJ",
    "NM", "NY", "NC", "ND", "OH", "OK", "OR", "PA", "RI", "SC", "SD", "TN", "TX", "UT", "VT",
    "VA", "WA", "WV", "WI", "WY", "DC",
}


@dataclass
class ImportReport:
    total_source_records: int = 0
    full_duplicate_records_removed: int = 0
    excluded_non_us: int = 0
    invalid_records: int = 0
    stations_created: int = 0
    stations_updated: int = 0
    prices_created: int = 0
    import_batch: str = field(default_factory=lambda: uuid.uuid4().hex[:12])


def _normalize(value: str) -> str:
    return " ".join(value.strip().split())


class FuelPriceCSVImporter:
    def run(self, file_path: str) -> ImportReport:
        report = ImportReport()
        seen_full_rows = set()

        with open(file_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                report.total_source_records += 1

                opis_id_raw = _normalize(row.get("OPIS Truckstop ID", ""))
                name = _normalize(row.get("Truckstop Name", ""))
                address = _normalize(row.get("Address", ""))
                city = _normalize(row.get("City", ""))
                state = _normalize(row.get("State", "")).upper()
                rack_id_raw = _normalize(row.get("Rack ID", ""))
                price_raw = _normalize(row.get("Retail Price", ""))

                full_row_key = (opis_id_raw, name, address, city, state, rack_id_raw, price_raw)
                if full_row_key in seen_full_rows:
                    report.full_duplicate_records_removed += 1
                    continue
                seen_full_rows.add(full_row_key)

                if state not in US_STATES:
                    report.excluded_non_us += 1
                    continue

                try:
                    opis_id = int(opis_id_raw)
                    rack_id = int(rack_id_raw)
                    price = float(price_raw)
                    if price <= 0:
                        raise ValueError("non-positive price")
                except (ValueError, TypeError):
                    report.invalid_records += 1
                    continue

                station, created = FuelStation.objects.get_or_create(
                    opis_truckstop_id=opis_id,
                    address=address,
                    defaults={
                        "name": name,
                        "city": city,
                        "state": state,
                        "rack_id": rack_id,
                    },
                )
                if created:
                    report.stations_created += 1
                else:
                    report.stations_updated += 1

                FuelPrice.objects.create(
                    station=station,
                    price_per_gallon=price,
                    import_batch=report.import_batch,
                )
                report.prices_created += 1

        return report
