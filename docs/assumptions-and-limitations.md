
# Assumptions and Limitations

- Routing: OSRM public demo server (router.project-osrm.org), free, no
  key. Exactly one call per request. Not intended for production load
  per OSRM's own usage policy -- swap via the OSRM_BASE_URL setting.
- Geocoding: Nominatim (OpenStreetMap), rate-limited to 1 req/sec,
  resumable via `geocoding_status`. Run once offline
  (`manage.py geocode_stations`), not during request handling.
- Price unit: assumed USD per gallon (see docs/requirements-analysis.md
  section 3.4 for the evidence).
- "Current price" per station: most recently inserted FuelPrice row
  (no effective-date column in the source CSV).
- Detour distance: straight-line (haversine) from the route polyline to
  the station, not an actual road-network detour distance.
- Vehicle starts with `starting_fuel_miles` of fuel (default: a full
  tank), free -- not purchased as part of the trip's cost.
