# Request flow

DRF validates the two locations and vehicle inputs. The routing provider loads a cached route or fetches one from OSRM. The view filters located stations by the route bounding box, loads their prices, and projects candidates to mileposts. The fuel optimizer operates on ordinary Python records independently of the database. The view serializes the chosen purchases and caches a map snapshot for a subsequent browser GET. The import command prepares the database before the server receives traffic.
