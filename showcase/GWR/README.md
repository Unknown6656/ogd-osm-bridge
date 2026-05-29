# Showcase "Eidg. Gebäude- und Wohnungsregister (GWR)"

This is a demonstration on how to use the `osmpid` package to enrich and validate OGD data by example of the "Eidg. Gebäude- und Wohnungsregister (GWR)" dataset of the Swiss federal government.

## Dataset

All buildings of Canton Appenzell Innerrhoden with their address and some additional metadata.

- Source: https://www.housing-stat.ch/de/data/supply/public.html
- Dataset: 3101 (Appenzell Innerrhoden)
- Used: `eingang_entree_entrata.csv`
- Format: CSV

## Scripts

The script show a possible workflow: First, we need to enrich our dataset with an OSMPID (once). Then, we can validate the OSMPID manually or at a regular interval. It is up to the user how to react to OSPIDs that have changed.

- `matcher.py`: steps thought the CSV and tries to match the addresses to OSM objects using `nomatim` api*, if a valid match is found, generate a OSMPID for it and write the result back to a new CSV file with suffix `_matched.csv`.

\*Note: The matching from non-oms data is not part of `osmpid` package and depends on the use case and data quality. For demonstration purposes the [Nominatim API](https://nominatim.org/) is used, which is a free geocoding service based on OSM data. However, for production use, this is not recommended as it has [strict rate limits](https://operations.osmfoundation.org/policies/nominatim/).

- `validator.py`: takes the matched CSV file and validates the OSMPID using the `osmpid` package, writing the results to a new CSV file with suffix `_validated.csv`. The output of the validation is written in new columns `OSMPID_VALIDATION_RESULT` with the time of the validation in `OSMPID_VALIDATION_DATETIME`.