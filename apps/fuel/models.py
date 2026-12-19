
"""
apps/fuel/models.py

FuelStation identity key is (opis_truckstop_id, address) -- NOT
opis_truckstop_id alone -- per the data-quality finding in
docs/requirements-analysis.md section 3.2: the same physical station can
appear under slightly different name strings (e.g. "PILOT TRAVEL CENTER
#1243" vs "PILOT #1243") but the address never disagrees when the ID
repeats, while the name does in ~1/3 of duplicate-ID groups.

FuelPrice is append-only: every valid CSV row becomes its own row here,
never overwritten. "Current price" for a station is the FuelPrice with
the highest id (import order used as a recency proxy, since the source
CSV has no effective-date column -- documented assumption, see
docs/assumptions-and-limitations.md).
"""
from django.contrib.gis.db import models as gis_models
from django.db import models


class FuelStation(models.Model):
    GEOCODING_PENDING = "pending"
    GEOCODING_SUCCESS = "success"
    GEOCODING_FAILED = "failed"
    GEOCODING_STATUS_CHOICES = [
        (GEOCODING_PENDING, "Pending"),
        (GEOCODING_SUCCESS, "Success"),
        (GEOCODING_FAILED, "Failed"),
    ]

    opis_truckstop_id = models.IntegerField()
    name = models.CharField(max_length=255)
    address = models.CharField(max_length=255)
    city = models.CharField(max_length=128)
    state = models.CharField(max_length=2)
    rack_id = models.IntegerField()

    # Plain floats for fast numpy-based corridor math (apps/optimization/corridor.py),
    # kept alongside the PostGIS point for spatial indexing / future GIS queries.
    latitude = models.FloatField(null=True, blank=True)
    longitude = models.FloatField(null=True, blank=True)
    geom = gis_models.PointField(geography=True, srid=4326, null=True, blank=True)

    geocoding_status = models.CharField(
        max_length=16, choices=GEOCODING_STATUS_CHOICES, default=GEOCODING_PENDING, db_index=True
    )
    geocoding_error = models.TextField(blank=True, default="")
    geocoded_at = models.DateTimeField(null=True, blank=True)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["opis_truckstop_id", "address"], name="unique_station_by_opis_id_and_address"
            )
        ]
        indexes = [
            models.Index(fields=["latitude", "longitude"]),
            models.Index(fields=["state"]),
        ]

    def __str__(self):
        return f"{self.name} ({self.city}, {self.state})"


class FuelPrice(models.Model):
    station = models.ForeignKey(FuelStation, on_delete=models.CASCADE, related_name="prices")
    price_per_gallon = models.DecimalField(max_digits=7, decimal_places=4)
    import_batch = models.CharField(max_length=64, db_index=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-id"]

    def __str__(self):
        return f"{self.station_id}: ${self.price_per_gallon}"
