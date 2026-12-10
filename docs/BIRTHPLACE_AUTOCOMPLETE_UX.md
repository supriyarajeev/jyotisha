# Birthplace autocomplete and wake up sequencing

Version 0.8.3.

## 1. What was wrong

| # | Finding | Cause |
|---|---|---|
| 1 | "fremont california" with no comma returned nothing | The search used only the text before a comma, and treated the whole of an uncommaed entry as the city name |
| 2 | "springfield, illinois" listed Missouri and Massachusetts first | The text after the comma was ignored |
| 3 | Suggestions could not be chosen from the keyboard | The field had no arrow key or Enter handling |
| 4 | A red form error appeared for an unselected place | One shared error block was used for every kind of problem |
| 5 | A wake up notice appeared on opening the form | The form called the wake up routine on entry |

"Fremont, California" with a comma did return Fremont, California first in the earlier version. The failure seen in production was the 502 covered in `PRODUCTION_502_INVESTIGATION.md`.

## 2. Behaviour now

| Step | Behaviour |
|---|---|
| Typing | After two characters and a 220 ms pause, up to eight suggestions. A calm line says to select one |
| Region or country after the name | "Fremont, California", "Fremont CA", "fremont california" and "London, Canada" all bring the named region to the top. Other matches stay in the list. An unknown region changes nothing |
| Mouse and touch | Each row is at least 48 px tall |
| Keyboard | Down and Up move the highlight. Enter marks the first row, Enter again confirms. Escape closes the list. Enter never submits unconfirmed text |
| Confirmed place | A jade card headed Location confirmed, with the full name, latitude, longitude and time zone, and a Change link |
| Typed and not selected | On leaving the field, this exact line appears in a quiet gold bordered note. "Please select a location from the suggestions so we can determine its coordinates and timezone." |
| No match | "No city found with that name. Try a nearby larger city, or use Enter coordinates below." |
| Manual coordinates | Unchanged |
| Late answers | Each search carries a sequence number. An answer older than the latest keystroke or a confirmed choice is discarded |
| Ambiguous text | Never resolved automatically. Coordinates come only from a row the visitor selects, or from manual entry |

## 3. Wake up sequencing

| Moment | Requests to the engine |
|---|---|
| Landing page opens | One silent, bounded health check. No notice |
| Form opens | None |
| Date or time entered | None |
| Place typed | The suggestion search only. Suggestions live in the engine, so this request cannot be avoided until the static site split in `RENDER_MIGRATION_PLAN.md` ships |
| Calculate pressed with an incomplete form | None. The button is disabled |
| Calculate pressed with a valid form | One chart request |

A waiting notice appears only when a real request meets a sleeping engine.

## 4. Tests

`PLACE 001` to `PLACE 007`, `ERR 001` to `ERR 006`, `WAKE 001`, `WAKE 002` in `backend/tests/test_regression_browser.py`, and `GEO 001` to `GEO 006` in `backend/tests/test_places.py`. All pass. Mobile selection was tested with touch at 320 px and 390 px wide in Chrome. No physical phone was used.
