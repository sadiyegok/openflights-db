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
| Codeshare routes (`Y`)                             | 14,597 | Not a problem, load as `TRUE`   |

## Notes

- First version of the check counted 19 routes with the same source and destination.
  18 of them were rows where both airport ids were `\N`, so the real number is 1.
- Still to check: airport ids in routes that do not exist in `airports.dat` (foreign key problem).
