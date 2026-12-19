# Fuel optimization

Index the full-resolution road geometry with a spherical KD-tree. Assign each candidate to its nearest route vertex and scale cumulative polyline mileage to OSRM’s reported distance. The distance from the pump to this vertex approximates one-way access. Actual access roads and interchanges can increase that distance.

Sort stations by highway milepost. At each station the mixed-integer model chooses whether to visit, how many miles of fuel to purchase, and the fuel remaining when the vehicle rejoins the highway. Skipping the station costs no access miles. Visiting burns the estimated access distance twice. Constraints enforce arrival at the pump before purchasing, tank capacity immediately after purchasing, and enough remaining fuel to reach the destination.

SciPy’s HiGHS solver minimizes the sum of miles purchased times USD per gallon divided by mpg. Each constraint uses only nearby variables, so the constraint matrix is sparse. The estimated optimum is conditional on the chosen main route, known station locations, and the access-distance model. The input price file has no timestamp. The total is spending during the trip and excludes the value of starting inventory.
