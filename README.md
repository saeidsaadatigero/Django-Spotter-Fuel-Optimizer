# Spotter Fuel Route Optimizer

![1797709798994](image/README/1797709798994.png)

Plan a US road trip with a 500-mile tank and 10 mpg. The Django API returns the route, an interactive map, fuel purchases at named stations, and the estimated amount paid in USD. The optimizer uses the assessment CSV for every price.

## Run locally

![1797712040525](image/README/1797712040525.png)

Use Python 3.14. The local configuration uses SQLite. From the repository root on Windows, run:

```powershell
py -3.14 -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py import_fuel_prices --file data/raw/fuel-prices-for-be-assessment.csv
python manage.py runserver
```

Alternatively, run `docker compose up --build`. The local demo listens at http://127.0.0.1:8000/. The API explorer is at [/api/docs/](http://127.0.0.1:8000/api/docs/).

## Try a multi-stop trip

![1797712138099](image/README/1797712138099.png)

Import [the Postman collection](postman/spotter_collection.json) and send **Los Angeles to Denver**. Open the returned `data.map_url` in a browser and click a pump marker to see the purchase. The browser needs internet access for Leaflet and OpenStreetMap tiles.

```http
POST /api/v1/routes/optimize-fuel/
Content-Type: application/json

{
  "origin": {"latitude": 34.0522, "longitude": -118.2437},
  "destination": {"latitude": 39.7392, "longitude": -104.9903}
}
```

A live run produced a 1,016.40-mile route and $179.83 in purchases across two stops. The starting tank is full, so this figure excludes the fuel already aboard. The LA-to-Las Vegas request illustrates a trip with zero purchases. To change the initial fuel, pass a `vehicle` object with `starting_fuel_miles`.

## Data and calculation

![1797711980926](image/README/1797711980926.png)

The importer reads 8,151 source records and creates 6,626 US stations and 7,505 price observations. The bundled coordinate index covers 1,301 stations. A plan minimizes purchases among these located candidates. Coverage varies by region. A 422 response means the available stations and starting fuel cannot cover the trip. [Data sources and matching](docs/data-pipeline.md)

Each new endpoint pair needs one OSRM request. Successful route geometry is cached per process for one hour. The database supplies prices and coordinates locally. The map shows the main driving route and station locations. The solver budgets fuel for estimated access to each station in both directions. [Algorithm](docs/algorithm.md) · [API contract](docs/api.md)

## Verify

```powershell
python manage.py check
python -m pytest
```

See the [four-minute recording guide](postman/README.md) for the Postman demo.
