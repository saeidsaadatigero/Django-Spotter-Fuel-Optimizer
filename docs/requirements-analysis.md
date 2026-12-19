# Requirements Analysis — Spotter Fuel Route Optimization Assessment

**Phase:** 1 — Assessment Analysis
**Inputs inspected:** `Spotter Fuel Route Optimization API — Full Implementation Prompt` (the assessment brief), `fuel-prices-for-be-assessment.csv`
**Inputs NOT provided:** no separate README, email, or PDF from the assessment issuer was supplied beyond the brief itself. If one exists, it should be added and this document re-run.

---

## 1. Explicit Requirements vs. Assumptions vs. Engineering Recommendations

| #  | Item                                                                                   | Classification                                                                   | Source                                                        |
| -- | -------------------------------------------------------------------------------------- | -------------------------------------------------------------------------------- | ------------------------------------------------------------- |
| 1  | Route within the United States only                                                    | **Explicit requirement**                                                   | Brief, Section 3                                              |
| 2  | Separate Route Calculation service from Fuel Optimization service                      | **Explicit requirement**                                                   | Brief, Section 3                                              |
| 3  | `OPIS Truckstop ID` must not be treated as a unique DB identifier automatically      | **Explicit requirement**                                                   | Brief, Section 6                                              |
| 4  | Multiple prices per station must be preserved, not discarded                           | **Explicit requirement**                                                   | Brief, Section 6                                              |
| 5  | Geocoding pipeline required (CSV has no lat/lon)                                       | **Explicit requirement**                                                   | Brief, Section 7                                              |
| 6  | Real road routing (no straight-line/haversine as a substitute)                         | **Explicit requirement**                                                   | Brief, Section 8                                              |
| 7  | Optimization must be a constrained shortest-path/DP problem, not "cheapest N stations" | **Explicit requirement**                                                   | Brief, Section 9                                              |
| 8  | Django + DRF + PostgreSQL/PostGIS + OSRM + Celery/Redis stack                          | **Recommendation if no mandate exists**                                    | Brief, Section 4 — "if there are no technology restrictions" |
| 9  | 500-mile max range as a configurable default                                           | **Assumption carried from brief's own illustrative example**               | Brief, Section 9                                              |
| 10 | Price unit = USD per gallon                                                            | **Assumption — see §3.4 below; not stated anywhere in the CSV or brief** | Derived from data analysis                                    |
| 11 | Vehicle fuel-efficiency default (MPG)                                                  | **To be decided per request, no global default should be hardcoded**       | Engineering recommendation                                    |

No contradictions were found between the brief and the CSV. The one genuine ambiguity — price unit — is documented in §3.4 with the evidence used to resolve it, since getting this wrong would silently corrupt every cost calculation downstream.

---

## 2. CSV Structural Summary

| Metric                      | Value                                                                                                                                        |
| --------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Total rows                  | 8,151                                                                                                                                        |
| Columns                     | `OPIS Truckstop ID`, `Truckstop Name`, `Address`, `City`, `State`, `Rack ID`, `Retail Price` — exactly as the brief specifies |
| Missing values (any column) | **0** — the file has no nulls in any column                                                                                           |
| Column types                | `OPIS Truckstop ID` (int), `Rack ID` (int), `Retail Price` (float), rest are strings                                                   |

The absence of missing values does **not** mean the file is clean — see §3.

---

## 3. Data-Quality Findings

### 3.1 Full-duplicate rows

- **26 rows** are exact duplicates of another row in the file (every column identical).
- These collapse into **15 distinct duplicate-content groups** (group sizes: ten pairs, one triple, three groups of four, one group of six).
- **Decision:** these are safe to drop during import via an auditable dedup step (brief explicitly allows this), logged by batch so the removal is traceable.

### 3.2 `OPIS Truckstop ID` is not a stable 1:1 station key

- **6,738 unique IDs** across 8,151 rows.
- **678 IDs appear more than once** (2,091 rows total) — i.e. roughly 1 in 10 stations has multiple rows under the same ID.
- Of those 678 duplicate-ID groups:
  - **227 groups have different `Truckstop Name` values** for the same ID (e.g. ID `20`: `"PILOT TRAVEL CENTER #1243"` vs `"PILOT #1243"`; ID `159`: `"PILOT TRAVEL CENTER #87"` vs `"PILOT TRAVEL CENTERS #87"` — singular/plural and abbreviation drift, not different stations).
  - **597 groups have different `Retail Price` values** for the same ID — this is expected and must be preserved as separate `FuelPrice` records per the brief's explicit instruction; there is no effective-date column to tell us which is "current," so **all** are imported and the application layer will need a tie-breaking strategy (documented as a limitation, not silently resolved).
  - **0 groups have different `Address`** — this is the important finding: when the ID repeats, the address never disagrees. This confirms `OPIS Truckstop ID` **does** reliably identify a physical location even though the name string is inconsistent. The practical conclusion: `(OPIS Truckstop ID, Address)` is a trustworthy grouping key for "same station," while `Truckstop Name` alone is not — it should be normalized (case, whitespace, "TRAVEL CENTER" vs "TRAVEL CENTERS" vs blank) for display/dedup-detection purposes only, never used as a join key.

### 3.3 Geographic scope: US vs. Canada

- All 57 distinct state/province codes in the file are **valid** — zero codes fall outside the combined US + Canada list (no typos, no garbage codes).
- **9 Canadian provinces are present**: AB, BC, MB, NB, NS, ON, QC, SK, YT — **620 rows** (≈7.6% of the file).
- **Decision:** since the brief scopes the application to "routes within the United States" (Section 3), these 620 Canadian rows are **excluded from import**, not deleted from the source file, and counted explicitly in the data-quality report as "excluded by geographic scope" (per the brief's required report fields in Section 6).

### 3.4 Price unit — resolving an undocumented assumption

Neither the brief nor the CSV states the currency or unit of `Retail Price`. This matters because the optimization engine's entire cost objective depends on it. Evidence used to resolve it rather than guess:

- US rows: mean **$3.43**, range **$2.69–$6.40**.
- Canadian rows: mean **$4.31**, range roughly **$3.3–$5.3** (notably *higher*, not lower).
- If the file mixed USD/gallon (US) with CAD/liter (Canada), the Canadian numbers would be **far smaller** (a liter is ~3.8x smaller than a gallon, and CAD has historically traded near-par with USD for fuel purposes) — roughly $1.00–$1.50, not $3.3–$5.3.
- The fact that Canadian prices are in the *same order of magnitude* and *higher* (consistent with real-world cross-border diesel price differentials) strongly suggests **the entire file uses one consistent unit: USD per gallon**, most likely diesel, consistent with OPIS truckstop fuel datasets.
- **This is still an assumption, not a confirmed fact** — it is documented here and in `docs/assumptions-and-limitations.md` rather than silently hardcoded, and the Canadian-row exclusion in §3.3 makes the ambiguity moot for V1 scope regardless.

### 3.5 Text-normalization issues (whitespace, casing)

| Column         | Rows with leading/trailing whitespace |
| -------------- | ------------------------------------- |
| Truckstop Name | 3                                     |
| Address        | 97                                    |
| City           | 1,256                                 |
| State          | 0                                     |

City names carry the most whitespace noise (≈15% of rows) — the import pipeline must `.strip()` every text field before storage and before constructing geocoding queries, or Nominatim/OSRM query strings will silently fail or degrade in accuracy.

### 3.6 Price outliers

No rows fall below $1.00 or above $10.00 — **no extreme outliers** requiring manual review. The data is clean on this dimension.

### 3.7 Rack ID

306 unique Rack IDs, all positive integers in a sane range (10–982). Likely a supplier/terminal reference, not a station identifier. No issues found; will be stored as an informational field, not used for station identity.

---

## 4. Data-Quality Report (format required by brief §6)

| Metric                                                | Count                                          |
| ----------------------------------------------------- | ---------------------------------------------- |
| Total source records                                  | 8,151                                          |
| Full-duplicate records (to be removed)                | 26                                             |
| Records excluded by geographic scope (Canada)         | 620                                            |
| Valid US records after dedup + scope filter           | 7,505                                          |
| Unique stations (by `OPIS Truckstop ID`, US-scoped) | ~6,097 (pending exact recount post-filter)     |
| Records requiring geocoding                           | = valid US records (CSV has no lat/lon at all) |
| Records with missing required fields                  | 0                                              |

This table will be regenerated programmatically by `scripts/validate_dataset.py` and `manage.py import_fuel_prices` in Phase 3 — the numbers above are the target the automated report must reproduce exactly, so they double as an acceptance test for that script.

---

## 5. Requirements-to-Implementation Checklist

- [ ] CSV importer treats `(OPIS Truckstop ID, normalized Address)` as the station grouping key, never `OPIS Truckstop ID` alone and never `Truckstop Name`
- [ ] Importer preserves every price row as a separate `FuelPrice` record linked to its `FuelStation`
- [ ] Importer excludes Canadian-province rows, logs the exclusion count
- [ ] Importer deduplicates exact full-row duplicates only, with an audit log of what was removed
- [ ] Importer strips whitespace on all text fields before storage
- [ ] Price unit assumption (USD/gallon) is documented in `docs/assumptions-and-limitations.md`, not just in code comments
- [ ] Geocoding pipeline runs separately from import, is resumable, and never fabricates coordinates for the ~620 excluded or any failed rows
- [ ] Data-quality report command reproduces the exact counts in §4

---

## 6. Open Questions for the Assessment Issuer (document, don't block on)

None are blocking — the brief is self-consistent and the CSV matches its documented schema exactly. The only ambiguity (price unit) has been resolved with documented evidence in §3.4 and does not require a stop-and-ask, per the brief's own instruction to "make the safest reasonable assumption" for non-blocking ambiguities.
