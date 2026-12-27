# Airports – Notes
Author: Barış İncekarasulu

## Data source

- File: `data/airports.dat` (OpenFlights)
- Total rows in the file: **7,698** (14 columns, no header, `\N` means NULL)

## Data check results

Checked with `check/airport_check.py`.

| Check                                   | Rows  | What we do                                   |
| --------------------------------------- | ----- | -------------------------------------------- |
| Repeated airport id, IATA or ICAO code  | 0     | Nothing to do                                |
| Name, country or coordinates missing    | 0     | Nothing to do                                |
| Value outside the rules of the table    | 0     | Nothing to do                                |
| IATA code is missing (`\N`)             | 1,626 | Load as NULL                                 |
| ICAO code is missing (`\N`)             | 1     | Load as NULL                                 |
| City is empty                           | 49    | Load as NULL                                 |
| DST code is missing (`\N`)              | 353   | Load as NULL                                 |
| Time zone name and UTC offset missing   | 353   | Load with `time_zone_id = NULL`              |
| Only the time zone name is missing      | 668   | Keep the UTC offset, name is NULL            |

## Country names

- `airports.dat` and `countries.dat` wrote 20 country names differently.
  This affected 147 airports.
- The loader finds the country by its name, so these airports would have been skipped.
- We changed these 20 names in `data/airports.dat` to the spelling in `countries.dat`.
  Now every airport has a country.

## Airport codes

- Many small airports have no IATA code in real life, so we did not fill in the
  missing ones. UNIQUE allows many NULL values in MySQL.
- IATA codes can contain digits, because one airport in the data does
  (Dunnville Airport, `DU9`).
- ICAO codes can have 3 or 4 characters, because 5 airports have 3 (for example `Q51`).
- Atatürk Airport has the code **ISL** and the new Istanbul Airport has **IST**.
  The route data is from 2014, so the old Istanbul routes belong to ISL and IST has
  no routes.

## Time zones

- The time zone name and the UTC offset are in a separate table, `time_zone`.
  Many airports share the same pair, so `airport` only keeps `time_zone_id`.
- The name alone is not enough to find the offset: `Europe/Istanbul` is in the file
  with both +2 and +3. For this reason UNIQUE is on the name and the offset together.
- The file has **344** different pairs.
- `dst` stays in the `airport` table.

## Loading

Loaded with `load/load_airports.py` (the `country` table must be loaded first).

| Result                   | Rows  |
| ------------------------ | ----- |
| Rows in `airports.dat`   | 7,698 |
| Loaded airports          | 7,698 |
| Skipped airports         | 0     |
| Rows in `time_zone`      | 344   |

- The airport ids of OpenFlights are kept, because `routes.dat` uses them.
- Coordinates are saved with 6 decimal places.
- The loader can run again: it updates an airport that is already in the table.
  Changes made to these airports on the website are then replaced by the file.

## Rules on the website

- **Add:** the new id is the largest id + 1, and the data source is `User`.
- **Edit:** if the coordinates change, the distance and the estimated time of the
  airport's routes are calculated again.
- **Delete:** an airport that is used by a route cannot be deleted. The site shows
  how many routes use it.
- 4,484 of the 7,698 airports have no routes in the data.
