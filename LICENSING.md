# Licensing

Not legal advice. Confirm with the licensors before distributing.

| Component | License | Obligation |
|---|---|---|
| Swiss Ephemeris library and `.se1` data files | Dual. AGPL 3 or the Swiss Ephemeris Professional License from Astrodienst | Under AGPL, a network service built on it must offer its complete source under AGPL. A closed source product needs the paid license. The September 2026 contract lists CHF 700 for unlimited projects |
| pyswisseph binding | AGPL 3 (follows Swiss Ephemeris) | Same as above |
| timezonefinder | MIT | Attribution |
| geonamescache | MIT. GeoNames data is CC BY 4.0 | Credit GeoNames |
| `backend/jyotisha/data_places.tsv.gz` | GeoNames data, CC BY 4.0. Built from the geonamescache package by `backend/tools/build_places.py` | Credit GeoNames |
| State and province names in `backend/jyotisha/data_admin1.json` | GeoNames data, CC BY 4.0, derived through the data file of the `reverse_geocoder` package. Only names were taken. No code from that package is used | Credit GeoNames |
| tzdata | Public domain data | None |
| FastAPI, Pydantic | MIT | Attribution |
| PyMeeus (tests only) | LGPL 3 | Not shipped in the product |

## Decision taken (December 2026)

This project is public and released under the GNU Affero General Public License version 3. See `LICENSE`. That matches the Swiss Ephemeris AGPL option at no cost.

What this means in practice.

1. Anyone may use, copy and modify the code, and their versions must stay under AGPL 3.
2. When the application is hosted for other people, those users must be offered the source. The footer links to the public repository for that reason.
3. A closed source product would need the Swiss Ephemeris Professional License (CHF 700 on the September 2026 contract) and a relicensing decision for this code.

The adapter boundary is `backend/jyotisha/ephemeris/base.py`. Nothing outside the `ephemeris` package imports `swisseph`, so another engine can be substituted later.

## Typeface

Source Serif 4 is used in the web pages (`backend/jyotisha/web/fonts`) and embedded in the PDFs (`backend/jyotisha/fonts`). It is licensed under the SIL Open Font License 1.1. The licence text is in `OFL.txt` beside the font files. The PDF fonts are static Regular and Semibold instances made from the same files.
