# Assumptions and limitations

The default tank contains 50 gallons at departure. Fuel already in the tank incurs no purchase cost during the trip. Prices come from the supplied CSV. The optimizer considers stations with known coordinates near one OSRM driving route. Straight-line station access approximates the detour, and the route duration excludes time spent refueling. The public OSRM service requires internet access and may be unavailable. Set OSRM_BASE_URL to use another OSRM instance.
