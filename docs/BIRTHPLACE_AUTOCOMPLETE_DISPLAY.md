# Birthplace display. City, state or province, country

Version 0.8.3.

## 1. Where the place data comes from

There is no online geocoding provider. Places come from GeoNames data bundled with the engine, so no birthplace text leaves the server.

| Shown | Field used | Source |
|---|---|---|
| City or town | `name`, or the matching entry of `alternatenames` when the visitor typed that spelling | GeoNames cities with population above 15,000, through the `geonamescache` package |
| State, province or region | `admin1code`, turned into words by `backend/jyotisha/data_admin1.json` | GeoNames first level division names, taken from the `reverse_geocoder` package data and matched to the city list by country and coordinates |
| Country | `countrycode`, turned into words by the GeoNames country list | `geonamescache` |
| Latitude, longitude | `latitude`, `longitude` | GeoNames |
| Time zone | `timezone`, an IANA name | GeoNames |

GeoNames data is licensed CC BY 4.0. `LICENSING.md` carries the credit.

## 2. How the region table was built

1. For each of the 2,800 country and region codes in the city list, the cities carrying that code were matched to the second data set by country and by coordinates rounded to 0.01 degree.
2. A region name was accepted only when at least 80 percent of the matched cities agreed.
3. 2,453 codes received a name. 75 were left out as unclear. The rest had no match.
4. United States state names come from the `geonamescache` state list and take precedence.

Result. 32,512 of 34,006 cities, 95.6 percent, show a region. The other 1,494 show city and country only. Nothing is inferred for them.

## 3. Formatting rules

| Rule | Example |
|---|---|
| City, Region, Country | Bengaluru, Karnataka, India |
| Region missing in the data | City, Country |
| A part that only repeats the city is dropped | Singapore. Tokyo, Japan |
| The spelling the visitor typed is shown when GeoNames lists it as an alternate name | "chikkaballapura" shows Chikkaballapura, Karnataka, India. GeoNames' main name is Chik Ballāpur |
| An alternate spelling equal to the region or country is not used | "new york" shows New York City, New York, United States |
| Second line of each suggestion | 13.44, 77.73 · Asia/Kolkata |
| Confirmed place | Same full name, coordinates to four decimals, time zone |
| Long names | Wrap inside the row. No sideways scrolling at 320 px |

The label is for reading only. Coordinates, time zone, UTC conversion, Julian Day and every chart value are unchanged, and `GEO 003` asserts that two spellings of one town give identical coordinates, time zone and source record.

## 4. Test results

| Entry | First suggestion | Result |
|---|---|---|
| chikkaballapura | Chikkaballapura, Karnataka, India · 13.44, 77.73 · Asia/Kolkata | Pass |
| bengaluru | Bengaluru, Karnataka, India | Pass |
| fremont, california | Fremont, California, United States | Pass |
| austin | Austin, Texas, United States | Pass |
| london | London, England, United Kingdom. London, Ontario, Canada is second | Pass |
| mississauga | Mississauga, Ontario, Canada | Pass |
| cambridge, england | Cambridge, England, United Kingdom | Pass |
| springfield, duplicate names | Missouri, Massachusetts, Illinois, Oregon and more, each row distinct | Pass |
| singapore, no region in the data | Singapore | Pass |

Time zone by date for Fremont, California. July 1, 1990 resolves to PDT, UTC−07:00. January 15, 1990 resolves to PST, UTC−08:00. June 15, 1975 resolves to PDT (`GEO 005`).

Dropdown and confirmed card were checked at 320 px with touch and at desktop width (`PLACE 001`, `PLACE 003`, `PLACE 006`).

## 5. Limits

| Limit | Effect |
|---|---|
| Only places above 15,000 people are listed | Small villages need a nearby town or manual coordinates |
| 4.4 percent of cities have no region name | Shown as City, Country |
| Region names follow GeoNames spelling | For example Ile-de-France without the circumflex, Hesse for Hessen |
| The place name printed in PDFs is now the longer label | Checked on the one page Kundali with a 59 character name. It fits |
