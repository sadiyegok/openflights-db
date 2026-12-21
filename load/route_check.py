# Author: Sadiye Gök
# Step 1 of the route loader:
# read routes.dat and check the data before we put it into the database
import csv

total = 0
missing_airline = 0
missing_airport = 0
same_airport = 0
codeshare_count = 0

# ids that really exist in the airport and airline files
airport_ids = set()
with open("data/airports.dat", encoding="utf-8") as f:
    for row in csv.reader(f):
        airport_ids.add(row[0])

airline_ids = set()
with open("data/airlines.dat", encoding="utf-8") as f:
    for row in csv.reader(f):
        airline_ids.add(row[0])

unknown_airport = 0
unknown_airline = 0

with open("data/routes.dat", encoding="utf-8") as f:
    reader = csv.reader(f)
    for row in reader:
        total += 1

        airline_id = row[1]
        source_id = row[3]
        dest_id = row[5]
        codeshare = row[6]

        if total == 1:
            print("First row:", row)

        if airline_id == "\\N":
            missing_airline += 1
        if source_id == "\\N" or dest_id == "\\N":
            missing_airport += 1
        if source_id == dest_id and source_id != "\\N":
            same_airport += 1
        if codeshare == "Y":
            codeshare_count += 1

        # does the airport / airline id really exist?
        if source_id != "\\N" and dest_id != "\\N":
            if source_id not in airport_ids or dest_id not in airport_ids:
                unknown_airport += 1
        if airline_id != "\\N" and airline_id not in airline_ids:
            unknown_airline += 1

print("Total routes:", total)
print("Routes without airline id:", missing_airline)
print("Routes without airport id:", missing_airport)
print("Routes with same source and destination:", same_airport)
print("Codeshare routes:", codeshare_count)
print("Routes with airport id not in airports.dat:", unknown_airport)
print("Routes with airline id not in airlines.dat:", unknown_airline)