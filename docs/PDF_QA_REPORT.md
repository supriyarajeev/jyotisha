# PDF quality report, version 0.7.0

## 1. The reported Venus discrepancy

An older one page Kundali showed Venus in Dhanu (Sagittarius). The website and the newer PDFs show Venus in Vrishchika (Scorpio) near 27 degrees, Jyeshtha Pada 4.

The owner's reference chart was calculated privately with the current engine under four settings. The birth details are not recorded here because this repository is public.

| Setting | Venus |
|---|---|
| Lahiri, mean node, the default | Vrishchika 27°01′, Jyeshtha Pada 4 |
| Lahiri, true node | Vrishchika 27°01′, Jyeshtha Pada 4 |
| Raman | Vrishchika 28°28′, Jyeshtha Pada 4 |
| Krishnamurti | Vrishchika 27°07′, Jyeshtha Pada 4 |

No setting this engine offers places Venus in Dhanu. The tropical, Western longitude of Venus for that birth is 261.01 degrees, which is Sagittarius 21 degrees. The sidereal position is that figure less the ayanamsha of about 24 degrees.

Conclusion. Vrishchika 27°01′ is the canonical sidereal result. A PDF showing Venus in Dhanu matches a tropical position. It was not produced by the current engine under any of its settings. Which program or code version produced the older file cannot be established from the file alone, and the engine has not been changed to agree with it.

## 2. One source for every report

All three reports and the ZIP are built by one function from one bundle, the same bundle `/v1/chart` returns to the screens. There is no second calculation and no stored PDF. `verify_export` runs before every build.

## 3. The three formats

| Report | Pages for the reference birth | Checked |
|---|---|---|
| Traditional Janma Kundali | 1, landscape, US Letter or A4 | KUN 001 to 003, E2E 013 |
| Essential Janma Patrika | 2 | PDF 003, E2E 014 |
| Comprehensive Janma Patrika | 20 | PDF 002, E2E 014 |

Changes in this version. The Essential report opens with four plain sentences on Lagna, Rashi, Nakshatra and Mahadasha. The Comprehensive report introduces each life area in everyday words, closes each with a labelled illustration, replaces the yoga list with a condition by condition analysis, and ends with a glossary of 22 terms tied to the chart. The Kundali prints the fingerprint.

## 4. Not verified

Printing on paper. Opening on a physical phone. Comparison with the reference image, which was not supplied.
