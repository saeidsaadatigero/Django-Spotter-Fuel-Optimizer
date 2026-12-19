# Four-minute Loom walkthrough

Import spotter_collection.json into Postman and start the local server using the project README.

| Time | Demonstration |
| --- | --- |
| 0:00–0:35 | Send Health Check. Open the Los Angeles to Denver request and explain the two coordinate pairs and default vehicle. |
| 0:35–1:35 | Send the request. Show the station names, price, gallons and total USD. Open map_url in a browser. Click a fuel stop. |
| 1:35–2:10 | Send LA to Vegas. Explain why an initially full tank gives zero purchases. |
| 2:10–3:00 | Show the source CSV, then the import command and bundled coordinate index. Explain the coverage limit. |
| 3:00–3:45 | Open apps/routing/providers.py and apps/optimization/algorithms.py. Explain the single cached route lookup and the fuel constraint on arrival at each pump. |
| 3:45–4:00 | Show the test result and the repository. |
