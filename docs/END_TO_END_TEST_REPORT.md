# End to end test report

Generated 11 December 2026, 03.45 UTC from a real run of the complete suite on the branch `main`, version 0.12.7. Every status below is read from the pytest result file by `backend/tools/make_test_report.py`. Nothing is marked passed by hand.

## 1. Summary

| Measure | Count |
|---|---|
| Automated tests collected | 1240 |
| Passed | 1239 |
| Failed | 0 |
| Blocked, automated but skipped | 1 |
| Blocked, could not be run at all | 9 |
| Run time | 479 seconds |

## 2. Result by suite

| Suite | Tests | Passed | Failed | Blocked |
|---|---|---|---|---|
| `test_analysis_rules.py` | 47 | 47 | 0 | 0 |
| `test_astronomy_independent.py` | 102 | 102 | 0 | 0 |
| `test_birth_identity.py` | 10 | 9 | 0 | 1 |
| `test_consult.py` | 47 | 47 | 0 | 0 |
| `test_dasha.py` | 120 | 120 | 0 | 0 |
| `test_fixture_chennai.py` | 10 | 10 | 0 | 0 |
| `test_interpret.py` | 42 | 42 | 0 | 0 |
| `test_life_areas.py` | 53 | 53 | 0 | 0 |
| `test_memory.py` | 5 | 5 | 0 | 0 |
| `test_modes.py` | 44 | 44 | 0 | 0 |
| `test_places.py` | 22 | 22 | 0 | 0 |
| `test_privacy.py` | 8 | 8 | 0 | 0 |
| `test_reference_pyjhora.py` | 4 | 4 | 0 | 0 |
| `test_refinement.py` | 99 | 99 | 0 | 0 |
| `test_regression_api.py` | 91 | 91 | 0 | 0 |
| `test_regression_browser.py` | 177 | 177 | 0 | 0 |
| `test_sources.py` | 12 | 12 | 0 | 0 |
| `test_time_resolution.py` | 12 | 12 | 0 | 0 |
| `test_vargas.py` | 70 | 70 | 0 | 0 |
| `test_web_interface.py` | 4 | 4 | 0 | 0 |
| `test_zodiac_boundaries.py` | 261 | 261 | 0 | 0 |
| Total | 1240 | 1239 | 0 | 1 |

## 3. Named tests, one by one

The invented birth used throughout is 15 January 1990, 06.30, Bengaluru, unless the description says otherwise. The expected result of every row is the behaviour its description states.

### Reference chart

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| REF 001 | Reference birth identity | As expected | Pass | `tests/test_refinement.py::test_REF_001_reference_birth_identity` |

### Positioning and labels

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| POS 001 | No regional beta or assistant labels anywhere a visitor can see | As expected | Pass | `tests/test_refinement.py::test_POS_001_no_regional_beta_or_assistant_labels_anywhere_a_visitor_can_see` |
| POS 002 | Tagline chart label and consult name | As expected | Pass | `tests/test_refinement.py::test_POS_002_tagline_chart_label_and_consult_name` |

### Design rules

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| DES 001 | Only the five palette colours and their neutrals | As expected | Pass | `tests/test_refinement.py::test_DES_001_only_the_five_palette_colours_and_their_neutrals` |
| DES 002 | No emoji in the page files | As expected | Pass | `tests/test_refinement.py::test_DES_002_no_emoji_in_the_page_files` |
| DES 003 | Developer credit is exact and quiet | As expected | Pass | `tests/test_refinement.py::test_DES_003_developer_credit_is_exact_and_quiet` |
| DES 004 | Fonts are served from this server | As expected | Pass | `tests/test_refinement.py::test_DES_004_fonts_are_served_from_this_server` |

### Chart data the page draws

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| CHT 001 | Every chart carries house numbers counted from its own lagna | As expected | Pass | `tests/test_refinement.py::test_CHT_001_every_chart_carries_house_numbers_counted_from_its_own_lagna` |
| CHT 002 | Planet profiles hold every detail the panel shows | As expected | Pass | `tests/test_refinement.py::test_CHT_002_planet_profiles_hold_every_detail_the_panel_shows` |
| CHT 003 | Birth time sensitivity comes from real recalculation | As expected | Pass | `tests/test_refinement.py::test_CHT_003_birth_time_sensitivity_comes_from_real_recalculation` |

### Life area readings

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| AREA 001 | Sixteen areas with the ten part structure | As expected | Pass | `tests/test_refinement.py::test_AREA_001_sixteen_areas_with_the_ten_part_structure` |
| AREA 002 | Career reading cites this chart | As expected | Pass | `tests/test_refinement.py::test_AREA_002_career_reading_cites_this_chart` |
| AREA 003 | Unknown area and period are refused | As expected | Pass | `tests/test_refinement.py::test_AREA_003_unknown_area_and_period_are_refused` |

### Dasha periods

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| DAS 001 | Any period can be explained with exact dates | As expected | Pass | `tests/test_refinement.py::test_DAS_001_any_period_can_be_explained_with_exact_dates` |
| DAS 002 | First period is shown from the birth date and levels are named | As expected | Pass | `tests/test_refinement.py::test_DAS_002_first_period_is_shown_from_the_birth_date_and_levels_are_named` |

### Ask Jyotisha

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| ASK 001 | Consultation answers the named question types (Does my Navamsa support my birth chart?-navamsa-Navamsa Lagna is Vrishchika) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Does my Navamsa support my birth chart?-navamsa-Navamsa Lagna is Vrishchika]` |
| ASK 001 | Consultation answers the named question types (Explain the rule behind my career reading-career-rests on) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Explain the rule behind my career reading-career-rests on]` |
| ASK 001 | Consultation answers the named question types (How does my 10th house affect my career?-career-career) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[How does my 10th house affect my career?-career-career]` |
| ASK 001 | Consultation answers the named question types (Tell me about my 10th house-house:10-Your 10th house is Kanya, ruled by Mercury) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Tell me about my 10th house-house:10-Your 10th house is Kanya, ruled by Mercury]` |
| ASK 001 | Consultation answers the named question types (What is my current Mahadasha?-dasha-Mahadasha) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[What is my current Mahadasha?-dasha-Mahadasha]` |
| ASK 001 | Consultation answers the named question types (Why do some career factors disagree?-career-support) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Why do some career factors disagree?-career-support]` |
| ASK 001 | Consultation answers the named question types (Why is Saturn important in my chart?-planet:Saturn-Saturn) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Why is Saturn important in my chart?-planet:Saturn-Saturn]` |
| ASK 001 | Consultation answers the named question types (Why is this planet important?-clarify-Name the planet) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Why is this planet important?-clarify-Name the planet]` |
| ASK 001 | Consultation answers the named question types (Will I buy a house?-home-) | As expected | Pass | `tests/test_refinement.py::test_ASK_001_consultation_answers_the_named_question_types[Will I buy a house?-home-]` |
| ASK 002 | Reasoning can be opened in more detail | As expected | Pass | `tests/test_refinement.py::test_ASK_002_reasoning_can_be_opened_in_more_detail` |
| ASK 003 | No invented verses or citations | As expected | Pass | `tests/test_refinement.py::test_ASK_003_no_invented_verses_or_citations` |
| ASK 004 | Beginner and advanced questions (Explain my birth chart in simple English-simple-You were born with Dhanu rising) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[Explain my birth chart in simple English-simple-You were born with Dhanu rising]` |
| ASK 004 | Beginner and advanced questions (Explain the relationship between my 10th house and career.-career-10th) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[Explain the relationship between my 10th house and career.-career-10th]` |
| ASK 004 | Beginner and advanced questions (How does my chart relate to my career?-career-career) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[How does my chart relate to my career?-career-career]` |
| ASK 004 | Beginner and advanced questions (What does my Nakshatra mean?-nakshatra-Purva Phalguni, Pada 2, ruled by Venus) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[What does my Nakshatra mean?-nakshatra-Purva Phalguni, Pada 2, ruled by Venus]` |
| ASK 004 | Beginner and advanced questions (What does my current Dasha mean in everyday terms?-dasha-Vimshottari Dasha is a traditional system) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[What does my current Dasha mean in everyday terms?-dasha-Vimshottari Dasha is a traditional system]` |
| ASK 004 | Beginner and advanced questions (Which yogas are actually present?-yogas-4 combinations are established in your chart) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[Which yogas are actually present?-yogas-4 combinations are established in your chart]` |
| ASK 004 | Beginner and advanced questions (Why is Jupiter important in my chart?-planet:Jupiter-Jupiter sits in Mithuna in your 7th house) | As expected | Pass | `tests/test_refinement.py::test_ASK_004_beginner_and_advanced_questions[Why is Jupiter important in my chart?-planet:Jupiter-Jupiter sits in Mithuna in your 7th house]` |
| ASK 005 | Technical and simple follow ups keep the subject | As expected | Pass | `tests/test_refinement.py::test_ASK_005_technical_and_simple_follow_ups_keep_the_subject` |
| ASK 006 | Ordinary questions reach the canonical areas (How will my career and finances develop during Rahu Mahadasha?-career) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[How will my career and finances develop during Rahu Mahadasha?-career]` |
| ASK 006 | Ordinary questions reach the canonical areas (Tell me about debts and disputes-obstacles) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[Tell me about debts and disputes-obstacles]` |
| ASK 006 | Ordinary questions reach the canonical areas (Tell me about my research and intelligence-education) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[Tell me about my research and intelligence-education]` |
| ASK 006 | Ordinary questions reach the canonical areas (What are the turning points in my life phases?-timing) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[What are the turning points in my life phases?-timing]` |
| ASK 006 | Ordinary questions reach the canonical areas (Who are my supporters and community?-friends) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[Who are my supporters and community?-friends]` |
| ASK 006 | Ordinary questions reach the canonical areas (Will I settle abroad?-foreign) | As expected | Pass | `tests/test_refinement.py::test_ASK_006_ordinary_questions_reach_the_canonical_areas[Will I settle abroad?-foreign]` |

### Divisional chart rules

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| VAR 001 | Guide covers every implemented chart and nothing else | As expected | Pass | `tests/test_refinement.py::test_VAR_001_guide_covers_every_implemented_chart_and_nothing_else` |
| VAR 002 | Distance to the next change is exact (1) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[1]` |
| VAR 002 | Distance to the next change is exact (10) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[10]` |
| VAR 002 | Distance to the next change is exact (12) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[12]` |
| VAR 002 | Distance to the next change is exact (16) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[16]` |
| VAR 002 | Distance to the next change is exact (2) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[2]` |
| VAR 002 | Distance to the next change is exact (20) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[20]` |
| VAR 002 | Distance to the next change is exact (24) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[24]` |
| VAR 002 | Distance to the next change is exact (3) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[3]` |
| VAR 002 | Distance to the next change is exact (30) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[30]` |
| VAR 002 | Distance to the next change is exact (4) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[4]` |
| VAR 002 | Distance to the next change is exact (60) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[60]` |
| VAR 002 | Distance to the next change is exact (7) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[7]` |
| VAR 002 | Distance to the next change is exact (9) | As expected | Pass | `tests/test_refinement.py::test_VAR_002_distance_to_the_next_change_is_exact[9]` |

### One page Kundali PDF

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| KUN 001 | Kundali is one landscape page on either paper (a4-size1) | As expected | Pass | `tests/test_refinement.py::test_KUN_001_kundali_is_one_landscape_page_on_either_paper[a4-size1]` |
| KUN 001 | Kundali is one landscape page on either paper (letter-size0) | As expected | Pass | `tests/test_refinement.py::test_KUN_001_kundali_is_one_landscape_page_on_either_paper[letter-size0]` |
| KUN 002 | Kundali shows exactly what the application shows | As expected | Pass | `tests/test_refinement.py::test_KUN_002_kundali_shows_exactly_what_the_application_shows` |
| KUN 003 | Current period follows the date of preparation | As expected | Pass | `tests/test_refinement.py::test_KUN_003_current_period_follows_the_date_of_preparation` |

### Other PDF reports

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| PDF 001 | Four downloads and refusals | As expected | Pass | `tests/test_refinement.py::test_PDF_001_four_downloads_and_refusals` |
| PDF 002 | Comprehensive report holds every chart with matching placements | As expected | Pass | `tests/test_refinement.py::test_PDF_002_comprehensive_report_holds_every_chart_with_matching_placements` |
| PDF 003 | Essential report is a personal reading in four parts | As expected | Pass | `tests/test_refinement.py::test_PDF_003_essential_report_is_a_personal_reading_in_four_parts` |
| PDF 004 | Each chart can be downloaded alone (1) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[1]` |
| PDF 004 | Each chart can be downloaded alone (10) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[10]` |
| PDF 004 | Each chart can be downloaded alone (12) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[12]` |
| PDF 004 | Each chart can be downloaded alone (16) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[16]` |
| PDF 004 | Each chart can be downloaded alone (2) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[2]` |
| PDF 004 | Each chart can be downloaded alone (20) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[20]` |
| PDF 004 | Each chart can be downloaded alone (24) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[24]` |
| PDF 004 | Each chart can be downloaded alone (3) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[3]` |
| PDF 004 | Each chart can be downloaded alone (30) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[30]` |
| PDF 004 | Each chart can be downloaded alone (4) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[4]` |
| PDF 004 | Each chart can be downloaded alone (60) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[60]` |
| PDF 004 | Each chart can be downloaded alone (7) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[7]` |
| PDF 004 | Each chart can be downloaded alone (9) | As expected | Pass | `tests/test_refinement.py::test_PDF_004_each_chart_can_be_downloaded_alone[9]` |
| PDF 005 | Report differs by birth and never reuses another chart | As expected | Pass | `tests/test_refinement.py::test_PDF_005_report_differs_by_birth_and_never_reuses_another_chart` |
| PDF 006 | Page offers all three downloads | As expected | Pass | `tests/test_refinement.py::test_PDF_006_page_offers_all_three_downloads` |

### Browser journey, desktop

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| E2E 001 | Landing states the product and shows a calculated sample | As expected | Pass | `tests/test_regression_browser.py::test_E2E_001_landing_states_the_product_and_shows_a_calculated_sample` |
| E2E 002 | Form keeps entries and explains what is missing | As expected | Pass | `tests/test_regression_browser.py::test_E2E_002_form_keeps_entries_and_explains_what_is_missing` |
| E2E 003 | Birth identity matches the engine and can be corrected | As expected | Pass | `tests/test_regression_browser.py::test_E2E_003_birth_identity_matches_the_engine_and_can_be_corrected` |
| E2E 004 | Rasi chart draws every placement from the api | As expected | Pass | `tests/test_regression_browser.py::test_E2E_004_rasi_chart_draws_every_placement_from_the_api` |
| E2E 005 | Planet panel and every divisional chart | As expected | Pass | `tests/test_regression_browser.py::test_E2E_005_planet_panel_and_every_divisional_chart` |
| E2E 006 | Planets table matches the api | As expected | Pass | `tests/test_regression_browser.py::test_E2E_006_planets_table_matches_the_api` |
| E2E 007 | Dasha current period and any selected period | As expected | Pass | `tests/test_regression_browser.py::test_E2E_007_dasha_current_period_and_any_selected_period` |
| E2E 008 | Sixteen life areas open chart specific readings | As expected | Pass | `tests/test_regression_browser.py::test_E2E_008_sixteen_life_areas_open_chart_specific_readings` |
| E2E 009 | Ask jyotisha answers from the chart and keeps context | As expected | Pass | `tests/test_regression_browser.py::test_E2E_009_ask_jyotisha_answers_from_the_chart_and_keeps_context` |
| E2E 010 | Settings recalculate and birth details can be deleted | As expected | Pass | `tests/test_regression_browser.py::test_E2E_010_settings_recalculate_and_birth_details_can_be_deleted` |
| E2E 011 | Saved details reopen the chart after a reload | As expected | Pass | `tests/test_regression_browser.py::test_E2E_011_saved_details_reopen_the_chart_after_a_reload` |
| E2E 012 | Methodology and privacy pages | As expected | Pass | `tests/test_regression_browser.py::test_E2E_012_methodology_and_privacy_pages` |
| E2E 013 | Kundali pdf downloads and agrees with the screen | As expected | Pass | `tests/test_regression_browser.py::test_E2E_013_kundali_pdf_downloads_and_agrees_with_the_screen` |
| E2E 014 | Downloads tab gives all three reports and a zip | As expected | Pass | `tests/test_regression_browser.py::test_E2E_014_downloads_tab_gives_all_three_reports_and_a_zip` |
| E2E 015 | A failed report shows an error and never a saved state | As expected | Pass | `tests/test_regression_browser.py::test_E2E_015_a_failed_report_shows_an_error_and_never_a_saved_state` |
| E2E 016 | Glossary term help and three levels of explanation | As expected | Pass | `tests/test_regression_browser.py::test_E2E_016_glossary_term_help_and_three_levels_of_explanation` |

### Browser journey at nine viewports

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| MOB 001 | Whole journey at each viewport (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[desktop]` |
| MOB 001 | Whole journey at each viewport (landscape) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[landscape]` |
| MOB 001 | Whole journey at each viewport (tablet) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[tablet]` |
| MOB 001 | Whole journey at each viewport (w1024) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w1024]` |
| MOB 001 | Whole journey at each viewport (w320) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w320]` |
| MOB 001 | Whole journey at each viewport (w360) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w360]` |
| MOB 001 | Whole journey at each viewport (w375) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w375]` |
| MOB 001 | Whole journey at each viewport (w390) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w390]` |
| MOB 001 | Whole journey at each viewport (w414) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w414]` |
| MOB 001 | Whole journey at each viewport (w430) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w430]` |
| MOB 001 | Whole journey at each viewport (w768) | As expected | Pass | `tests/test_regression_browser.py::test_MOB_001_whole_journey_at_each_viewport[w768]` |

### Keyboard and contrast

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| A11Y 001 | Keyboard reaches the chart and text has contrast | As expected | Pass | `tests/test_regression_browser.py::test_A11Y_001_keyboard_reaches_the_chart_and_text_has_contrast` |

### API regression from the earlier audit

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| REG 001 | Valid birth returns a complete chart | As expected | Pass | `tests/test_regression_api.py::test_REG_001_valid_birth_returns_a_complete_chart` |
| REG 002 | Missing required field is rejected (birth_date) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[birth_date]` |
| REG 002 | Missing required field is rejected (birth_time) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[birth_time]` |
| REG 002 | Missing required field is rejected (latitude) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[latitude]` |
| REG 002 | Missing required field is rejected (longitude) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[longitude]` |
| REG 003 | Invalid date is rejected () | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[]` |
| REG 003 | Invalid date is rejected (1900-02-29) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1900-02-29]` |
| REG 003 | Invalid date is rejected (1990-02-30) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1990-02-30]` |
| REG 003 | Invalid date is rejected (1990-13-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1990-13-01]` |
| REG 003 | Invalid date is rejected (not a date) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[not a date]` |
| REG 004 | Future date is rejected with a clear message | As expected | Pass | `tests/test_regression_api.py::test_REG_004_future_date_is_rejected_with_a_clear_message` |
| REG 005 | A time later today is rejected but earlier today is accepted | As expected | Pass | `tests/test_regression_api.py::test_REG_005_a_time_later_today_is_rejected_but_earlier_today_is_accepted` |
| REG 006 | Date outside the supported range is rejected cleanly (0800-06-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[0800-06-01]` |
| REG 006 | Date outside the supported range is rejected cleanly (1200-01-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[1200-01-01]` |
| REG 006 | Date outside the supported range is rejected cleanly (1200-12-31) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[1200-12-31]` |
| REG 006 | Date outside the supported range is rejected cleanly (2400-01-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[2400-01-01]` |
| REG 007 | Old but supported date works and warns | As expected | Pass | `tests/test_regression_api.py::test_REG_007_old_but_supported_date_works_and_warns` |
| REG 008 | Invalid time is rejected () | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[]` |
| REG 008 | Invalid time is rejected (12:60:00) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[12:60:00]` |
| REG 008 | Invalid time is rejected (25:00:00) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[25:00:00]` |
| REG 008 | Invalid time is rejected (noon) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[noon]` |
| REG 009 | Coordinates out of range are rejected (-91-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[-91-77]` |
| REG 009 | Coordinates out of range are rejected (12--181) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[12--181]` |
| REG 009 | Coordinates out of range are rejected (12-200) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[12-200]` |
| REG 009 | Coordinates out of range are rejected (90-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[90-77]` |
| REG 009 | Coordinates out of range are rejected (95-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[95-77]` |
| REG 010 | Unknown place returns no candidates and never guesses | As expected | Pass | `tests/test_regression_api.py::test_REG_010_unknown_place_returns_no_candidates_and_never_guesses` |
| REG 011 | Ambiguous city returns several candidates for the user to choose | As expected | Pass | `tests/test_regression_api.py::test_REG_011_ambiguous_city_returns_several_candidates_for_the_user_to_choose` |
| REG 012 | Locations outside india resolve with their own time zone (London-GB-Europe/London) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[London-GB-Europe/London]` |
| REG 012 | Locations outside india resolve with their own time zone (Nairobi-KE-Africa/Nairobi) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Nairobi-KE-Africa/Nairobi]` |
| REG 012 | Locations outside india resolve with their own time zone (Sydney-AU-Australia/Sydney) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Sydney-AU-Australia/Sydney]` |
| REG 012 | Locations outside india resolve with their own time zone (Tokyo-JP-Asia/Tokyo) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Tokyo-JP-Asia/Tokyo]` |
| REG 012 | Locations outside india resolve with their own time zone (Toronto-CA-America/Toronto) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Toronto-CA-America/Toronto]` |
| REG 013 | Historical time zone offset is used | As expected | Pass | `tests/test_regression_api.py::test_REG_013_historical_time_zone_offset_is_used` |
| REG 014 | Us spring forward gap is rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_014_us_spring_forward_gap_is_rejected` |
| REG 015 | Us fall back hour asks which one and each choice differs | As expected | Pass | `tests/test_regression_api.py::test_REG_015_us_fall_back_hour_asks_which_one_and_each_choice_differs` |
| REG 016 | One second either side of midnight is continuous | As expected | Pass | `tests/test_regression_api.py::test_REG_016_one_second_either_side_of_midnight_is_continuous` |
| REG 017 | Leap day is accepted | As expected | Pass | `tests/test_regression_api.py::test_REG_017_leap_day_is_accepted` |
| REG 018 | Coordinates on two sides of a time zone border use different zones | As expected | Pass | `tests/test_regression_api.py::test_REG_018_coordinates_on_two_sides_of_a_time_zone_border_use_different_zones` |
| REG 019 | Open ocean coordinates use a longitude zone and say so | As expected | Pass | `tests/test_regression_api.py::test_REG_019_open_ocean_coordinates_use_a_longitude_zone_and_say_so` |
| REG 020 | Place name is length limited and markup is harmless | As expected | Pass | `tests/test_regression_api.py::test_REG_020_place_name_is_length_limited_and_markup_is_harmless` |
| REG 021 | All nine grahas appear exactly once and chart agrees with table | As expected | Pass | `tests/test_regression_api.py::test_REG_021_all_nine_grahas_appear_exactly_once_and_chart_agrees_with_table` |
| REG 022 | Nodes are opposite and luminaries are never retrograde | As expected | Pass | `tests/test_regression_api.py::test_REG_022_nodes_are_opposite_and_luminaries_are_never_retrograde` |
| REG 023 | Combustion flag matches the separation and orb | As expected | Pass | `tests/test_regression_api.py::test_REG_023_combustion_flag_matches_the_separation_and_orb` |
| REG 024 | Degree formatting is degrees minutes seconds within range | As expected | Pass | `tests/test_regression_api.py::test_REG_024_degree_formatting_is_degrees_minutes_seconds_within_range` |
| REG 025 | Nakshatra lord and pada follow from the longitude | As expected | Pass | `tests/test_regression_api.py::test_REG_025_nakshatra_lord_and_pada_follow_from_the_longitude` |
| REG 026 | Editing the birth time changes the lagna and keeps slow planets | As expected | Pass | `tests/test_regression_api.py::test_REG_026_editing_the_birth_time_changes_the_lagna_and_keeps_slow_planets` |
| REG 027 | Lagna sign change is located and consistent on both sides | As expected | Pass | `tests/test_regression_api.py::test_REG_027_lagna_sign_change_is_located_and_consistent_on_both_sides` |
| REG 028 | Ayanamsha setting shifts every point by the same amount | As expected | Pass | `tests/test_regression_api.py::test_REG_028_ayanamsha_setting_shifts_every_point_by_the_same_amount` |
| REG 029 | Node setting changes only the nodes | As expected | Pass | `tests/test_regression_api.py::test_REG_029_node_setting_changes_only_the_nodes` |
| REG 030 | Three dasha levels are complete continuous and total 120 years | As expected | Pass | `tests/test_regression_api.py::test_REG_030_three_dasha_levels_are_complete_continuous_and_total_120_years` |
| REG 031 | Birth balance matches the moon position | As expected | Pass | `tests/test_regression_api.py::test_REG_031_birth_balance_matches_the_moon_position` |
| REG 032 | Current period follows the date and boundaries are start inclusive | As expected | Pass | `tests/test_regression_api.py::test_REG_032_current_period_follows_the_date_and_boundaries_are_start_inclusive` |
| REG 033 | Very early and very late life are covered or reported honestly | As expected | Pass | `tests/test_regression_api.py::test_REG_033_very_early_and_very_late_life_are_covered_or_reported_honestly` |
| REG 034 | Hamsa needs dignity and a kendra and is not given for either alone | As expected | Pass | `tests/test_regression_api.py::test_REG_034_hamsa_needs_dignity_and_a_kendra_and_is_not_given_for_either_alone` |
| REG 035 | Budhaditya needs the same sign and states combustion | As expected | Pass | `tests/test_regression_api.py::test_REG_035_budhaditya_needs_the_same_sign_and_states_combustion` |
| REG 036 | Dhana needs two different wealth lords actually linked | As expected | Pass | `tests/test_regression_api.py::test_REG_036_dhana_needs_two_different_wealth_lords_actually_linked` |
| REG 037 | Viparita needs a dusthana lord in a dusthana and flags a lagna lord conflict | As expected | Pass | `tests/test_regression_api.py::test_REG_037_viparita_needs_a_dusthana_lord_in_a_dusthana_and_flags_a_lagna_lord_conflict` |
| REG 038 | Parivartana needs a true exchange and is classified | As expected | Pass | `tests/test_regression_api.py::test_REG_038_parivartana_needs_a_true_exchange_and_is_classified` |
| REG 039 | Lagna lord strength rules never fire together | As expected | Pass | `tests/test_regression_api.py::test_REG_039_lagna_lord_strength_rules_never_fire_together` |
| REG 040 | Weakening factors are stated beside a yoga and never hidden | As expected | Pass | `tests/test_regression_api.py::test_REG_040_weakening_factors_are_stated_beside_a_yoga_and_never_hidden` |
| REG 041 | Every fired rule exposes condition evidence and unverified status | As expected | Pass | `tests/test_regression_api.py::test_REG_041_every_fired_rule_exposes_condition_evidence_and_unverified_status` |
| REG 042 | No answer quotes a classical verse or names a text | As expected | Pass | `tests/test_regression_api.py::test_REG_042_no_answer_quotes_a_classical_verse_or_names_a_text` |
| REG 043 | All sixteen life areas answer with evidence for and against visible | As expected | Pass | `tests/test_regression_api.py::test_REG_043_all_sixteen_life_areas_answer_with_evidence_for_and_against_visible` |
| REG 044 | Empty and blank questions are rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_044_empty_and_blank_questions_are_rejected` |
| REG 045 | Every explanation depth answers with the same rating (detailed) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[detailed]` |
| REG 045 | Every explanation depth answers with the same rating (expert) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[expert]` |
| REG 045 | Every explanation depth answers with the same rating (simple) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[simple]` |
| REG 045 | Every explanation depth answers with the same rating (teach) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[teach]` |
| REG 046 | Unknown depth is rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_046_unknown_depth_is_rejected` |
| REG 047 | Planet dasha yoga and outlook questions route correctly (Do I have any yogas?-yogas) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[Do I have any yogas?-yogas]` |
| REG 047 | Planet dasha yoga and outlook questions route correctly (Tell me about Saturn-planet:Saturn) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[Tell me about Saturn-planet:Saturn]` |
| REG 047 | Planet dasha yoga and outlook questions route correctly (What does the next five years look like?-outlook) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[What does the next five years look like?-outlook]` |
| REG 047 | Planet dasha yoga and outlook questions route correctly (What is my current dasha?-dasha) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[What is my current dasha?-dasha]` |
| REG 048 | Follow up questions keep the topic and give a different focused answer | As expected | Pass | `tests/test_regression_api.py::test_REG_048_follow_up_questions_keep_the_topic_and_give_a_different_focused_answer` |
| REG 049 | A follow up with no earlier topic is not guessed | As expected | Pass | `tests/test_regression_api.py::test_REG_049_a_follow_up_with_no_earlier_topic_is_not_guessed` |
| REG 050 | Unsupported and refused questions say so | As expected | Pass | `tests/test_regression_api.py::test_REG_050_unsupported_and_refused_questions_say_so` |
| REG 051 | Yoga answer explains each yoga for this chart with the conditions one level down | As expected | Pass | `tests/test_regression_api.py::test_REG_051_yoga_answer_explains_each_yoga_for_this_chart_with_the_conditions_one_level_down` |
| REG 052 | Sample chart is real engine output for the invented birth | As expected | Pass | `tests/test_regression_api.py::test_REG_052_sample_chart_is_real_engine_output_for_the_invented_birth` |
| REG 053 | Security headers no caching and no cross origin access | As expected | Pass | `tests/test_regression_api.py::test_REG_053_security_headers_no_caching_and_no_cross_origin_access` |
| REG 054 | Errors never leak paths stack traces or library names | As expected | Pass | `tests/test_regression_api.py::test_REG_054_errors_never_leak_paths_stack_traces_or_library_names` |
| REG 055 | Malformed and oversized requests are rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_055_malformed_and_oversized_requests_are_rejected` |
| REG 056 | Rate limiter blocks a burst and recovers | As expected | Pass | `tests/test_regression_api.py::test_REG_056_rate_limiter_blocks_a_burst_and_recovers` |
| REG 057 | Concurrent requests give identical results | As expected | Pass | `tests/test_regression_api.py::test_REG_057_concurrent_requests_give_identical_results` |
| REG 058 | Concurrent different charts do not bleed into each other | As expected | Pass | `tests/test_regression_api.py::test_REG_058_concurrent_different_charts_do_not_bleed_into_each_other` |
| REG 059 | Repeated chart generation is stable | As expected | Pass | `tests/test_regression_api.py::test_REG_059_repeated_chart_generation_is_stable` |
| REG 060 | No birth detail is written to server logs | As expected | Pass | `tests/test_regression_api.py::test_REG_060_no_birth_detail_is_written_to_server_logs` |
| REG 061 | An unrelated question mid conversation does not repeat the last topic | As expected | Pass | `tests/test_regression_api.py::test_REG_061_an_unrelated_question_mid_conversation_does_not_repeat_the_last_topic` |
| REG 062 | Shared transit scan matches a direct scan from the exact moment | As expected | Pass | `tests/test_regression_api.py::test_REG_062_shared_transit_scan_matches_a_direct_scan_from_the_exact_moment` |
| REG 063 | Chart calculation stays fast | As expected | Pass | `tests/test_regression_api.py::test_REG_063_chart_calculation_stays_fast` |
| REG 064 | Large responses are compressed and keep their security headers | As expected | Pass | `tests/test_regression_api.py::test_REG_064_large_responses_are_compressed_and_keep_their_security_headers` |

### Release behaviour

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| REL 001 | Page files are revalidated so a new release shows at once | As expected | Pass | `tests/test_refinement.py::test_REL_001_page_files_are_revalidated_so_a_new_release_shows_at_once` |

### Essential report. Current planetary periods

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| ESS 001 | Current periods section matches the engine and the other reports | As expected | Pass | `tests/test_refinement.py::test_ESS_001_current_periods_section_matches_the_engine_and_the_other_reports` |
| ESS 002 | The highlighted period follows the generation date (2010-06-01-Moon-None) | As expected | Pass | `tests/test_refinement.py::test_ESS_002_the_highlighted_period_follows_the_generation_date[2010-06-01-Moon-None]` |
| ESS 002 | The highlighted period follows the generation date (2022-03-01-Mars-None) | As expected | Pass | `tests/test_refinement.py::test_ESS_002_the_highlighted_period_follows_the_generation_date[2022-03-01-Mars-None]` |
| ESS 002 | The highlighted period follows the generation date (2030-01-01-Rahu-Jupiter) | As expected | Pass | `tests/test_refinement.py::test_ESS_002_the_highlighted_period_follows_the_generation_date[2030-01-01-Rahu-Jupiter]` |
| ESS 002 | The highlighted period follows the generation date (2050-07-01-Jupiter-None) | As expected | Pass | `tests/test_refinement.py::test_ESS_002_the_highlighted_period_follows_the_generation_date[2050-07-01-Jupiter-None]` |
| ESS 003 | A boundary instant belongs to the period that begins | As expected | Pass | `tests/test_refinement.py::test_ESS_003_a_boundary_instant_belongs_to_the_period_that_begins` |
| ESS 004 | A different birth gets its own periods | As expected | Pass | `tests/test_refinement.py::test_ESS_004_a_different_birth_gets_its_own_periods` |

### Canonical life areas

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| TAX 001 | One canonical list in the same order everywhere | As expected | Pass | `tests/test_refinement.py::test_TAX_001_one_canonical_list_in_the_same_order_everywhere` |
| TAX 002 | Older names and engine keys still open the same area | As expected | Pass | `tests/test_refinement.py::test_TAX_002_older_names_and_engine_keys_still_open_the_same_area` |
| TAX 003 | Assessment labels replace the old ratings | As expected | Pass | `tests/test_refinement.py::test_TAX_003_assessment_labels_replace_the_old_ratings` |

### Timing area and period reasons

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| TIM 001 | Timing area is integrative and names three levels | As expected | Pass | `tests/test_refinement.py::test_TIM_001_timing_area_is_integrative_and_names_three_levels` |
| TIM 002 | Each area gives dated timing only where the periods support it | As expected | Pass | `tests/test_refinement.py::test_TIM_002_each_area_gives_dated_timing_only_where_the_periods_support_it` |

### Repetition in the full report

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| REP 001 | Full report explains a fact once and shows no empty heading | As expected | Pass | `tests/test_refinement.py::test_REP_001_full_report_explains_a_fact_once_and_shows_no_empty_heading` |

### Plain language layer

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| PLN 001 | Glossary has every term in plain words tied to this chart | As expected | Pass | `tests/test_refinement.py::test_PLN_001_glossary_has_every_term_in_plain_words_tied_to_this_chart` |
| PLN 002 | Every planet is explained simply before any technical detail | As expected | Pass | `tests/test_refinement.py::test_PLN_002_every_planet_is_explained_simply_before_any_technical_detail` |
| PLN 003 | Each life area opens with a beginner introduction and an illustration | As expected | Pass | `tests/test_refinement.py::test_PLN_003_each_life_area_opens_with_a_beginner_introduction_and_an_illustration` |
| PLN 004 | Dasha levels are explained without calling a period good or bad | As expected | Pass | `tests/test_refinement.py::test_PLN_004_dasha_levels_are_explained_without_calling_a_period_good_or_bad` |

### Yoga audit

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| YOG 001 | Audit lists every rule with conditions and agrees with the engine | As expected | Pass | `tests/test_refinement.py::test_YOG_001_audit_lists_every_rule_with_conditions_and_agrees_with_the_engine` |
| YOG 002 | Audit never disagrees with the engine over many charts | As expected | Pass | `tests/test_refinement.py::test_YOG_002_audit_never_disagrees_with_the_engine_over_many_charts` |

### Export consistency

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| EXP 001 | All three reports and the zip carry one fingerprint and one set of values | As expected | Pass | `tests/test_refinement.py::test_EXP_001_all_three_reports_and_the_zip_carry_one_fingerprint_and_one_set_of_values` |
| EXP 002 | A report is refused when its data disagrees with the calculation | As expected | Pass | `tests/test_refinement.py::test_EXP_002_a_report_is_refused_when_its_data_disagrees_with_the_calculation` |
| EXP 003 | Fingerprint changes with every material setting | As expected | Pass | `tests/test_refinement.py::test_EXP_003_fingerprint_changes_with_every_material_setting` |

### Usage events

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| GA 001 | Usage events fire once per success with fixed names only | As expected | Pass | `tests/test_regression_browser.py::test_GA_001_usage_events_fire_once_per_success_with_fixed_names_only` |
| GA 002 | Events carry no birth detail and the page works without the counter | As expected | Pass | `tests/test_regression_browser.py::test_GA_002_events_carry_no_birth_detail_and_the_page_works_without_the_counter` |
| GA 003 | The six step counting sequence in one browser session | As expected | Pass | `tests/test_regression_browser.py::test_GA_003_the_six_step_counting_sequence_in_one_browser_session` |

### Landing page. Introduction, sample chart, free reports

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| HOME 001 | Understanding jyotisha introduction (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_HOME_001_understanding_jyotisha_introduction[desktop]` |
| HOME 001 | Understanding jyotisha introduction (w320) | As expected | Pass | `tests/test_regression_browser.py::test_HOME_001_understanding_jyotisha_introduction[w320]` |
| HOME 001 | Understanding jyotisha introduction (w390) | As expected | Pass | `tests/test_regression_browser.py::test_HOME_001_understanding_jyotisha_introduction[w390]` |
| HOME 002 | Sample caption and three free reports (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_HOME_002_sample_caption_and_three_free_reports[desktop]` |
| HOME 002 | Sample caption and three free reports (w390) | As expected | Pass | `tests/test_regression_browser.py::test_HOME_002_sample_caption_and_three_free_reports[w390]` |
| HOME 003 | Sample chart opens in full without saving or counting | As expected | Pass | `tests/test_regression_browser.py::test_HOME_003_sample_chart_opens_in_full_without_saving_or_counting` |
| HOME 004 | Closing the sample returns to the landing page | As expected | Pass | `tests/test_regression_browser.py::test_HOME_004_closing_the_sample_returns_to_the_landing_page` |

### Engine wake up and request economy

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| WAKE 001 | Engine is woken in the background with bounded retries | As expected | Pass | `tests/test_regression_browser.py::test_WAKE_001_engine_is_woken_in_the_background_with_bounded_retries` |
| WAKE 002 | One calculation per submit and none while moving between tabs | As expected | Pass | `tests/test_regression_browser.py::test_WAKE_002_one_calculation_per_submit_and_none_while_moving_between_tabs` |

### Place of birth. Suggestions, selection and display

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| PLACE 001 | Fremont california is found confirmed and calculated (Fremont) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_001_fremont_california_is_found_confirmed_and_calculated[Fremont]` |
| PLACE 001 | Fremont california is found confirmed and calculated (Fremont, CA) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_001_fremont_california_is_found_confirmed_and_calculated[Fremont, CA]` |
| PLACE 001 | Fremont california is found confirmed and calculated (fremont california) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_001_fremont_california_is_found_confirmed_and_calculated[fremont california]` |
| PLACE 001 | Fremont california is found confirmed and calculated (fremont, california) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_001_fremont_california_is_found_confirmed_and_calculated[fremont, california]` |
| PLACE 002 | Keyboard selects a suggestion and enter never submits unconfirmed text | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_002_keyboard_selects_a_suggestion_and_enter_never_submits_unconfirmed_text` |
| PLACE 003 | Touch selection and full names on a phone (bengaluru-Bengaluru, Karnataka, India-Asia/Kolkata) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_003_touch_selection_and_full_names_on_a_phone[bengaluru-Bengaluru, Karnataka, India-Asia/Kolkata]` |
| PLACE 003 | Touch selection and full names on a phone (cambridge, england-Cambridge, England, United Kingdom-Europe/London) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_003_touch_selection_and_full_names_on_a_phone[cambridge, england-Cambridge, England, United Kingdom-Europe/London]` |
| PLACE 003 | Touch selection and full names on a phone (london-London, England, United Kingdom-Europe/London) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_003_touch_selection_and_full_names_on_a_phone[london-London, England, United Kingdom-Europe/London]` |
| PLACE 003 | Touch selection and full names on a phone (mississauga-Mississauga, Ontario, Canada-America/Toronto) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_003_touch_selection_and_full_names_on_a_phone[mississauga-Mississauga, Ontario, Canada-America/Toronto]` |
| PLACE 003 | Touch selection and full names on a phone (singapore-Singapore-Asia/Singapore) | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_003_touch_selection_and_full_names_on_a_phone[singapore-Singapore-Asia/Singapore]` |
| PLACE 004 | Typed text without a selection is not a place | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_004_typed_text_without_a_selection_is_not_a_place` |
| PLACE 005 | No results offers coordinates and manual entry calculates | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_005_no_results_offers_coordinates_and_manual_entry_calculates` |
| PLACE 006 | Same name in several states is told apart | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_006_same_name_in_several_states_is_told_apart` |
| PLACE 007 | A late answer cannot replace a newer choice | As expected | Pass | `tests/test_regression_browser.py::test_PLACE_007_a_late_answer_cannot_replace_a_newer_choice` |

### Sleeping engine, failed lookups and recovery

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| ERR 001 | Place search meets a sleeping engine and carries on by itself (bengaluru-Bengaluru, Karnataka, India) | As expected | Pass | `tests/test_regression_browser.py::test_ERR_001_place_search_meets_a_sleeping_engine_and_carries_on_by_itself[bengaluru-Bengaluru, Karnataka, India]` |
| ERR 001 | Place search meets a sleeping engine and carries on by itself (fremont, california-Fremont, California, United States) | As expected | Pass | `tests/test_regression_browser.py::test_ERR_001_place_search_meets_a_sleeping_engine_and_carries_on_by_itself[fremont, california-Fremont, California, United States]` |
| ERR 002 | Place search that never wakes can be retried without a reload | As expected | Pass | `tests/test_regression_browser.py::test_ERR_002_place_search_that_never_wakes_can_be_retried_without_a_reload` |
| ERR 003 | Place data failure is reported as a lookup problem | As expected | Pass | `tests/test_regression_browser.py::test_ERR_003_place_data_failure_is_reported_as_a_lookup_problem` |
| ERR 004 | Chart request meets a 502 waits for readiness and finishes | As expected | Pass | `tests/test_regression_browser.py::test_ERR_004_chart_request_meets_a_502_waits_for_readiness_and_finishes` |
| ERR 005 | Engine that takes too long keeps the details for one more press | As expected | Pass | `tests/test_regression_browser.py::test_ERR_005_engine_that_takes_too_long_keeps_the_details_for_one_more_press` |
| ERR 006 | A calculation fault is worded as ours and shows no status code | As expected | Pass | `tests/test_regression_browser.py::test_ERR_006_a_calculation_fault_is_worded_as_ours_and_shows_no_status_code` |
| ERR 007 | A host loading page in place of an answer is treated as waking | As expected | Pass | `tests/test_regression_browser.py::test_ERR_007_a_host_loading_page_in_place_of_an_answer_is_treated_as_waking` |
| ERR 008 | A request that never answers ends in a retry and not an endless wait (bangalore) | As expected | Pass | `tests/test_regression_browser.py::test_ERR_008_a_request_that_never_answers_ends_in_a_retry_and_not_an_endless_wait[bangalore]` |
| ERR 008 | A request that never answers ends in a retry and not an endless wait (davangere) | As expected | Pass | `tests/test_regression_browser.py::test_ERR_008_a_request_that_never_answers_ends_in_a_retry_and_not_an_endless_wait[davangere]` |
| ERR 009 | A host with no running service is reported quickly | As expected | Pass | `tests/test_regression_browser.py::test_ERR_009_a_host_with_no_running_service_is_reported_quickly` |
| ERR 010 | Many waiting searches share one readiness check and only the newest is shown | As expected | Pass | `tests/test_regression_browser.py::test_ERR_010_many_waiting_searches_share_one_readiness_check_and_only_the_newest_is_shown` |
| ERR 011 | A slow but working search shows searching and then the cities | As expected | Pass | `tests/test_regression_browser.py::test_ERR_011_a_slow_but_working_search_shows_searching_and_then_the_cities` |

### Birth details form validation

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| FORM 001 | Calculate is enabled only when every detail is valid | As expected | Pass | `tests/test_regression_browser.py::test_FORM_001_calculate_is_enabled_only_when_every_detail_is_valid` |
| FORM 002 | Dates future leap and old and correction after a mistake | As expected | Pass | `tests/test_regression_browser.py::test_FORM_002_dates_future_leap_and_old_and_correction_after_a_mistake` |
| FORM 003 | Place before selection shows instruction loading and distinct suggestions (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_FORM_003_place_before_selection_shows_instruction_loading_and_distinct_suggestions[desktop]` |
| FORM 003 | Place before selection shows instruction loading and distinct suggestions (w390) | As expected | Pass | `tests/test_regression_browser.py::test_FORM_003_place_before_selection_shows_instruction_loading_and_distinct_suggestions[w390]` |
| FORM 004 | Confirmed place card and change clears everything (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_FORM_004_confirmed_place_card_and_change_clears_everything[desktop]` |
| FORM 004 | Confirmed place card and change clears everything (w320) | As expected | Pass | `tests/test_regression_browser.py::test_FORM_004_confirmed_place_card_and_change_clears_everything[w320]` |
| FORM 004 | Confirmed place card and change clears everything (w390) | As expected | Pass | `tests/test_regression_browser.py::test_FORM_004_confirmed_place_card_and_change_clears_everything[w390]` |
| FORM 005 | Unsure of the time calculates with noon and says so | As expected | Pass | `tests/test_regression_browser.py::test_FORM_005_unsure_of_the_time_calculates_with_noon_and_says_so` |
| FORM 006 | Fields are consistent keyboard works and the button states differ | As expected | Pass | `tests/test_regression_browser.py::test_FORM_006_fields_are_consistent_keyboard_works_and_the_button_states_differ` |

### Tab order, history and direct links

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| NAV 001 | Tab order follows the reader and the active tab is marked (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_NAV_001_tab_order_follows_the_reader_and_the_active_tab_is_marked[desktop]` |
| NAV 001 | Tab order follows the reader and the active tab is marked (w320) | As expected | Pass | `tests/test_regression_browser.py::test_NAV_001_tab_order_follows_the_reader_and_the_active_tab_is_marked[w320]` |
| NAV 001 | Tab order follows the reader and the active tab is marked (w390) | As expected | Pass | `tests/test_regression_browser.py::test_NAV_001_tab_order_follows_the_reader_and_the_active_tab_is_marked[w390]` |
| NAV 002 | Back forward and a direct link open the right tab | As expected | Pass | `tests/test_regression_browser.py::test_NAV_002_back_forward_and_a_direct_link_open_the_right_tab` |

### One place for downloads

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| DL 001 | Every page points to downloads and only downloads saves files | As expected | Pass | `tests/test_regression_browser.py::test_DL_001_every_page_points_to_downloads_and_only_downloads_saves_files` |

### Life area indication badges

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| BADGE 001 | Short labels fit inside every life area card (birth0-desktop) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-desktop]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-tablet) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-tablet]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w1024) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w1024]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w320) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w320]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w360) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w360]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w390) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w390]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w430) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w430]` |
| BADGE 001 | Short labels fit inside every life area card (birth0-w768) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth0-w768]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-desktop) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-desktop]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-tablet) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-tablet]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w1024) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w1024]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w320) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w320]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w360) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w360]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w390) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w390]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w430) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w430]` |
| BADGE 001 | Short labels fit inside every life area card (birth1-w768) | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_001_short_labels_fit_inside_every_life_area_card[birth1-w768]` |
| BADGE 002 | Only the wording changed and the longest case still fits | As expected | Pass | `tests/test_regression_browser.py::test_BADGE_002_only_the_wording_changed_and_the_longest_case_still_fits` |

### Simple and technical views of one answer

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| MODE 001 | Planet views differ in kind and share every fact (Jupiter-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Jupiter-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Jupiter-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Jupiter-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Jupiter-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Jupiter-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Ketu-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Ketu-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Ketu-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Ketu-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Ketu-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Ketu-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Mars-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mars-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Mars-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mars-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Mars-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mars-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Mercury-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mercury-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Mercury-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mercury-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Mercury-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Mercury-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Moon-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Moon-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Moon-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Moon-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Moon-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Moon-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Rahu-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Rahu-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Rahu-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Rahu-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Rahu-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Rahu-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Saturn-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Saturn-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Saturn-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Saturn-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Saturn-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Saturn-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Sun-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Sun-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Sun-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Sun-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Sun-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Sun-2]` |
| MODE 001 | Planet views differ in kind and share every fact (Venus-0) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Venus-0]` |
| MODE 001 | Planet views differ in kind and share every fact (Venus-1) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Venus-1]` |
| MODE 001 | Planet views differ in kind and share every fact (Venus-2) | As expected | Pass | `tests/test_modes.py::test_MODE_001_planet_views_differ_in_kind_and_share_every_fact[Venus-2]` |
| MODE 002 | Technical view invents nothing (0) | As expected | Pass | `tests/test_modes.py::test_MODE_002_technical_view_invents_nothing[0]` |
| MODE 002 | Technical view invents nothing (1) | As expected | Pass | `tests/test_modes.py::test_MODE_002_technical_view_invents_nothing[1]` |
| MODE 002 | Technical view invents nothing (2) | As expected | Pass | `tests/test_modes.py::test_MODE_002_technical_view_invents_nothing[2]` |
| MODE 003 | Area views differ and keep the same classification (career-0) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[career-0]` |
| MODE 003 | Area views differ and keep the same classification (career-1) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[career-1]` |
| MODE 003 | Area views differ and keep the same classification (career-2) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[career-2]` |
| MODE 003 | Area views differ and keep the same classification (health-0) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[health-0]` |
| MODE 003 | Area views differ and keep the same classification (health-1) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[health-1]` |
| MODE 003 | Area views differ and keep the same classification (health-2) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[health-2]` |
| MODE 003 | Area views differ and keep the same classification (marriage-0) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[marriage-0]` |
| MODE 003 | Area views differ and keep the same classification (marriage-1) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[marriage-1]` |
| MODE 003 | Area views differ and keep the same classification (marriage-2) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[marriage-2]` |
| MODE 003 | Area views differ and keep the same classification (wealth-0) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[wealth-0]` |
| MODE 003 | Area views differ and keep the same classification (wealth-1) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[wealth-1]` |
| MODE 003 | Area views differ and keep the same classification (wealth-2) | As expected | Pass | `tests/test_modes.py::test_MODE_003_area_views_differ_and_keep_the_same_classification[wealth-2]` |
| MODE 004 | Dasha views differ | As expected | Pass | `tests/test_modes.py::test_MODE_004_dasha_views_differ` |
| MODE 005 | The mode travels through the api and is never guessed | As expected | Pass | `tests/test_modes.py::test_MODE_005_the_mode_travels_through_the_api_and_is_never_guessed` |
| MODE 006 | Switching views inside one answer (desktop-Tell me about Rahu-Rahu) | As expected | Pass | `tests/test_modes.py::test_MODE_006_switching_views_inside_one_answer[desktop-Tell me about Rahu-Rahu]` |
| MODE 006 | Switching views inside one answer (desktop-Tell me about my career-Career) | As expected | Pass | `tests/test_modes.py::test_MODE_006_switching_views_inside_one_answer[desktop-Tell me about my career-Career]` |
| MODE 006 | Switching views inside one answer (w390-Why is Saturn important in my chart?-Saturn) | As expected | Pass | `tests/test_modes.py::test_MODE_006_switching_views_inside_one_answer[w390-Why is Saturn important in my chart?-Saturn]` |
| MODE 007 | A failed view leaves the main answer and answers without views show no switch | As expected | Pass | `tests/test_modes.py::test_MODE_007_a_failed_view_leaves_the_main_answer_and_answers_without_views_show_no_switch` |

### Birth identity card alignment

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| IDENT 001 | Identity card columns rows and help icons line up (birth0-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-desktop-5]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-tablet-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w1024-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w320-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w360-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w360-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w390-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w430-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w600-2) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w600-2]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth0-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth0-w768-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-desktop-5]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-tablet-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w1024-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w320-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w360-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w360-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w390-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w430-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w600-2) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w600-2]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth1-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth1-w768-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-desktop-5]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-tablet-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w1024-3]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w320-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w360-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w360-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w390-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w430-1]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w600-2) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w600-2]` |
| IDENT 001 | Identity card columns rows and help icons line up (birth2-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_001_identity_card_columns_rows_and_help_icons_line_up[birth2-w768-3]` |
| IDENT 002 | Long values wrap without moving the other columns (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_002_long_values_wrap_without_moving_the_other_columns[desktop]` |
| IDENT 002 | Long values wrap without moving the other columns (w320) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_002_long_values_wrap_without_moving_the_other_columns[w320]` |
| IDENT 002 | Long values wrap without moving the other columns (w768) | As expected | Pass | `tests/test_regression_browser.py::test_IDENT_002_long_values_wrap_without_moving_the_other_columns[w768]` |

### Confirmation step identity summary

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-desktop-5]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-tablet-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-w1024-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-w320-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-w390-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-w430-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth0-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth0-w768-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-desktop-5]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-tablet-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-w1024-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-w320-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-w390-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-w430-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth1-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth1-w768-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-desktop-5]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-tablet-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-w1024-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-w320-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-w390-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-w430-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth2-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth2-w768-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-desktop-5) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-desktop-5]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-tablet-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-tablet-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-w1024-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-w1024-3]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-w320-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-w320-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-w390-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-w390-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-w430-1) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-w430-1]` |
| CONF 001 | Confirmation step shows the same identity card as the overview (birth3-w768-3) | As expected | Pass | `tests/test_regression_browser.py::test_CONF_001_confirmation_step_shows_the_same_identity_card_as_the_overview[birth3-w768-3]` |
| CONF 002 | A birth near a boundary keeps its warning and the chart is not changed | As expected | Pass | `tests/test_regression_browser.py::test_CONF_002_a_birth_near_a_boundary_keeps_its_warning_and_the_chart_is_not_changed` |

### Source grounding and rule register

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| SRC 001 | Register holds every rule with the required fields and claims nothing unverified | As expected | Pass | `tests/test_sources.py::test_SRC_001_register_holds_every_rule_with_the_required_fields_and_claims_nothing_unverified` |
| SRC 002 | Every reading traces to rules in the register with conditions checked (0) | As expected | Pass | `tests/test_sources.py::test_SRC_002_every_reading_traces_to_rules_in_the_register_with_conditions_checked[0]` |
| SRC 002 | Every reading traces to rules in the register with conditions checked (1) | As expected | Pass | `tests/test_sources.py::test_SRC_002_every_reading_traces_to_rules_in_the_register_with_conditions_checked[1]` |
| SRC 002 | Every reading traces to rules in the register with conditions checked (2) | As expected | Pass | `tests/test_sources.py::test_SRC_002_every_reading_traces_to_rules_in_the_register_with_conditions_checked[2]` |
| SRC 003 | Different charts retrieve different evidence | As expected | Pass | `tests/test_sources.py::test_SRC_003_different_charts_retrieve_different_evidence` |
| SRC 004 | Life areas and ask jyotisha use the same library | As expected | Pass | `tests/test_sources.py::test_SRC_004_life_areas_and_ask_jyotisha_use_the_same_library` |
| SRC 005 | No answer cites a text a verse or sanskrit it did not retrieve | As expected | Pass | `tests/test_sources.py::test_SRC_005_no_answer_cites_a_text_a_verse_or_sanskrit_it_did_not_retrieve` |
| SRC 006 | An unmet rule is never presented as established | As expected | Pass | `tests/test_sources.py::test_SRC_006_an_unmet_rule_is_never_presented_as_established` |
| SRC 007 | Sources endpoint reports what is loaded and makes no classical claim | As expected | Pass | `tests/test_sources.py::test_SRC_007_sources_endpoint_reports_what_is_loaded_and_makes_no_classical_claim` |
| SRC 008 | Methodology page states what is used and what is only planned | As expected | Pass | `tests/test_sources.py::test_SRC_008_methodology_page_states_what_is_used_and_what_is_only_planned` |

### Positions against NASA JPL Horizons

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| HZN 001 | Positions agree with nasa jpl horizons (when0) | As expected | Pass | `tests/test_sources.py::test_HZN_001_positions_agree_with_nasa_jpl_horizons[when0]` |
| HZN 001 | Positions agree with nasa jpl horizons (when1) | As expected | Pass | `tests/test_sources.py::test_HZN_001_positions_agree_with_nasa_jpl_horizons[when1]` |
| HZN 001 | Positions agree with nasa jpl horizons (when2) | As expected | Pass | `tests/test_sources.py::test_HZN_001_positions_agree_with_nasa_jpl_horizons[when2]` |

### One interpretation across every feature

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| INT 001 | One interpretation object with a version and every part (0) | As expected | Pass | `tests/test_interpret.py::test_INT_001_one_interpretation_object_with_a_version_and_every_part[0]` |
| INT 001 | One interpretation object with a version and every part (1) | As expected | Pass | `tests/test_interpret.py::test_INT_001_one_interpretation_object_with_a_version_and_every_part[1]` |
| INT 001 | One interpretation object with a version and every part (2) | As expected | Pass | `tests/test_interpret.py::test_INT_001_one_interpretation_object_with_a_version_and_every_part[2]` |
| INT 001 | One interpretation object with a version and every part (3) | As expected | Pass | `tests/test_interpret.py::test_INT_001_one_interpretation_object_with_a_version_and_every_part[3]` |
| INT 001 | One interpretation object with a version and every part (4) | As expected | Pass | `tests/test_interpret.py::test_INT_001_one_interpretation_object_with_a_version_and_every_part[4]` |
| INT 002 | Every established yoga is explained for this chart from real placements (0) | As expected | Pass | `tests/test_interpret.py::test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements[0]` |
| INT 002 | Every established yoga is explained for this chart from real placements (1) | As expected | Pass | `tests/test_interpret.py::test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements[1]` |
| INT 002 | Every established yoga is explained for this chart from real placements (2) | As expected | Pass | `tests/test_interpret.py::test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements[2]` |
| INT 002 | Every established yoga is explained for this chart from real placements (3) | As expected | Pass | `tests/test_interpret.py::test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements[3]` |
| INT 002 | Every established yoga is explained for this chart from real placements (4) | As expected | Pass | `tests/test_interpret.py::test_INT_002_every_established_yoga_is_explained_for_this_chart_from_real_placements[4]` |
| INT 003 | The same yoga reads differently in different charts | As expected | Pass | `tests/test_interpret.py::test_INT_003_the_same_yoga_reads_differently_in_different_charts` |
| INT 004 | Strength follows the condition of the planets and never the name alone | As expected | Pass | `tests/test_interpret.py::test_INT_004_strength_follows_the_condition_of_the_planets_and_never_the_name_alone` |
| INT 005 | The synthesis treats a shared planet as one strength | As expected | Pass | `tests/test_interpret.py::test_INT_005_the_synthesis_treats_a_shared_planet_as_one_strength` |
| INT 006 | Partly formed and unevaluated yogas say what is missing (0) | As expected | Pass | `tests/test_interpret.py::test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing[0]` |
| INT 006 | Partly formed and unevaluated yogas say what is missing (1) | As expected | Pass | `tests/test_interpret.py::test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing[1]` |
| INT 006 | Partly formed and unevaluated yogas say what is missing (2) | As expected | Pass | `tests/test_interpret.py::test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing[2]` |
| INT 006 | Partly formed and unevaluated yogas say what is missing (3) | As expected | Pass | `tests/test_interpret.py::test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing[3]` |
| INT 006 | Partly formed and unevaluated yogas say what is missing (4) | As expected | Pass | `tests/test_interpret.py::test_INT_006_partly_formed_and_unevaluated_yogas_say_what_is_missing[4]` |
| INT 007 | Life areas answer their own question (0) | As expected | Pass | `tests/test_interpret.py::test_INT_007_life_areas_answer_their_own_question[0]` |
| INT 007 | Life areas answer their own question (1) | As expected | Pass | `tests/test_interpret.py::test_INT_007_life_areas_answer_their_own_question[1]` |
| INT 007 | Life areas answer their own question (2) | As expected | Pass | `tests/test_interpret.py::test_INT_007_life_areas_answer_their_own_question[2]` |
| INT 008 | Different charts give different readings of the same area | As expected | Pass | `tests/test_interpret.py::test_INT_008_different_charts_give_different_readings_of_the_same_area` |
| INT 009 | Website ask and both reports say the same thing (0) | As expected | Pass | `tests/test_interpret.py::test_INT_009_website_ask_and_both_reports_say_the_same_thing[0]` |
| INT 009 | Website ask and both reports say the same thing (1) | As expected | Pass | `tests/test_interpret.py::test_INT_009_website_ask_and_both_reports_say_the_same_thing[1]` |
| INT 009 | Website ask and both reports say the same thing (2) | As expected | Pass | `tests/test_interpret.py::test_INT_009_website_ask_and_both_reports_say_the_same_thing[2]` |
| INT 010 | Warnings are said once and not under every reading (0) | As expected | Pass | `tests/test_interpret.py::test_INT_010_warnings_are_said_once_and_not_under_every_reading[0]` |
| INT 010 | Warnings are said once and not under every reading (1) | As expected | Pass | `tests/test_interpret.py::test_INT_010_warnings_are_said_once_and_not_under_every_reading[1]` |
| INT 010 | Warnings are said once and not under every reading (2) | As expected | Pass | `tests/test_interpret.py::test_INT_010_warnings_are_said_once_and_not_under_every_reading[2]` |
| INT 011 | A follow up keeps the subject already under discussion | As expected | Pass | `tests/test_interpret.py::test_INT_011_a_follow_up_keeps_the_subject_already_under_discussion` |
| INT 012 | The three ways of explaining agree | As expected | Pass | `tests/test_interpret.py::test_INT_012_the_three_ways_of_explaining_agree` |
| INT 013 | Same chart same interpretation and plain careful wording | As expected | Pass | `tests/test_interpret.py::test_INT_013_same_chart_same_interpretation_and_plain_careful_wording` |
| INT 014 | Overview shows the synthesis and leads to the yoga readings (desktop) | As expected | Pass | `tests/test_interpret.py::test_INT_014_overview_shows_the_synthesis_and_leads_to_the_yoga_readings[desktop]` |
| INT 014 | Overview shows the synthesis and leads to the yoga readings (w390) | As expected | Pass | `tests/test_interpret.py::test_INT_014_overview_shows_the_synthesis_and_leads_to_the_yoga_readings[w390]` |

### Personal reading, age and density

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| PER 001 | The default reading gives meaning and not placements | As expected | Pass | `tests/test_interpret.py::test_PER_001_the_default_reading_gives_meaning_and_not_placements` |
| PER 002 | The reading is shaped by age from the first sentence | As expected | Pass | `tests/test_interpret.py::test_PER_002_the_reading_is_shaped_by_age_from_the_first_sentence` |
| PER 003 | Every lordship a yoga reading states is the charts own | As expected | Pass | `tests/test_interpret.py::test_PER_003_every_lordship_a_yoga_reading_states_is_the_charts_own` |
| PER 004 | Different people get different readings and nothing is said twice | As expected | Pass | `tests/test_interpret.py::test_PER_004_different_people_get_different_readings_and_nothing_is_said_twice` |
| PER 005 | A new engine version is never served from an old copy | As expected | Pass | `tests/test_interpret.py::test_PER_005_a_new_engine_version_is_never_served_from_an_old_copy` |
| PER 006 | A missing divisional chart gives no claim from it | As expected | Pass | `tests/test_interpret.py::test_PER_006_a_missing_divisional_chart_gives_no_claim_from_it` |
| PER 007 | The essential report is mostly personal reading | As expected | Pass | `tests/test_interpret.py::test_PER_007_the_essential_report_is_mostly_personal_reading` |
| PER 008 | Overall nature rests on patterns that several factors agree on | As expected | Pass | `tests/test_interpret.py::test_PER_008_overall_nature_rests_on_patterns_that_several_factors_agree_on` |
| PER 009 | A period is tied to an area only through its houses and abstract lines are gone | As expected | Pass | `tests/test_interpret.py::test_PER_009_a_period_is_tied_to_an_area_only_through_its_houses_and_abstract_lines_are_gone` |

### Life area status. Overall indication and current period influence

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| NOW 001 | Current influence needs a direct link and never marks everything | As expected | Pass | `tests/test_interpret.py::test_NOW_001_current_influence_needs_a_direct_link_and_never_marks_everything` |
| NOW 002 | Overall indication and current influence are separate and agree everywhere | As expected | Pass | `tests/test_interpret.py::test_NOW_002_overall_indication_and_current_influence_are_separate_and_agree_everywhere` |
| NOW 003 | Cards show two separate labels and the detail agrees (desktop) | As expected | Pass | `tests/test_interpret.py::test_NOW_003_cards_show_two_separate_labels_and_the_detail_agrees[desktop]` |
| NOW 003 | Cards show two separate labels and the detail agrees (w390) | As expected | Pass | `tests/test_interpret.py::test_NOW_003_cards_show_two_separate_labels_and_the_detail_agrees[w390]` |

### Memory. The service stays inside a small instance

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| MEM 001 | The compact place list is the same data as the package it was built from | As expected | Pass | `tests/test_memory.py::test_MEM_001_the_compact_place_list_is_the_same_data_as_the_package_it_was_built_from` |
| MEM 002 | One worker and a few requests at a time are stated outright | As expected | Pass | `tests/test_memory.py::test_MEM_002_one_worker_and_a_few_requests_at_a_time_are_stated_outright` |
| MEM 003 | Reports are built a few at a time and a full queue says busy | As expected | Pass | `tests/test_memory.py::test_MEM_003_reports_are_built_a_few_at_a_time_and_a_full_queue_says_busy` |
| MEM 004 | Memory log lines are structured and carry no personal detail | As expected | Pass | `tests/test_memory.py::test_MEM_004_memory_log_lines_are_structured_and_carry_no_personal_detail` |
| MEM 005 | A real server process stays far below the limit of the free instance | As expected | Pass | `tests/test_memory.py::test_MEM_005_a_real_server_process_stays_far_below_the_limit_of_the_free_instance` |

### Home page questions and deleting birth details

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| FAQ 001 | Home page questions are collapsed compact and in place (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_001_home_page_questions_are_collapsed_compact_and_in_place[desktop]` |
| FAQ 001 | Home page questions are collapsed compact and in place (tablet) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_001_home_page_questions_are_collapsed_compact_and_in_place[tablet]` |
| FAQ 001 | Home page questions are collapsed compact and in place (w320) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_001_home_page_questions_are_collapsed_compact_and_in_place[w320]` |
| FAQ 001 | Home page questions are collapsed compact and in place (w390) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_001_home_page_questions_are_collapsed_compact_and_in_place[w390]` |
| FAQ 002 | Deleting from settings is confirmed explained and complete | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_002_deleting_from_settings_is_confirmed_explained_and_complete` |
| FAQ 003 | Saved details can be deleted from the home page when the chart cannot open | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_003_saved_details_can_be_deleted_from_the_home_page_when_the_chart_cannot_open` |
| FAQ 004 | Deleting in one tab clears every other open tab | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_004_deleting_in_one_tab_clears_every_other_open_tab` |
| FAQ 005 | Details saved with an unsure time reopen after a reload | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_005_details_saved_with_an_unsure_time_reopen_after_a_reload` |
| FAQ 006 | The whole section opens and closes by click and keyboard (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_006_the_whole_section_opens_and_closes_by_click_and_keyboard[desktop]` |
| FAQ 006 | The whole section opens and closes by click and keyboard (w390) | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_006_the_whole_section_opens_and_closes_by_click_and_keyboard[w390]` |
| FAQ 007 | An open section stays open when the page redraws and stills under reduced motion | As expected | Pass | `tests/test_regression_browser.py::test_FAQ_007_an_open_section_stays_open_when_the_page_redraws_and_stills_under_reduced_motion` |

### Life areas. Three part reading and weighed label

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| LIFE 001 | Each area has three parts built from this chart (career-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[career-0]` |
| LIFE 001 | Each area has three parts built from this chart (career-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[career-1]` |
| LIFE 001 | Each area has three parts built from this chart (career-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[career-2]` |
| LIFE 001 | Each area has three parts built from this chart (children-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[children-0]` |
| LIFE 001 | Each area has three parts built from this chart (children-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[children-1]` |
| LIFE 001 | Each area has three parts built from this chart (children-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[children-2]` |
| LIFE 001 | Each area has three parts built from this chart (courage-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[courage-0]` |
| LIFE 001 | Each area has three parts built from this chart (courage-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[courage-1]` |
| LIFE 001 | Each area has three parts built from this chart (courage-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[courage-2]` |
| LIFE 001 | Each area has three parts built from this chart (education-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[education-0]` |
| LIFE 001 | Each area has three parts built from this chart (education-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[education-1]` |
| LIFE 001 | Each area has three parts built from this chart (education-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[education-2]` |
| LIFE 001 | Each area has three parts built from this chart (foreign-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[foreign-0]` |
| LIFE 001 | Each area has three parts built from this chart (foreign-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[foreign-1]` |
| LIFE 001 | Each area has three parts built from this chart (foreign-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[foreign-2]` |
| LIFE 001 | Each area has three parts built from this chart (fortune-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[fortune-0]` |
| LIFE 001 | Each area has three parts built from this chart (fortune-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[fortune-1]` |
| LIFE 001 | Each area has three parts built from this chart (fortune-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[fortune-2]` |
| LIFE 001 | Each area has three parts built from this chart (friends-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[friends-0]` |
| LIFE 001 | Each area has three parts built from this chart (friends-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[friends-1]` |
| LIFE 001 | Each area has three parts built from this chart (friends-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[friends-2]` |
| LIFE 001 | Each area has three parts built from this chart (health-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[health-0]` |
| LIFE 001 | Each area has three parts built from this chart (health-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[health-1]` |
| LIFE 001 | Each area has three parts built from this chart (health-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[health-2]` |
| LIFE 001 | Each area has three parts built from this chart (home-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[home-0]` |
| LIFE 001 | Each area has three parts built from this chart (home-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[home-1]` |
| LIFE 001 | Each area has three parts built from this chart (home-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[home-2]` |
| LIFE 001 | Each area has three parts built from this chart (love-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[love-0]` |
| LIFE 001 | Each area has three parts built from this chart (love-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[love-1]` |
| LIFE 001 | Each area has three parts built from this chart (love-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[love-2]` |
| LIFE 001 | Each area has three parts built from this chart (marriage-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[marriage-0]` |
| LIFE 001 | Each area has three parts built from this chart (marriage-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[marriage-1]` |
| LIFE 001 | Each area has three parts built from this chart (marriage-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[marriage-2]` |
| LIFE 001 | Each area has three parts built from this chart (obstacles-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[obstacles-0]` |
| LIFE 001 | Each area has three parts built from this chart (obstacles-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[obstacles-1]` |
| LIFE 001 | Each area has three parts built from this chart (obstacles-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[obstacles-2]` |
| LIFE 001 | Each area has three parts built from this chart (parents-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[parents-0]` |
| LIFE 001 | Each area has three parts built from this chart (parents-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[parents-1]` |
| LIFE 001 | Each area has three parts built from this chart (parents-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[parents-2]` |
| LIFE 001 | Each area has three parts built from this chart (spirituality-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[spirituality-0]` |
| LIFE 001 | Each area has three parts built from this chart (spirituality-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[spirituality-1]` |
| LIFE 001 | Each area has three parts built from this chart (spirituality-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[spirituality-2]` |
| LIFE 001 | Each area has three parts built from this chart (wealth-0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[wealth-0]` |
| LIFE 001 | Each area has three parts built from this chart (wealth-1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[wealth-1]` |
| LIFE 001 | Each area has three parts built from this chart (wealth-2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_001_each_area_has_three_parts_built_from_this_chart[wealth-2]` |
| LIFE 002 | Areas that share planets still read differently (0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_002_areas_that_share_planets_still_read_differently[0]` |
| LIFE 002 | Areas that share planets still read differently (1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_002_areas_that_share_planets_still_read_differently[1]` |
| LIFE 002 | Areas that share planets still read differently (2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_002_areas_that_share_planets_still_read_differently[2]` |
| LIFE 003 | The label is weighed and cautious | As expected | Pass | `tests/test_life_areas.py::test_LIFE_003_the_label_is_weighed_and_cautious` |
| LIFE 004 | Website and reports say the same thing (0) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_004_website_and_reports_say_the_same_thing[0]` |
| LIFE 004 | Website and reports say the same thing (1) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_004_website_and_reports_say_the_same_thing[1]` |
| LIFE 004 | Website and reports say the same thing (2) | As expected | Pass | `tests/test_life_areas.py::test_LIFE_004_website_and_reports_say_the_same_thing[2]` |

### Writing quality across answers

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| WRITE 001 | Distant phrasing is gone from answers and methodology stays | As expected | Pass | `tests/test_life_areas.py::test_WRITE_001_distant_phrasing_is_gone_from_answers_and_methodology_stays` |

### Place data, region names and time zones

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| GEO 001 | Labels read city region country (austin-Austin, Texas, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[austin-Austin, Texas, United States]` |
| GEO 001 | Labels read city region country (bengaluru-Bengaluru, Karnataka, India) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[bengaluru-Bengaluru, Karnataka, India]` |
| GEO 001 | Labels read city region country (cambridge, england-Cambridge, England, United Kingdom) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[cambridge, england-Cambridge, England, United Kingdom]` |
| GEO 001 | Labels read city region country (chikkaballapura-Chikkaballapura, Karnataka, India) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[chikkaballapura-Chikkaballapura, Karnataka, India]` |
| GEO 001 | Labels read city region country (fremont california-Fremont, California, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[fremont california-Fremont, California, United States]` |
| GEO 001 | Labels read city region country (fremont, ca-Fremont, California, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[fremont, ca-Fremont, California, United States]` |
| GEO 001 | Labels read city region country (fremont, california-Fremont, California, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[fremont, california-Fremont, California, United States]` |
| GEO 001 | Labels read city region country (fremont, ohio-Fremont, Ohio, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[fremont, ohio-Fremont, Ohio, United States]` |
| GEO 001 | Labels read city region country (london, canada-London, Ontario, Canada) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[london, canada-London, Ontario, Canada]` |
| GEO 001 | Labels read city region country (london-London, England, United Kingdom) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[london-London, England, United Kingdom]` |
| GEO 001 | Labels read city region country (mississauga-Mississauga, Ontario, Canada) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[mississauga-Mississauga, Ontario, Canada]` |
| GEO 001 | Labels read city region country (new york-New York City, New York, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[new york-New York City, New York, United States]` |
| GEO 001 | Labels read city region country (paris texas-Paris, Texas, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[paris texas-Paris, Texas, United States]` |
| GEO 001 | Labels read city region country (singapore-Singapore) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[singapore-Singapore]` |
| GEO 001 | Labels read city region country (springfield, illinois-Springfield, Illinois, United States) | As expected | Pass | `tests/test_places.py::test_GEO_001_labels_read_city_region_country[springfield, illinois-Springfield, Illinois, United States]` |
| GEO 002 | A qualifier only reorders and never removes or invents | As expected | Pass | `tests/test_places.py::test_GEO_002_a_qualifier_only_reorders_and_never_removes_or_invents` |
| GEO 003 | The label changes nothing that is calculated | As expected | Pass | `tests/test_places.py::test_GEO_003_the_label_changes_nothing_that_is_calculated` |
| GEO 004 | Region names are data and missing ones stay missing | As expected | Pass | `tests/test_places.py::test_GEO_004_region_names_are_data_and_missing_ones_stay_missing` |
| GEO 005 | Fremont time zone follows the date (1975-06-15--07:00-PDT) | As expected | Pass | `tests/test_places.py::test_GEO_005_fremont_time_zone_follows_the_date[1975-06-15--07:00-PDT]` |
| GEO 005 | Fremont time zone follows the date (1990-01-15--08:00-PST) | As expected | Pass | `tests/test_places.py::test_GEO_005_fremont_time_zone_follows_the_date[1990-01-15--08:00-PST]` |
| GEO 005 | Fremont time zone follows the date (1990-07-01--07:00-PDT) | As expected | Pass | `tests/test_places.py::test_GEO_005_fremont_time_zone_follows_the_date[1990-07-01--07:00-PDT]` |
| GEO 006 | A place data failure is a stated 503 with no internals | As expected | Pass | `tests/test_places.py::test_GEO_006_a_place_data_failure_is_a_stated_503_with_no_internals` |

### Astronomical validation, Chennai fixture

| Test ID | Description and expected result | Actual result | Status | Evidence |
|---|---|---|---|---|
| AST 001 | Julian day agrees to within the ut1 correction | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_001_julian_day_agrees_to_within_the_ut1_correction` |
| AST 002 | Lahiri ayanamsha agrees with the definition carried by precession | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_002_lahiri_ayanamsha_agrees_with_the_definition_carried_by_precession` |
| AST 003 | Sun and planets agree with vsop87 to one arcsecond | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_003_sun_and_planets_agree_with_vsop87_to_one_arcsecond` |
| AST 004 | Moon agrees within the accuracy of the meeus lunar theory | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_004_moon_agrees_within_the_accuracy_of_the_meeus_lunar_theory` |
| AST 005 | Mean node agrees with the meeus polynomial | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_005_mean_node_agrees_with_the_meeus_polynomial` |
| AST 006 | Ascendant agrees with sidereal time and obliquity | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_006_ascendant_agrees_with_sidereal_time_and_obliquity` |
| AST 007 | Rashi nakshatra pada and lord agree for every point | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_007_rashi_nakshatra_pada_and_lord_agree_for_every_point` |
| AST 008 | Retrograde status agrees with a finite difference of position | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_008_retrograde_status_agrees_with_a_finite_difference_of_position` |
| AST 009 | Vimshottari sequence balance and current periods agree | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_009_vimshottari_sequence_balance_and_current_periods_agree` |
| AST 010 | Pyjhora agrees once conventions are aligned | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_010_pyjhora_agrees_once_conventions_are_aligned` |

## 4. Blocked checks

None of these is counted as passed.

| ID | Check | Why it was not run |
|---|---|---|
| B 01 | Open the PDFs on a physical iPhone and Android phone | Not run. No physical device. Downloads were verified in Chrome with phone viewports and touch emulation |
| B 02 | Full journey in Safari and Firefox | Not run. Browsers not installed |
| B 03 | Verify the deployed site after this change | Not run. The change is not deployed until it is pushed to main |
| B 08 | See the usage events arrive in the real GoatCounter dashboard | Not run. The dashboard belongs to the owner. Events were verified against a recorder in the browser tests GA 001 and GA 002 |
| B 09 | Regression fixture for the owner's own birth chart | Not added. The repository is public and the owner asked that no personal birth data be published. The comparison was run privately |
| B 04 | Compare against the supplied reference image of a Janma Rashi Kundali | Not run. The image did not arrive with the brief, so the layout follows the written description |
| B 05 | Compare the fixture with Jagannatha Hora | Not run. Windows desktop program not available |
| B 06 | Review of the interpretive rules by a practicing astrologer | Not run. No reviewer has been engaged |
| B 10 | Check each rule against Brihat Parashara Hora Shastra, Brihat Jataka, Phaladeepika, Saravali, Jataka Parijata and Uttara Kalamrita | Not run. No edition of these texts was consulted. Every rule is therefore recorded as commonly taught and unverified |
| B 07 | Hand entered reference charts | Skipped by pytest. `tests/golden/reference_charts.csv` holds no charts |
