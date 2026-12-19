# Station data

The assessment file supplies station identities and retail prices in USD per gallon. Normalize whitespace, drop duplicate source rows, and keep records in the 50 states and DC. Identify stations by OPIS ID and address. Since the file has no timestamps, select the last distinct price row for each station. An atomic transaction and a unique file digest make repeating an import safe.

The bundled coordinates are an offline join. Each coordinate record uses the same OPIS ID and normalized address as the price importer. Stations without a match stay pending. The request handler considers only located stations.

- TA and Petro coordinates use unique brand, city and state matches on both sides of the [TravelCenters location inventory](https://services1.arcgis.com/4yjifSiIG17X0gW4/arcgis/rest/services/TravelCentersofAmerica_Location_Master_11_8/FeatureServer).
- The additional Green River match uses the operator listing for [Pilot #892](https://locations.pilotflyingj.com/us/ut/green-river/1085-e-main-st).
- Pilot, Flying J and Love’s coordinates are adapted from ScrapeTable’s December 2026 US directories under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Extracted the coordinates and matched chain, store number, city and state to the supplied CSV. [Pilot Flying J](https://www.scrapetable.com/locations/pilot-flying-j) · [Love’s](https://www.scrapetable.com/locations/loves)
- Endpoint checks use simplified [US state polygons](https://github.com/PublicaMundi/MappingAPI/blob/master/data/geojson/us-states.json). Points close to a coastline or border can be misclassified.
