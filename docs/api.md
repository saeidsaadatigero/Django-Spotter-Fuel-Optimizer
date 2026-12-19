# API contract

POST JSON to `/api/v1/routes/optimize-fuel/`. Both `origin` and `destination` require numeric latitude and longitude within the bundled US boundaries. Optional vehicle fields are `mpg` (10), `max_range_miles` (500), `starting_fuel_miles` (defaults to full), and `max_detour_miles` (15 miles one way).

On success, `data.route` contains the main route distance in miles, duration in minutes and geometry in [latitude, longitude] order. Each fuel stop includes the station coordinates, USD per gallon, gallons purchased, cost, highway milepost, and estimated one-way access distance. The total is the sum of the purchases rounded to cents per stop. Temporary map URLs are cached for up to 24 hours and may be evicted sooner.

Invalid inputs return 400. A gap in available fuel coverage returns 422. Routing-provider failures return 502. GET `/api/v1/health/` checks that the application responds.
