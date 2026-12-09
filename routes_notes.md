# Routes – Notes

## Data source

- File: `data/routes.dat` (OpenFlights)
- Total rows in the raw file: **67,663**

## Data check results

Checked with `load/route_check.py`.

| Problem                                            | Rows   | What we do                      |
| -------------------------------------------------- | ------ | ------------------------------- |
| Airline id is missing (`\N`)                       | 479    | Load with `airline_id = NULL`   |
| Source or destination airport id is missing (`\N`) | 423    | Skip (airport ids are NOT NULL) |
| Source and destination are the same airport        | 1      | Skip (CHECK rule)               |
| Airport id not found in `airports.dat`             | 469    | Skip (foreign key problem)      |
| Airline id not found in `airlines.dat`             | 0      | Nothing to do                   |
| Codeshare routes (`Y`)                             | 14,597 | Not a problem, load as `TRUE`   |

After skipping, **66,770** routes can be loaded.

## Notes

- First version of the check counted 19 routes with the same source and destination.
  18 of them were rows where both airport ids were `\N`, so the real number is 1.
- The 469 routes point to 112 different airport ids that are not in `airports.dat`.
- The airport loader also skips airports whose country is not found, so the final
  route loader must check airport ids against the `airport` table in the database,
  not only against the file.
