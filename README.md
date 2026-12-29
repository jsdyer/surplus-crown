# Surplus Crown

[Open Surplus Crown](https://coolcode.ca/surplus-crown/)

Browse federal housing sites and sale listings by province or territory. Compare federal parcels across Canada and chart Nova Scotia disposal prices by fiscal year.

<!-- coolcode:guide -->
Type a place while the records load. The list and map use your latest search as soon as the records arrive. Open Familiar places to see which block at Shannon Park appears in the housing file, what the government asked for land near the Garden City Skyway or how Nova Scotia recorded a dollar at Sable River. Try Brandon to see a sale listing alongside a housing proposal in Manitoba. Compare Tremblay Road in Ottawa or 44 Street in Yellowknife to see why addresses alone can be misleading. Compare Port Moody Postal Station with its federal directory parcel to inspect the buildings alongside the housing stage. Open Public land over time to inspect Nova Scotia disposal counts, median prices and $1 entries by fiscal year. A missing listing has no confirmed sale outcome.
<!-- /coolcode:guide -->

## Find a record

Search by place, address, property number or file as soon as the page opens. **Find** or Enter jumps to a single record or the matching list. Matches show their status or the published price and its basis. Open a record to see the publisher, federal comparison when available, and source file. **Copy link** shares the record ID without your search or filters. Expand its details for location notes and any observed changes. The map, CSV and advanced filters are still available. Shared records and selected years lead on phones. Keep the edition date and price basis visible when updating this layout.

## [Familiar places](https://coolcode.ca/surplus-crown/familiar/)

Edit `web/familiar.json` to add a stable anchor, exact record ID, reader label and question or observation. Check the story against the current source before changing it. The first three available places appear beside the search. Each build reads current fields from the edition and skips missing IDs. Removing a record cannot establish a sale. Use the normal build and publication procedure below.

## Compare the two federal files

[Follow a federal property](https://coolcode.ca/federal-property-atlas/compare/) reads the deployed editions of both tools when you open it. Try [Port Moody](https://coolcode.ca/federal-property-atlas/compare/?region=BC&property=62889) or [Greenwood](https://coolcode.ca/federal-property-atlas/compare/?region=NS&property=02717). Search either name, filter by province or switch to numbers present in just one tool. Links preserve the search in the address. Reopening or sharing one sends those terms to CoolCode.

The comparison groups by province and the full federal property number, preserving leading zeros and all parcels. A housing proposal can cover only part of a larger property. The two publishers can give different names, points and dates. A shared number alone establishes neither vacancy nor sale. Browse federal listings in every represented province or territory. Try [Brandon](https://coolcode.ca/federal-property-atlas/compare/?region=MB&property=12455) for two listings under one number. The parcel directory covers all ten provinces and three territories. Listings vary by region. The comparison keeps unnumbered listings separate and excludes provincial disposals. Try [Tremblay Road](https://coolcode.ca/federal-property-atlas/compare/?region=ON&property=16686) for several Ottawa listings under one number. A missing match cannot establish a disposal. The build adds comparison links to each federal listing using the region names in scripts/edition.py. If publishers change their spellings, check the Atlas codes there and rerun the build and tests. No address or proximity guesses are used.

Both tools retain their own weekly refresh. For local comparison testing serve their built directories under sibling paths named `federal-property-atlas` and `surplus-crown` on the same origin.


## Using the records

The three collections represent different events. Federal listings use published asking prices and are mapped only if an exact DFRP property number yields one coordinate-bearing parcel. The Public Land Bank layer includes the statuses actually returned by its service, including completed cases. Housing suitability does not establish vacancy, sale terms or transfer of title. Nova Scotia disposals have fiscal years and prices as filed. Recipients and mailing addresses are excluded. That table has no coordinates, and county-level locations do not identify a parcel. The weekly job preserves the first observed date of each changed federal listing status or asking price, with a separate label if the item disappears. Historical events before the first capture need other evidence. The same underlying property can appear in two source collections.

Search, filter and download every matching record. Selecting a result exposes a shareable record URL. The local Natural Earth backdrop and zoomable point groups work from the deployed files. The optional street-map switch requests tiles from OpenStreetMap. Sources without coordinates still appear in the list and export.

## Charts and observation dates

[Public land over time](https://coolcode.ca/surplus-crown/trends/) links every bar to the contributing records. Use the chart CSV for period totals and the main browser for individual records. Search and chart controls work in the browser. Shareable URLs include the search terms, so opening a link sends those terms to the site.

Nova Scotia fiscal counts include every matching disposal row in the current file. Location filters use the labels as filed. Price summaries parse one complete dollar amount, optionally marked as funds deemed paid or land exchange. Unclear values stay out of arithmetic and can be inspected separately. The median uses the middle value or the mean of the two middle values. Price calculations use integer cents before division. A median can fall between cents and the chart rounds its label to cents. These nominal contract amounts can include non-cash and $1 transfers. They cannot establish market values or cash proceeds.

Federal observations are reconstructed from each record’s status and asking-price history at the end of each saved UTC check date. A successful refresh records that date in `data/status.json` even if no status changed. Multiple checks on one date share the last state. The initial dates come from verified editions 29694bb, bcbe85b, eaf10cc and c484cd8, each with identical record bytes. We never fill unobserved dates. Changes compare consecutive saved dates and returning records count as additions. A change to asking-price text can include a formatting change. Searches and geography filters use the latest saved descriptive fields. The first check has no comparison baseline.

## Sources and verification

- [Federal real estate for sale](https://open.canada.ca/data/en/dataset/e7a3accb-d419-4d8a-b612-0a601ba4540c)
- [Canada Public Land Bank](https://www.canada.ca/en/public-services-procurement/services/infrastructure-buildings/public-lands-homes/bank-mapping-tool.html)
- [Nova Scotia real property disposals](https://data.novascotia.ca/d/2kw3-tjdw)

Contains information licensed under the [Open Government Licence – Canada](https://open.canada.ca/en/open-government-licence-canada). Nova Scotia records are licensed under the [Nova Scotia Open Government Licence](https://novascotia.ca/opendata/licence.asp). Housing locations, identifiers and public project-stage facts are attributed to PSPC’s Canada Public Land Bank. The ArcGIS publisher describes this layer as a reference. Province and state outlines derive from the [Natural Earth 1:50m admin-1 with lakes](https://www.naturalearthdata.com/) public-domain dataset. The bundled [Leaflet](https://leafletjs.com/) license is in web/vendor/LICENSE. The street layer contains © OpenStreetMap contributors.

The site derives dates and counts from each successfully retrieved edition. A weekly GitHub Actions job fetches and validates the source files, checks the app and commits the resulting snapshot. A failed refresh leaves the last working deployment available. The static build expands checked-in regional gzip files. No registration or API key is required.

Run `python scripts/refresh.py` to retrieve sources, `python -m unittest discover -s tests` and `node --test tests/*.test.mjs` for validation, and `python scripts/build.py` to build the site. For local preview run `python -m http.server --directory dist`.

<!-- schedule-reliability -->
## Schedule reliability

GitHub Actions schedules refreshes through [pages.yml](.github/workflows/pages.yml). GitHub can disable public schedules after 60 days of inactivity. The weekly [schedule guard](.github/workflows/schedule-guard.yml) asks GitHub to keep the listed workflows and the guard itself enabled. It can restore workflows disabled for inactivity, respects manual disables and never collects data.

The [CoolCode VPS watchdog](https://github.com/jsdyer/jsdyer.github.io/tree/main/services/refresh-watchdog) checks the central registry every five minutes. With GitHub App access, it can request an overdue run through GitHub Actions after a grace period. A dispatch alone does not confirm publication. Compare the [run history](https://github.com/jsdyer/surplus-crown/actions) with the [published freshness data](https://coolcode.ca/surplus-crown/data/status.json).
<!-- /schedule-reliability -->

Each source download, including the independent federal sales table, retries once after a connection failure or a temporary server error. A second failure stops publication unless the separate PSPC sales page times out and the unchanged file passes the checks below. An empty list requires review before the archive can mark every property as unlisted. The importer also rejects repeated property numbers and inconsistent row widths.

Nova Scotia publishes the [full CSV export](https://data.novascotia.ca/api/v3/views/2kw3-tjdw/export.csv) through its v3 endpoint. The collector uses the same dataset and column names as earlier editions. Each live download is checked against the [published row count](https://data.novascotia.ca/resource/2kw3-tjdw.json?$select=count(*)) before filtering. A mismatch blocks the update.

### Reconcile before updating history

Each weekly check compares the [federal sales table](https://www.canada.ca/en/public-services-procurement/services/goods-sale/federal-properties-sale.html) with the CSV by province, city, address, listing type and asking price, ignoring row order. The page shortens “Land (vacant)” to “Land”. Differences in case, spacing, hyphens and currency formatting are normalized only for this comparison. The federal property number remains the sale history key.

If the separate HTML page times out twice, the importer can use a match from the last eight days (one weekly interval plus one day). The newly downloaded CSV must have exactly the same SHA-256 digest and the same active IDs and listing fields. The site shows the original comparison date. Reusing a check never extends it. Missing evidence, changed listings, a malformed page or an actual disagreement stop publication.

The Public Land Bank query must return exactly the object IDs from a separate ID-only request for this layer. Those IDs verify completeness within this download only. History uses the published unique listing ID, preserving leading zeros and separate listings under the same property number. A conflicting property number or location, or a new key replacing a disappeared listing at the same location, requires review. Addresses never establish a historical match. Publisher corrections may need review too.

Both the refresh and the offline build verify stored states and reconcile incoming counts with retained unlisted records. See [source counts and check URLs](https://coolcode.ca/surplus-crown/data/status.json). A rejected update leaves the previous published edition available. These checks cannot detect an omission shared by both publisher views. For a local replay, set `COOLCODE_SOURCE_DIR` to a directory containing `sale.csv`, `sale-list.html`, `dfrp.zip`, `banksites.json`, `bank-ids.json`, `ns.csv` and `ns-count.json` from the same check.
