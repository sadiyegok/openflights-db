# openflights-db
Database Systems Fall 2026 – OpenFlights term project

A web application on a MySQL database built from the OpenFlights dataset.
Airports, airlines, routes, planes and countries can be listed, searched, added,
edited and deleted from the website. All queries are hand-written SQL (no ORM).

## Requirements

- Python 3
- MySQL 8.0.19 or newer

## Setup

Run all commands from the project folder.

### 1. Install the Python packages

```
pip install -r requirements.txt
```

### 2. Create the `.env` file

Copy the example file:

```
copy .env.example .env
```

On macOS / Linux use `cp .env.example .env`.

Open `.env` and replace `your_password_here` with your own MySQL password.
This file is not uploaded to GitHub.

### 3. Create the database

In MySQL Workbench (or another MySQL client):

```sql
CREATE DATABASE openflights_db;
USE openflights_db;
```

### 4. Create the tables

Run these files in this order (the tables are linked with foreign keys):

1. `schema/country.sql`
2. `schema/time_zone.sql`
3. `schema/airport.sql`
4. `schema/airlines.sql`
5. `schema/plane.sql`
6. `schema/route.sql` (creates `route` and `route_plane`)

### 5. Load the data

Run the loaders in this order:

```
python load/load_countries.py
python load/load_airports.py
python load/load_airlines.py
python -m load.load_planes
python load/load_routes.py
python load/load_route_plane.py
```

Expected number of rows:

| Table         | Rows   |
| ------------- | ------ |
| `country`     | 259    |
| `airport`     | 7,698  |
| `time_zone`   | 344    |
| `airlines`    | 6,162  |
| `plane`       | 246    |
| `route`       | 66,760 |
| `route_plane` | 77,963 |

### 6. Start the website

```
python -m web.app
```

Open http://127.0.0.1:5000 in the browser.

If port 5000 is already in use (on a Mac, AirPlay often uses it), start the site
on another port:

```
python -m flask --app web.app run --port 5001
```

Then open http://127.0.0.1:5001. On a Mac you may need to write `python3`
instead of `python`.

## Project folders

| Folder     | Content                                 |
| ---------- | --------------------------------------- |
| `data/`    | OpenFlights data files                  |
| `schema/`  | `CREATE TABLE` statements               |
| `load/`    | Scripts that load the data into MySQL   |
| `check/`   | Data quality checks                     |
| `queries/` | SQL queries of each module              |
| `web/`     | The website (one folder per module)     |
