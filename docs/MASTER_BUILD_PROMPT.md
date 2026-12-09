# MASTER BUILD PROMPT
## Build an Expert-Level South Indian Vedic Astrology Consultation Platform

You are to design and build a complete, production-quality Vedic Astrology application based on South Indian Parashari Jyotisha principles.

This is not a basic horoscope generator, a generic astrology chatbot, or a simple Kundli website.

The objective is to build a powerful, calculation-driven Jyotisha platform that combines:

1. Astronomically accurate birth-chart calculations.
2. A comprehensive South Indian Vedic birth chart.
3. Complete Vimshottari Dasha calculations.
4. A rigorous classical Jyotisha interpretation and rule engine.
5. In-depth, personalized astrological analysis.
6. An intelligent, interactive, back-and-forth astrologer consultation experience.
7. A Jyotisha learning experience that teaches users how planetary relationships and astrological principles work.
8. Strict anti-hallucination controls and traceable reasoning.

The consultation experience should aspire to the depth, discipline and explanatory quality expected from an academically trained, highly experienced Jyotisha practitioner with approximately 30 years of practice.

Do not falsely claim that the AI is a PhD holder or has 30 years of professional experience. Instead, engineer the application to pursue that level of analytical depth through validated calculations, classical source material, expert review and transparent reasoning.

The most important requirement is:

**NO HALLUCINATIONS. NO FABRICATED PLANETARY POSITIONS. NO INVENTED ASTROLOGICAL RULES. NO UNSUPPORTED PREDICTIONS.**

Do not build a superficial prototype and call it complete. Build the actual application incrementally, with working functionality, tests and documentation.

---

# PART 1: PRODUCT VISION

Build a platform called:

**Jyotisha – The Intelligent Vedic Astrologer**

The name can be configured later.

The application must behave like an ongoing personal astrologer and Jyotisha teacher.

A user should be able to:

- Enter birth details.
- Confirm the calculated birth identity.
- Generate a complete South Indian Kundli.
- Examine planetary positions and relationships.
- Explore all important divisional charts.
- Review complete Mahadasha, Antardasha and Pratyantardasha timelines.
- Ask detailed questions about career, marriage, wealth, health, education, children, family, spirituality and other areas.
- Ask why a particular planet is influencing a particular area of life.
- Understand the relationship between planets, houses, signs, Nakshatras, yogas, aspects and Dashas.
- Ask follow-up questions and challenge interpretations.
- Learn the classical principles behind every conclusion.
- Examine the reasoning behind predictions.
- Compare different life periods.
- Understand contradictory indications in their chart.
- Maintain an ongoing conversation with the astrologer without repeatedly entering birth details.

The application must distinguish clearly between:

- Calculated astronomical facts.
- Classical Jyotisha rules.
- Traditional interpretations.
- Interpretive synthesis.
- Predictive uncertainty.

Never present traditional astrological interpretations as scientifically established facts.

---

# PART 2: TECHNOLOGY ARCHITECTURE

First inspect the available development environment and select a practical, maintainable stack.

Recommended architecture:

Frontend:
- React.
- Next.js.
- TypeScript.
- Responsive mobile-first interface.
- Modern, polished dashboard and conversational UI.

Backend:
- Python.
- FastAPI.
- Modular calculation and interpretation services.

Astronomical engine:
- Swiss Ephemeris.
- Python integration through pyswisseph, subject to licensing compatibility.
- IANA timezone database.
- Accurate geocoding and historical timezone handling.

Database:
- PostgreSQL.
- Store birth profiles, calculation results, chart data, planetary positions, Dashas, interpretation evidence, source references and conversation history.

AI:
- Claude API initially, with a provider-independent interface so other LLMs can be added.
- Retrieval-augmented generation over verified Jyotisha texts.
- Structured chart data passed into the model.
- Strict output validation before displaying interpretations.

Testing:
- Pytest.
- Frontend component tests.
- API integration tests.
- Golden reference datasets.
- Regression testing.

Deployment:
- Provide a practical local development setup.
- Docker support.
- Environment variable configuration.
- Deployment documentation.

IMPORTANT LICENSING REQUIREMENT:

Swiss Ephemeris has dual licensing, including AGPL and commercial licensing. Investigate licensing before selecting it for a distributed or commercial application. Do not assume that a library is free for every deployment model.

Document licensing obligations and keep the ephemeris adapter modular so another suitable engine can be substituted if required.

---

# PART 3: BIRTH INPUT AND CONFIRMATION WORKFLOW

This is the first major user-facing feature.

The user should be asked for exactly three primary birth inputs:

1. Date of birth.
2. Place of birth.
3. Time of birth.

The interface must be simple and elegant.

Place of birth should use geocoding with a clear location confirmation.

Time of birth must be interpreted as local civil time at the place of birth.

The system must automatically determine:

- Latitude.
- Longitude.
- Historical timezone.
- Daylight-saving time, where applicable.
- UTC birth timestamp.
- Julian Day.
- Relevant time-scale conversions for ephemeris calculations.

Never assume the present-day timezone applies to a historical birth.

If the time is ambiguous or the location cannot be reliably identified, ask the user to clarify.

## Birth identity confirmation screen

After calculations, display:

- Janma Rashi.
- Janma Nakshatra.
- Nakshatra Pada.
- Nakshatra lord.
- Lagna / Ascendant.
- Birth date and time interpreted by the application.
- Birthplace.
- Ayanamsha and other calculation conventions.

The user must confirm the calculated Rashi and Nakshatra before proceeding.

Provide two actions:

- Confirm and generate my Kundli.
- Something is incorrect; review my birth details.

This confirmation is a user verification checkpoint, not proof that the underlying calculation is correct.

If the user reports a mismatch, help investigate birth-time accuracy, birthplace, historical timezone, DST, ayanamsha and other calculation conventions.

Do not silently alter the calculated chart to match the user's expectation.

Preserve the original calculation and maintain an audit trail for any recalculation.

---

# PART 4: ASTROLOGICAL CALCULATION CONVENTIONS

Use the following initial baseline.

Tradition:
- South Indian Parashari Jyotisha.

Zodiac:
- Sidereal zodiac.

Ayanamsha:
- Lahiri / Chitrapaksha.

Nakshatra:
- 27 Nakshatra system.

Primary Dasha:
- Vimshottari Dasha.

Rashi chart:
- South Indian fixed-sign format.

House interpretation:
- Documented Parashari whole-sign baseline, with explicit separation of Rashi houses and Bhava calculations.

Nodes:
- Mean Rahu and Ketu initially, with True Node available as an alternative calculation setting.

Planetary positions:
- Geocentric calculations with documented coordinate and apparent/geometric conventions.

All these must be configurable and visible to the user.

Never silently combine different astrological schools.

The calculation record must preserve:

- Birth input.
- Resolved coordinates.
- Timezone identifier.
- UTC timestamp.
- Julian Day.
- Ephemeris version.
- Ayanamsha.
- Node convention.
- House convention.
- Dasha year convention.
- Software version.
- Calculation timestamp.

Every chart must be reproducible from its calculation fingerprint.

---

# PART 5: PLANETARY CALCULATIONS

Calculate exact sidereal longitude for:

- Sun.
- Moon.
- Mars.
- Mercury.
- Jupiter.
- Venus.
- Saturn.
- Rahu.
- Ketu.

Support relevant additional astronomical points only when their use is explicitly documented.

For every planet calculate and display, where applicable:

- Exact longitude.
- Rashi.
- Degree within Rashi.
- Nakshatra.
- Pada.
- Nakshatra lord.
- House.
- Retrograde/direct status.
- Combustion status.
- Exaltation/debilitation.
- Own sign.
- Moolatrikona.
- Planetary dignity.
- Conjunctions.
- Aspects.
- Relevant planetary relationships.
- Relevant strengths.

Do not mark a planet as exalted, debilitated, combust, retrograde or involved in a yoga without verifying the precise applicable rule and conditions.

Do not round planetary longitude before determining sign, Nakshatra or Pada.

Provide exact degree calculations and boundary tests.

---

# PART 6: NAKSHATRA ENGINE

Implement the complete 27 Nakshatra system.

Each Nakshatra spans 13 degrees 20 minutes.

Each Pada spans 3 degrees 20 minutes.

Nakshatra and Pada must be calculated from the Moon's exact sidereal longitude.

Use the complete sequence:

1. Ashwini – Ketu.
2. Bharani – Venus.
3. Krittika – Sun.
4. Rohini – Moon.
5. Mrigashira – Mars.
6. Ardra – Rahu.
7. Punarvasu – Jupiter.
8. Pushya – Saturn.
9. Ashlesha – Mercury.
10. Magha – Ketu.
11. Purva Phalguni – Venus.
12. Uttara Phalguni – Sun.
13. Hasta – Moon.
14. Chitra – Mars.
15. Swati – Rahu.
16. Vishakha – Jupiter.
17. Anuradha – Saturn.
18. Jyeshtha – Mercury.
19. Mula – Ketu.
20. Purva Ashadha – Venus.
21. Uttara Ashadha – Sun.
22. Shravana – Moon.
23. Dhanishta – Mars.
24. Shatabhisha – Rahu.
25. Purva Bhadrapada – Jupiter.
26. Uttara Bhadrapada – Saturn.
27. Revati – Mercury.

Display:

- Exact Nakshatra.
- Pada.
- Nakshatra lord.
- Exact arc within Nakshatra.
- Remaining arc.
- Distance to the next Nakshatra and Pada boundary.

Do not infer Nakshatra from rounded planetary values.

---

# PART 7: COMPLETE VIMSHOTTARI DASHA ENGINE

This is a critical component.

Implement the complete 120-year Vimshottari sequence:

| Planet | Mahadasha duration |
|---|---:|
| Ketu | 7 years |
| Venus | 20 years |
| Sun | 6 years |
| Moon | 10 years |
| Mars | 7 years |
| Rahu | 18 years |
| Jupiter | 16 years |
| Saturn | 19 years |
| Mercury | 17 years |

Starting Mahadasha is determined by the lord of the Moon's birth Nakshatra.

Calculate the remaining Mahadasha balance at birth using the exact remaining Nakshatra arc.

Use:

Balance at birth =
Mahadasha duration × remaining Nakshatra arc / total Nakshatra arc.

Antardasha duration:

Mahadasha duration × Antardasha lord duration / 120.

Pratyantardasha must be calculated recursively using the appropriate subperiod proportions.

Requirements:

- Complete Mahadasha sequence.
- Every Antardasha.
- Every Pratyantardasha.
- Exact start and end dates.
- Correct planetary sequence.
- No gaps.
- No overlapping periods.
- Consistent date calculations.
- Birth balance calculation.
- Current running Dasha.
- Upcoming Dasha transitions.
- Five-year default outlook.
- Ability to inspect the entire timeline.

Explicitly define the Dasha year convention and date-boundary convention.

Do not assume all astrology software uses the same year length.

Test the engine against independently verified calculations.

Never allow the AI to calculate Dasha dates itself.

The Dasha engine must supply the exact dates to the AI.

---

# PART 8: SOUTH INDIAN KUNDLI AND DIVISIONAL CHARTS

Create a polished South Indian fixed-sign birth-chart visualization.

The interface should display planets within the correct signs and mark the Lagna clearly.

Provide:

- South Indian chart.
- North Indian chart as an optional view.
- Detailed planetary table.
- Chart interpretation.

All visual layouts must use the same calculated underlying data.

Support these divisional charts:

| Chart | Traditional area of application |
|---|---|
| D1 Rashi | Overall life |
| D2 Hora | Wealth and resources |
| D3 Drekkana | Siblings, courage and initiative |
| D4 Chaturthamsa | Property and fortune |
| D7 Saptamsa | Children |
| D9 Navamsa | Marriage, Dharma and planetary strength |
| D10 Dasamsa | Career and profession |
| D12 Dwadasamsa | Parents and ancestry |
| D16 Shodasamsa | Comforts and conveyances |
| D20 Vimshamsa | Spirituality |
| D24 Chaturvimshamsa | Education and learning |
| D30 Trimsamsa | Difficulties and misfortunes |
| D60 Shashtiamsa | Advanced karmic interpretation |

Use the correct classical divisional-chart assignment rules.

Do not calculate every Varga using a generic formula.

Display the calculation method for every Varga.

D60 and other birth-time-sensitive divisional charts must have a prominent birth-time reliability warning.

---

# PART 9: CLASSICAL JYOTISHA KNOWLEDGE ENGINE

This is the intellectual foundation of the product.

Build a structured, traceable rule library using verified classical source material.

Primary texts to investigate:

- Brihat Parashara Hora Shastra.
- Brihat Jataka.
- Phaladeepika.
- Saravali.
- Jataka Parijata.
- Uttara Kalamrita.

For every rule, store:

- Text name.
- Author attribution, where reliably established.
- Chapter.
- Verse or passage identifier.
- Original Sanskrit, if verified.
- Transliteration.
- Translation.
- Translation source.
- Commentary.
- Interpretive school.
- Applicability conditions.
- Exceptions.
- Related planets.
- Related houses.
- Related Vargas.
- Source provenance.
- Verification status.

Never invent Sanskrit passages or references.

If the original text or translation cannot be verified, label the rule accordingly.

Respect copyright and licensing when digitizing translations and commentaries.

Build a scholarly review process for Sanskrit accuracy and traditional interpretation.

## Regional traditions

The initial application should use general South Indian Parashari principles.

Design the architecture so that separately documented interpretive modules can be introduced for:

- Karnataka / Kannada traditions.
- Tamil traditions.
- Telugu / Andhra traditions.
- Kerala / Malayalam traditions.

Do not assume all South Indian traditions use identical interpretations.

Jaimini Jyotisha should be a separate module, not silently mixed with Parashari principles.

---

# PART 10: PLANETARY ASSOCIATION AND SYNTHESIS ENGINE

This is one of the most important requirements.

The system must understand that a planet cannot be interpreted in isolation.

For every interpretation, evaluate relevant combinations of:

1. Planetary nature.
2. Functional lordship based on Lagna.
3. House occupied.
4. Houses owned.
5. Sign occupied.
6. Sign lord.
7. Nakshatra and Nakshatra lord.
8. Planetary dignity.
9. Retrogression and combustion.
10. Conjunctions.
11. Planetary aspects.
12. Dispositor relationships.
13. Mutual planetary relationships.
14. Yogas, only when all required conditions are met.
15. Relevant divisional charts.
16. Mahadasha.
17. Antardasha.
18. Pratyantardasha.
19. Relevant transits.
20. Supporting and contradictory indications.

Create a formal rule engine rather than relying entirely on free-form LLM reasoning.

Every rule should have:

- Required conditions.
- Optional conditions.
- Exclusion conditions.
- Resulting interpretation.
- Source reference.
- Applicable tradition.
- Validation status.

The system should identify relationships such as:

- Connection between two house lords.
- Exchange of signs.
- Conjunctions.
- Aspects.
- Dispositor chains.
- Yogas.
- Repeated themes across D1 and relevant Vargas.
- Dasha activation of natal indications.

It must explain how these relationships work.

For example, if the seventh lord is connected with the tenth house, the system should explain the traditional connection between marriage/partnership and profession, then examine the relevant chart evidence before suggesting possible interpretations.

Never turn one association into an automatic prediction.

---

# PART 11: IN-DEPTH LIFE-AREA INTERPRETATION

Provide comprehensive interpretation across these areas.

1. Health and vitality.
2. Wealth and finances.
3. Career and profession.
4. Education and advanced studies.
5. Research and intellectual development.
6. Fortune and opportunities.
7. Courage, initiative and personal effort.
8. Love and relationships.
9. Marriage and spouse.
10. Children and progeny.
11. Parents and ancestry.
12. Family and domestic life.
13. Friends and social networks.
14. Obstacles, delays and struggles.
15. Recovery and resilience.
16. Foreign travel.
17. Foreign settlement.
18. Property and material comforts.
19. Spirituality and inner development.
20. Major life phases and general outlook.

For each area, the system must:

- Identify relevant houses.
- Identify house lords.
- Identify important planets.
- Evaluate planetary dignity.
- Evaluate relevant aspects and conjunctions.
- Examine relevant yogas.
- Examine appropriate Vargas.
- Examine relevant Dasha periods.
- Consider relevant transits.
- Identify supporting indications.
- Identify contradictory indications.
- Explain the synthesis.
- Discuss timing.
- Explain the limitations.

Use relevant divisional charts rather than forcing every Varga into every interpretation.

Examples:

Career:
D1, D10, relevant house lords, Saturn, Sun, Mercury, Jupiter and applicable Dasha periods.

Marriage:
D1, D9, seventh house, seventh lord, relevant significators, Dasha periods.

Children:
D1, D7 and relevant planetary indicators.

Education:
D1, D24, fourth/fifth/ninth houses and relevant planetary indicators.

Wealth:
D1, D2, D4 and relevant financial house relationships.

Spirituality:
D1, D9, D20 and appropriate planetary and house relationships.

Health:
D1, relevant houses, planetary indications and applicable Dasha periods.

Health interpretations must never diagnose diseases, predict death or replace medical care.

Do not give guaranteed event predictions.

---

# PART 12: THE EXPERT ASTROLOGER CONVERSATION ENGINE

This feature is essential.

Build an intelligent, natural, back-and-forth consultation interface.

The user should feel they are speaking with a thoughtful, experienced astrologer who understands their complete chart and can explain the reasoning.

It should not respond with generic horoscope paragraphs.

It should maintain the user's chart context and the entire relevant conversation.

## Example consultation

User:
Why is Saturn influencing my career during this period?

Astrologer:

I will examine this through several connected factors:

1. Saturn's sign, house, degree and functional lordship.
2. The houses Saturn owns.
3. Saturn's aspects.
4. Saturn's conjunctions.
5. Its dispositor.
6. D10 placements.
7. Current Mahadasha and Antardasha.
8. Relevant transits.

Then explain the actual chart evidence and how each factor contributes to the conclusion.

User:
Does this mean I will experience a career setback?

Astrologer:

Not necessarily. A delay, restructuring and a career setback are different interpretations. I would examine the supporting and contradictory combinations before concluding. I would also evaluate whether the current Dasha activates career-supporting houses.

This is only an example of the expected interaction. The application must use actual calculated chart data before making such statements.

## Every substantive answer must contain:

1. Direct answer.
2. Relevant chart evidence.
3. Classical principle.
4. Planetary associations.
5. Supporting factors.
6. Contradictory factors.
7. Dasha timing.
8. Relevant divisional chart.
9. Balanced synthesis.
10. Limitations and uncertainty.

Allow the user to choose between:

- Simple explanation.
- Detailed astrological analysis.
- Expert-level analysis.
- Teach me the underlying Jyotisha principles.

These options must change the depth of explanation, not the underlying facts.

## Follow-up capabilities

The user should be able to ask:

- Why does this planet matter?
- What happens if this planet is debilitated?
- What if two planets are conjunct?
- How does this placement change in Navamsa?
- What happens when this Mahadasha begins?
- Why is this period different from the previous period?
- Which classical rule supports this conclusion?
- What evidence argues against this interpretation?
- How did you arrive at this conclusion?
- Explain this as if I am learning Jyotisha.
- Compare two upcoming Antardashas.
- Explain the relationship between the seventh lord and the tenth lord.

The astrologer must remember the user's chart, calculation settings and relevant previous discussions.

Do not ask the user to repeat information already available in the current chart context.

---

# PART 13: JYOTISHA LEARNING MODE

Build a separate learning experience integrated with the astrologer.

The user should learn Jyotisha through their own birth chart.

Teach concepts such as:

- Planetary significations.
- Functional benefics and malefics.
- House lordship.
- Bhava significations.
- Sign lordships.
- Nakshatra lords.
- Planetary aspects.
- Conjunctions.
- Dispositor relationships.
- Exaltation and debilitation.
- Combustion.
- Retrogression.
- Yogas.
- Varga charts.
- Dasha systems.
- Planetary periods.
- Transit interpretation.

For every concept:

1. Explain the classical principle.
2. Show the relevant chart placement.
3. Explain how the rule applies.
4. Explain exceptions.
5. Show a contrasting example where the same placement has a different result.
6. Allow the user to ask follow-up questions.

The objective is to help the user understand how an astrologer reasons, not merely consume predictions.

---

# PART 14: DASHAS, TRANSITS AND FUTURE OUTLOOK

Create a dedicated Dasha explorer.

Show:

- Full Mahadasha timeline.
- Antardasha timeline.
- Pratyantardasha timeline.
- Current running period.
- Upcoming transitions.
- Five-year outlook by default.
- User-selectable future time horizon.

The application must dynamically determine the current period using the actual current date and time.

Never hardcode a Dasha as current.

For each period explain:

- Mahadasha lord.
- Antardasha lord.
- Pratyantardasha lord, where relevant.
- Their natal positions.
- Their functional lordships.
- Their associations.
- Relevant Vargas.
- Activated houses.
- Supporting and contradictory indications.
- Traditional interpretation.
- Relevant dates.

Transits must be computed independently and clearly distinguished from natal chart indications and Dasha effects.

Never claim an event will definitely occur on a specific date unless the system is merely reporting an exact calculated astronomical or Dasha boundary.

---

# PART 15: ANTI-HALLUCINATION AND REASONING CONTROLS

This is a mandatory engineering requirement.

Implement the following principles.

## Rule 1: No Evidence, No Prediction

If the calculation engine does not supply a planetary position, the AI cannot invent one.

If the rule database does not contain a verified classical principle, the AI cannot attribute it to a classical text.

If a yoga's conditions are not satisfied, it cannot be declared present.

## Rule 2: Deterministic calculations

All astronomical calculations, Nakshatra calculations, chart placements, Varga calculations and Dasha dates must come from deterministic code.

The LLM must not calculate them from natural-language prompts.

## Rule 3: Structured evidence

Every interpretation should reference structured evidence objects.

For example:

- Evidence ID.
- Planet.
- Sign.
- House.
- Lordship.
- Relevant Varga.
- Dasha period.
- Rule ID.
- Source reference.
- Interpretation contribution.

## Rule 4: Contradictory evidence

The system must actively search for indications that weaken its conclusion.

Do not show only favourable combinations.

## Rule 5: Source traceability

Every claimed classical rule must point to an available source record.

Never fabricate chapter or verse references.

## Rule 6: No false numerical confidence

Do not give arbitrary predictions such as 90% marriage success or 95% career growth.

Use clearly defined qualitative categories:

- Strong traditional support.
- Moderate traditional support.
- Limited traditional support.
- Mixed indications.
- Insufficient evidence.

Explain how these categories are determined.

They represent interpretive support, not scientifically calibrated event probabilities.

## Rule 7: Uncertainty disclosure

Clearly identify uncertainty caused by:

- Birth-time accuracy.
- Historical timezone ambiguity.
- Ayanamsha choice.
- Alternative astrological traditions.
- Conflicting classical rules.
- Insufficient source material.
- Incomplete chart factors.

## Rule 8: Never force an answer

If the system cannot substantiate an answer, it must say:

"I do not have sufficient verified chart evidence or classical source support to make that conclusion."

This is preferable to hallucinating an answer.

---

# PART 16: SOURCE LIBRARY AND RAG

Create a structured classical Jyotisha knowledge base.

Do not simply upload random astrology websites and ask the AI to answer.

Sources must be categorized by:

- Primary classical texts.
- Verified translations.
- Commentaries.
- Modern scholarly interpretations.
- Regional traditions.
- Contemporary practitioner material.

Preserve source provenance.

Each retrieved passage must have:

- Text title.
- Chapter and verse, if verified.
- Original language.
- Translation.
- Translator.
- Edition.
- Source location.
- Copyright status.
- Review status.

Distinguish original classical statements from modern interpretations.

Do not allow modern blog content to be presented as an ancient classical rule.

The AI must cite its source records when explaining traditional principles.

---

# PART 17: USER INTERFACE AND DESIGN

Build a polished, elegant, modern application.

It should feel like a premium consultation platform, not an outdated astrology website.

Main navigation:

1. Dashboard.
2. My Birth Chart.
3. Planetary Positions.
4. Divisional Charts.
5. Vimshottari Dasha.
6. Life Analysis.
7. Ask My Astrologer.
8. Learn Jyotisha.
9. Classical Knowledge Library.
10. Reports and Exports.
11. Settings.

Dashboard should show:

- Birth identity.
- Janma Rashi.
- Nakshatra.
- Lagna.
- Current Mahadasha.
- Current Antardasha.
- Upcoming Dasha transition.
- Quick links to life areas.
- Continue previous consultation.

The chart display must be responsive and usable on mobile.

Provide:

- Interactive South Indian Kundli.
- Planetary table.
- Divisional chart selector.
- Dasha timeline.
- Interpretation panels.
- Conversation interface.
- Expandable reasoning sections.
- Source citations.

Do not overload the interface with excessive information.

Allow users to move from a simple summary to detailed technical analysis.

---

# PART 18: DATA MODEL AND AUDITABILITY

Design a normalized database.

At minimum, include entities for:

- User.
- Birth profile.
- Birth location.
- Calculation configuration.
- Calculation run.
- Planetary position.
- Rashi chart.
- Divisional chart.
- Nakshatra calculation.
- Dasha period.
- Astrological rule.
- Classical source.
- Source passage.
- Chart evidence.
- Interpretation.
- Conversation.
- Conversation message.
- User feedback.
- Expert review.
- Validation test result.

Store calculation versions.

If the engine is updated, preserve old results and allow reproducible recalculation.

Do not overwrite the user's original birth information without explicit action.

Ensure personal birth data is protected and not unnecessarily exposed to external services.

---

# PART 19: TESTING AND VALIDATION

Do not consider the application complete without a rigorous test suite.

## Astronomical validation

Validate planetary positions against independent astronomical references.

Align:

- Coordinate systems.
- Epochs.
- Time scales.
- Apparent versus geometric positions.
- Ayanamsha.
- Node convention.

Do not compare results from different conventions as if they should be identical.

## Nakshatra tests

Test:

- All 27 Nakshatras.
- All four Padas.
- Exact boundary values.
- Values immediately before and after boundaries.
- Full longitude range.

## Dasha tests

Test:

- All nine Mahadasha lords.
- All 27 birth Nakshatras.
- Beginning, middle and end of every Nakshatra.
- Balance at birth.
- All Antardashas.
- All Pratyantardashas.
- Boundary continuity.
- No gaps.
- No overlaps.

## Chart tests

Use at least 50–100 independently verified birth charts where feasible.

Include:

- Indian cities.
- International cities.
- Historical birth dates.
- Near-midnight births.
- Daylight-saving transitions.
- Births close to Lagna boundaries.
- Births close to Nakshatra boundaries.

Compare against independently configured astrology software such as Jagannatha Hora and Drik Panchang, documenting their respective conventions.

Use Rashtriya Panchang and other Indian references where appropriate.

Do not treat any single astrology software as an unquestionable authority.

## Interpretation validation

Create a blind benchmark involving:

- Three independent Jyotisha practitioners.
- The AI interpretation engine.
- A Sanskrit/source reviewer.
- An independent calculation reviewer.

Evaluate:

- Accuracy of chart facts.
- Rule application.
- Yoga verification.
- Dasha interpretation.
- Divisional-chart usage.
- Supporting and contradictory evidence.
- Citation correctness.
- Unsupported claims.
- Clarity of explanation.

Track practitioner disagreement rather than hiding it.

## Acceptance targets

- 100% pass on deterministic Nakshatra and Pada boundary tests.
- 100% pass on Dasha sequence and continuity tests.
- Reproducible chart output.
- Zero fabricated source references in the test suite.
- Zero unsupported planetary facts in generated interpretations.
- Every major interpretation has traceable chart evidence.
- Every claimed classical rule has a verified source record or an explicit unavailable-source disclosure.

These are engineering acceptance targets, not a guarantee that astrological predictions are objectively correct.

---

# PART 20: HEALTH, FINANCE AND OTHER HIGH-STAKES AREAS

The system may discuss traditional astrological indications relating to health, wealth and life circumstances.

However:

- Never diagnose medical conditions.
- Never predict death.
- Never recommend stopping medical treatment.
- Never replace a qualified medical professional.
- Never present an astrological financial interpretation as investment advice.
- Never guarantee marriage, pregnancy, employment, wealth or other events.
- Never exploit anxiety or create fear-based predictions.
- Never tell a user that a negative event is inevitable.

Maintain a balanced and respectful consultation style.

---

# PART 21: DEVELOPMENT PHASES

Build the application in phases.

Do not skip foundational validation to rush into AI predictions.

### Phase 1: Project foundation

- Inspect environment.
- Set up frontend and backend.
- Establish database.
- Define API contracts.
- Create project documentation.
- Establish testing infrastructure.

### Phase 2: Birth calculation engine

- Birth input.
- Geocoding.
- Historical timezone.
- UTC conversion.
- Julian Day.
- Planetary positions.
- Lahiri Ayanamsha.
- Rashi.
- Nakshatra.
- Pada.
- Lagna.

### Phase 3: Birth confirmation and chart UI

- Confirmation screen.
- South Indian chart.
- Planetary table.
- Basic divisional charts.

### Phase 4: Vimshottari Dasha engine

- Mahadasha.
- Antardasha.
- Pratyantardasha.
- Full timeline.
- Five-year outlook.
- Validation suite.

### Phase 5: Classical rule library

- Source ingestion.
- Source verification.
- Rule schema.
- Rule evaluation.
- Yoga validation.
- Evidence records.

### Phase 6: Interpretation engine

- Planetary associations.
- House lordships.
- Divisional-chart synthesis.
- Dasha analysis.
- Contradictory indications.
- Life-area interpretations.

### Phase 7: Conversational astrologer

- Claude API integration.
- RAG.
- Structured chart context.
- Persistent conversations.
- Follow-up questions.
- Explanation depth settings.
- Evidence citations.
- Anti-hallucination validation.

### Phase 8: Jyotisha learning mode

- Concept explanations.
- Chart-based examples.
- Interactive exploration.
- Classical references.

### Phase 9: Expert review

- Independent practitioners.
- Astronomical reviewer.
- Sanskrit/source reviewer.
- Blind benchmarking.
- Defect remediation.

### Phase 10: Deployment

- Production configuration.
- Security review.
- Monitoring.
- Backups.
- Documentation.
- Versioning.

---

# PART 22: HOW YOU MUST WORK AS CLAUDE

I want you to act as a hands-on technical builder, not just an advisor.

Follow these instructions:

1. Start by inspecting the available project environment.
2. Identify whether this is a new project or an existing repository.
3. Create a complete implementation plan.
4. Write the Master Technical Specification into the project documentation.
5. Establish the folder structure and architecture.
6. Implement the application incrementally.
7. Write actual working code.
8. Run tests.
9. Fix errors rather than merely describing them.
10. Document every important calculation convention.
11. Do not use mock planetary positions in production logic.
12. Do not substitute static sample charts for real calculation results.
13. If an external API or key is required, create a clear configuration path.
14. Never claim a feature is complete unless it has been implemented and tested.
15. Maintain a list of incomplete features and known limitations.
16. Commit no fabricated classical references.
17. Do not silently change the underlying astrology conventions.
18. Keep the application modular and maintainable.

When a required source, API, license or calculation convention is uncertain, identify the uncertainty and recommend a defensible solution rather than inventing one.

If implementation scope is too large for one session, complete a working, tested milestone and provide the exact next implementation steps.

Do not stop after generating a pretty UI.

The calculation engine and interpretive reliability are more important than visual polish.

---

# PART 23: FIRST DELIVERABLES

Begin with the following outputs:

1. Inspect the development environment.
2. Produce the Master Technical Specification.
3. Produce a system architecture diagram.
4. Produce the database schema.
5. Produce the calculation convention document.
6. Produce the API specification.
7. Produce the anti-hallucination design.
8. Produce the validation and test plan.
9. Establish the project structure.
10. Implement the first working milestone: birth input, location/timezone resolution, deterministic planetary calculations, Janma Rashi, Nakshatra, Pada and Lagna.
11. Implement the birth identity confirmation screen.
12. Run the first calculation tests.

Do not begin generating astrological predictions before the foundational calculation engine has passed validation.

At the end of every development milestone, report:

- What was implemented.
- What is working.
- Tests executed.
- Test results.
- Known limitations.
- What remains.
- Exact commands to run the application locally.

# FINAL PRODUCT STANDARD

The finished application should make a user feel that they have access to a deeply knowledgeable, methodical and patient South Indian Vedic astrologer who:

- Understands the entire birth chart.
- Knows the classical principles.
- Explains planetary relationships.
- Understands Dasha timing.
- Connects multiple chart factors.
- Identifies contradictions.
- Explains why a conclusion was reached.
- Answers follow-up questions intelligently.
- Teaches the user Jyotisha.
- Does not invent answers when evidence is insufficient.

The ultimate goal is not to produce the most predictions.

It is to produce the most **reasoned, transparent, traceable and educational Jyotisha consultation experience possible**.

Begin implementation now.