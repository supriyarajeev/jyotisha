# End to end test report

Generated 09 December 2026, 21.20 UTC from a real run of the complete suite on the branch `audit-improvements`. Every status below is read from the pytest result file by `backend/tools/make_test_report.py`. Nothing is marked passed by hand.

## 1. Summary

| Measure | Count |
|---|---|
| Automated tests collected | 809 |
| Passed | 808 |
| Failed | 0 |
| Blocked, automated but skipped | 1 |
| Blocked, could not be run at all | 5 |
| Total blocked | 6 |
| Run time | 72 seconds |

| Defects found in the audit | Count | Open after fixes |
|---|---|---|
| Critical | 0 | 0 |
| High | 2 | 0 |
| Medium | 10 | 0 |
| Low | 9 | 0 |

Defects are listed in `REGRESSION_AUDIT.md` section 2. Interface issues U 01 to U 17 are in `UX_AUDIT.md`. Open items K 01 to K 15 are in `KNOWN_ISSUES.md`.

Before the audit the suite stood at 686 passed and 1 skipped.

## 2. Result by suite

| Suite | What it proves | Tests | Passed | Failed | Blocked |
|---|---|---|---|---|---|
| `test_zodiac_boundaries.py` | Every Nakshatra, Pada and Rashi boundary, tested just before, exactly at and just after. Exact arithmetic | 261 | 261 | 0 | 0 |
| `test_time_resolution.py` | Time zones, historical offsets, the skipped hour and the repeated hour at clock changes, local mean time | 12 | 12 | 0 | 0 |
| `test_astronomy_independent.py` | Positions against PyMeeus, published equinoxes and lunations, ascendant from first principles, ayanamsha | 102 | 102 | 0 | 0 |
| `test_birth_identity.py` | Complete record, repeatability, settings, boundary warnings. Holds the 1 skipped reference chart test | 10 | 9 | 0 | 1 |
| `test_dasha.py` | All 27 birth stars at start, middle and end. No gaps or overlaps at three levels. Year length. Current period | 120 | 120 | 0 | 0 |
| `test_vargas.py` | 13 divisional charts. Hand worked cases and every part boundary | 70 | 70 | 0 | 0 |
| `test_analysis_rules.py` | Dignity table, lordship, aspects, combustion, exchange, and each yoga's conditions | 47 | 47 | 0 | 0 |
| `test_consult.py` | Question routing, refusals, plain answers, tables, timing windows, and a verifier over random charts | 47 | 47 | 0 | 0 |
| `test_reference_pyjhora.py` | Longitudes, 13 divisional charts and Dasha against PyJHora | 4 | 4 | 0 | 0 |
| `test_web_interface.py` | Static files, type ahead search, and the full flow in a browser on desktop and phone with every value checked against the API | 6 | 6 | 0 | 0 |
| `test_privacy.py` | No third party requests, browser storage, nothing written to disk, tracked files, deployment guards, visit counter | 8 | 8 | 0 | 0 |
| `test_regression_api.py` | This audit. Listed test by test below | 91 | 91 | 0 | 0 |
| `test_regression_browser.py` | This audit. Listed test by test below | 21 | 21 | 0 | 0 |
| `test_fixture_chennai.py` | This audit. Listed test by test below | 10 | 10 | 0 | 0 |
| Total | | 809 | 808 | 0 | 1 |

## 3. Coverage of the requested checks

| Requested area | Where it is tested |
|---|---|
| Birth details. Valid, missing, invalid, future, too old, bad place, same named cities, outside India, historical zone, clock change, midnight, zone border | REG 001 to 020, E2E 003 to 006, `test_time_resolution.py` |
| Birth identity. Rashi, Nakshatra, Pada, lord, Lagna, confirm, reject, edit and recalculate | REG 021, 025, 026, AST 007, E2E 007, `test_birth_identity.py`, `test_web_interface.py` |
| Kundli. Fixed layout, nine grahas once each, sign and house, retrograde, combustion, degree format, table agrees with chart, phone readability | REG 021 to 024, E2E 009, 010, `test_web_interface.py` |
| Dasha. Three levels, current and future period, continuity, balance, boundaries, date moves with today | REG 030 to 033, E2E 019, AST 009, `test_dasha.py` |
| Interpretation. All life areas, traceable factors, no unsupported conclusion, yoga conditions, Dasha shown, contradictions visible, no invented citation, honest gaps | REG 034 to 043, 049 to 051, `test_consult.py`, `test_analysis_rules.py` |
| Ask My Astrologer. Empty, valid, follow up, every depth, planet, Dasha, yoga, contradictory evidence, unsupported, errors, continuity | REG 044 to 051, 061, E2E 011, 012 |
| Settings and privacy. Ayanamsha, nodes, persistence, privacy page, logs, keys, outside transmission | REG 028, 029, 053, 060, E2E 008, 017, 018, `test_privacy.py` |
| Independent astronomy for the Chennai fixture | AST 001 to 010, `docs/ASTRONOMICAL_VALIDATION.md` |
| Boundaries. Nakshatra, Pada, sign, Lagna change, midnight, leap day, historical zones, United States clock changes, divisional chart edges, Dasha edges, early and late life | `test_zodiac_boundaries.py` (261), `test_vargas.py` (70), `test_dasha.py` (120), REG 013 to 017, 027, 032, 033 |
| All 13 divisional charts | `test_vargas.py`, `test_reference_pyjhora.py`. All 13 are implemented and tested |
| Performance and security. Load, repeated generation, invalid requests, rate limit, recovery, concurrency, responsiveness, console errors, failed requests | REG 053 to 060, 062 to 064, E2E 001, 009, 013 to 016 |

## 4. Audit tests, one by one

Expected result for every row is the behaviour stated in the description. Actual result is "As expected" when the assertions held, or the failure message otherwise.

### API regression

Input for this group. HTTP request to the application. Invented birth, 15 January 1990, 06.30, Bengaluru, varied as the description states.

| Test ID | Description and expected result | Actual result | Status | Evidence | Defect reference |
|---|---|---|---|---|---|
| REG 001 | Valid birth returns a complete chart | As expected | Pass | `tests/test_regression_api.py::test_REG_001_valid_birth_returns_a_complete_chart` |  |
| REG 002 | Missing required field is rejected (birth_date) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[birth_date]` |  |
| REG 002 | Missing required field is rejected (birth_time) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[birth_time]` |  |
| REG 002 | Missing required field is rejected (latitude) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[latitude]` |  |
| REG 002 | Missing required field is rejected (longitude) | As expected | Pass | `tests/test_regression_api.py::test_REG_002_missing_required_field_is_rejected[longitude]` |  |
| REG 003 | Invalid date is rejected () | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[]` |  |
| REG 003 | Invalid date is rejected (1900-02-29) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1900-02-29]` |  |
| REG 003 | Invalid date is rejected (1990-02-30) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1990-02-30]` |  |
| REG 003 | Invalid date is rejected (1990-13-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[1990-13-01]` |  |
| REG 003 | Invalid date is rejected (not a date) | As expected | Pass | `tests/test_regression_api.py::test_REG_003_invalid_date_is_rejected[not a date]` |  |
| REG 004 | Future date is rejected with a clear message | As expected | Pass | `tests/test_regression_api.py::test_REG_004_future_date_is_rejected_with_a_clear_message` | D 01 |
| REG 005 | A time later today is rejected but earlier today is accepted | As expected | Pass | `tests/test_regression_api.py::test_REG_005_a_time_later_today_is_rejected_but_earlier_today_is_accepted` | D 01 |
| REG 006 | Date outside the supported range is rejected cleanly (0800-06-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[0800-06-01]` | D 03, D 04 |
| REG 006 | Date outside the supported range is rejected cleanly (1200-01-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[1200-01-01]` | D 03, D 04 |
| REG 006 | Date outside the supported range is rejected cleanly (1200-12-31) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[1200-12-31]` | D 03, D 04 |
| REG 006 | Date outside the supported range is rejected cleanly (2400-01-01) | As expected | Pass | `tests/test_regression_api.py::test_REG_006_date_outside_the_supported_range_is_rejected_cleanly[2400-01-01]` | D 03, D 04 |
| REG 007 | Old but supported date works and warns | As expected | Pass | `tests/test_regression_api.py::test_REG_007_old_but_supported_date_works_and_warns` | D 04 |
| REG 008 | Invalid time is rejected () | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[]` |  |
| REG 008 | Invalid time is rejected (12:60:00) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[12:60:00]` |  |
| REG 008 | Invalid time is rejected (25:00:00) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[25:00:00]` |  |
| REG 008 | Invalid time is rejected (noon) | As expected | Pass | `tests/test_regression_api.py::test_REG_008_invalid_time_is_rejected[noon]` |  |
| REG 009 | Coordinates out of range are rejected (-91-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[-91-77]` |  |
| REG 009 | Coordinates out of range are rejected (12--181) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[12--181]` |  |
| REG 009 | Coordinates out of range are rejected (12-200) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[12-200]` |  |
| REG 009 | Coordinates out of range are rejected (90-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[90-77]` |  |
| REG 009 | Coordinates out of range are rejected (95-77) | As expected | Pass | `tests/test_regression_api.py::test_REG_009_coordinates_out_of_range_are_rejected[95-77]` |  |
| REG 010 | Unknown place returns no candidates and never guesses | As expected | Pass | `tests/test_regression_api.py::test_REG_010_unknown_place_returns_no_candidates_and_never_guesses` |  |
| REG 011 | Ambiguous city returns several candidates for the user to choose | As expected | Pass | `tests/test_regression_api.py::test_REG_011_ambiguous_city_returns_several_candidates_for_the_user_to_choose` |  |
| REG 012 | Locations outside india resolve with their own time zone (London-GB-Europe/London) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[London-GB-Europe/London]` |  |
| REG 012 | Locations outside india resolve with their own time zone (Nairobi-KE-Africa/Nairobi) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Nairobi-KE-Africa/Nairobi]` |  |
| REG 012 | Locations outside india resolve with their own time zone (Sydney-AU-Australia/Sydney) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Sydney-AU-Australia/Sydney]` |  |
| REG 012 | Locations outside india resolve with their own time zone (Tokyo-JP-Asia/Tokyo) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Tokyo-JP-Asia/Tokyo]` |  |
| REG 012 | Locations outside india resolve with their own time zone (Toronto-CA-America/Toronto) | As expected | Pass | `tests/test_regression_api.py::test_REG_012_locations_outside_india_resolve_with_their_own_time_zone[Toronto-CA-America/Toronto]` |  |
| REG 013 | Historical time zone offset is used | As expected | Pass | `tests/test_regression_api.py::test_REG_013_historical_time_zone_offset_is_used` |  |
| REG 014 | Us spring forward gap is rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_014_us_spring_forward_gap_is_rejected` |  |
| REG 015 | Us fall back hour asks which one and each choice differs | As expected | Pass | `tests/test_regression_api.py::test_REG_015_us_fall_back_hour_asks_which_one_and_each_choice_differs` |  |
| REG 016 | One second either side of midnight is continuous | As expected | Pass | `tests/test_regression_api.py::test_REG_016_one_second_either_side_of_midnight_is_continuous` |  |
| REG 017 | Leap day is accepted | As expected | Pass | `tests/test_regression_api.py::test_REG_017_leap_day_is_accepted` |  |
| REG 018 | Coordinates on two sides of a time zone border use different zones | As expected | Pass | `tests/test_regression_api.py::test_REG_018_coordinates_on_two_sides_of_a_time_zone_border_use_different_zones` |  |
| REG 019 | Open ocean coordinates use a longitude zone and say so | As expected | Pass | `tests/test_regression_api.py::test_REG_019_open_ocean_coordinates_use_a_longitude_zone_and_say_so` | D 16 |
| REG 020 | Place name is length limited and markup is harmless | As expected | Pass | `tests/test_regression_api.py::test_REG_020_place_name_is_length_limited_and_markup_is_harmless` | D 13 |
| REG 021 | All nine grahas appear exactly once and chart agrees with table | As expected | Pass | `tests/test_regression_api.py::test_REG_021_all_nine_grahas_appear_exactly_once_and_chart_agrees_with_table` |  |
| REG 022 | Nodes are opposite and luminaries are never retrograde | As expected | Pass | `tests/test_regression_api.py::test_REG_022_nodes_are_opposite_and_luminaries_are_never_retrograde` |  |
| REG 023 | Combustion flag matches the separation and orb | As expected | Pass | `tests/test_regression_api.py::test_REG_023_combustion_flag_matches_the_separation_and_orb` |  |
| REG 024 | Degree formatting is degrees minutes seconds within range | As expected | Pass | `tests/test_regression_api.py::test_REG_024_degree_formatting_is_degrees_minutes_seconds_within_range` |  |
| REG 025 | Nakshatra lord and pada follow from the longitude | As expected | Pass | `tests/test_regression_api.py::test_REG_025_nakshatra_lord_and_pada_follow_from_the_longitude` |  |
| REG 026 | Editing the birth time changes the lagna and keeps slow planets | As expected | Pass | `tests/test_regression_api.py::test_REG_026_editing_the_birth_time_changes_the_lagna_and_keeps_slow_planets` |  |
| REG 027 | Lagna sign change is located and consistent on both sides | As expected | Pass | `tests/test_regression_api.py::test_REG_027_lagna_sign_change_is_located_and_consistent_on_both_sides` |  |
| REG 028 | Ayanamsha setting shifts every point by the same amount | As expected | Pass | `tests/test_regression_api.py::test_REG_028_ayanamsha_setting_shifts_every_point_by_the_same_amount` |  |
| REG 029 | Node setting changes only the nodes | As expected | Pass | `tests/test_regression_api.py::test_REG_029_node_setting_changes_only_the_nodes` |  |
| REG 030 | Three dasha levels are complete continuous and total 120 years | As expected | Pass | `tests/test_regression_api.py::test_REG_030_three_dasha_levels_are_complete_continuous_and_total_120_years` |  |
| REG 031 | Birth balance matches the moon position | As expected | Pass | `tests/test_regression_api.py::test_REG_031_birth_balance_matches_the_moon_position` |  |
| REG 032 | Current period follows the date and boundaries are start inclusive | As expected | Pass | `tests/test_regression_api.py::test_REG_032_current_period_follows_the_date_and_boundaries_are_start_inclusive` |  |
| REG 033 | Very early and very late life are covered or reported honestly | As expected | Pass | `tests/test_regression_api.py::test_REG_033_very_early_and_very_late_life_are_covered_or_reported_honestly` |  |
| REG 034 | Hamsa needs dignity and a kendra and is not given for either alone | As expected | Pass | `tests/test_regression_api.py::test_REG_034_hamsa_needs_dignity_and_a_kendra_and_is_not_given_for_either_alone` |  |
| REG 035 | Budhaditya needs the same sign and states combustion | As expected | Pass | `tests/test_regression_api.py::test_REG_035_budhaditya_needs_the_same_sign_and_states_combustion` |  |
| REG 036 | Dhana needs two different wealth lords actually linked | As expected | Pass | `tests/test_regression_api.py::test_REG_036_dhana_needs_two_different_wealth_lords_actually_linked` |  |
| REG 037 | Viparita needs a dusthana lord in a dusthana and flags a lagna lord conflict | As expected | Pass | `tests/test_regression_api.py::test_REG_037_viparita_needs_a_dusthana_lord_in_a_dusthana_and_flags_a_lagna_lord_conflict` | D 09 |
| REG 038 | Parivartana needs a true exchange and is classified | As expected | Pass | `tests/test_regression_api.py::test_REG_038_parivartana_needs_a_true_exchange_and_is_classified` |  |
| REG 039 | Lagna lord strength rules never fire together | As expected | Pass | `tests/test_regression_api.py::test_REG_039_lagna_lord_strength_rules_never_fire_together` |  |
| REG 040 | Weakening factors are stated beside a yoga and never hidden | As expected | Pass | `tests/test_regression_api.py::test_REG_040_weakening_factors_are_stated_beside_a_yoga_and_never_hidden` | D 09 |
| REG 041 | Every fired rule exposes condition evidence and unverified status | As expected | Pass | `tests/test_regression_api.py::test_REG_041_every_fired_rule_exposes_condition_evidence_and_unverified_status` |  |
| REG 042 | No answer quotes a classical verse or names a text | As expected | Pass | `tests/test_regression_api.py::test_REG_042_no_answer_quotes_a_classical_verse_or_names_a_text` |  |
| REG 043 | All sixteen life areas answer with evidence for and against visible | As expected | Pass | `tests/test_regression_api.py::test_REG_043_all_sixteen_life_areas_answer_with_evidence_for_and_against_visible` |  |
| REG 044 | Empty and blank questions are rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_044_empty_and_blank_questions_are_rejected` | D 14 |
| REG 045 | Every explanation depth answers with the same rating (detailed) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[detailed]` |  |
| REG 045 | Every explanation depth answers with the same rating (expert) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[expert]` |  |
| REG 045 | Every explanation depth answers with the same rating (simple) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[simple]` |  |
| REG 045 | Every explanation depth answers with the same rating (teach) | As expected | Pass | `tests/test_regression_api.py::test_REG_045_every_explanation_depth_answers_with_the_same_rating[teach]` |  |
| REG 046 | Unknown depth is rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_046_unknown_depth_is_rejected` | D 15 |
| REG 047 | Planet dasha yoga and outlook questions route correctly (Do I have any yogas?-yogas) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[Do I have any yogas?-yogas]` |  |
| REG 047 | Planet dasha yoga and outlook questions route correctly (Tell me about Saturn-planet:Saturn) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[Tell me about Saturn-planet:Saturn]` |  |
| REG 047 | Planet dasha yoga and outlook questions route correctly (What does the next five years look like?-outlook) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[What does the next five years look like?-outlook]` |  |
| REG 047 | Planet dasha yoga and outlook questions route correctly (What is my current dasha?-dasha) | As expected | Pass | `tests/test_regression_api.py::test_REG_047_planet_dasha_yoga_and_outlook_questions_route_correctly[What is my current dasha?-dasha]` |  |
| REG 048 | Follow up questions keep the topic and give a different focused answer | As expected | Pass | `tests/test_regression_api.py::test_REG_048_follow_up_questions_keep_the_topic_and_give_a_different_focused_answer` | D 06 |
| REG 049 | A follow up with no earlier topic is not guessed | As expected | Pass | `tests/test_regression_api.py::test_REG_049_a_follow_up_with_no_earlier_topic_is_not_guessed` |  |
| REG 050 | Unsupported and refused questions say so | As expected | Pass | `tests/test_regression_api.py::test_REG_050_unsupported_and_refused_questions_say_so` |  |
| REG 051 | Yoga answer shows each condition beside the chart evidence | As expected | Pass | `tests/test_regression_api.py::test_REG_051_yoga_answer_shows_each_condition_beside_the_chart_evidence` | D 08 |
| REG 052 | Sample chart is real engine output for the invented birth | As expected | Pass | `tests/test_regression_api.py::test_REG_052_sample_chart_is_real_engine_output_for_the_invented_birth` |  |
| REG 053 | Security headers no caching and no cross origin access | As expected | Pass | `tests/test_regression_api.py::test_REG_053_security_headers_no_caching_and_no_cross_origin_access` |  |
| REG 054 | Errors never leak paths stack traces or library names | As expected | Pass | `tests/test_regression_api.py::test_REG_054_errors_never_leak_paths_stack_traces_or_library_names` | D 03 |
| REG 055 | Malformed and oversized requests are rejected | As expected | Pass | `tests/test_regression_api.py::test_REG_055_malformed_and_oversized_requests_are_rejected` |  |
| REG 056 | Rate limiter blocks a burst and recovers | As expected | Pass | `tests/test_regression_api.py::test_REG_056_rate_limiter_blocks_a_burst_and_recovers` |  |
| REG 057 | Concurrent requests give identical results | As expected | Pass | `tests/test_regression_api.py::test_REG_057_concurrent_requests_give_identical_results` |  |
| REG 058 | Concurrent different charts do not bleed into each other | As expected | Pass | `tests/test_regression_api.py::test_REG_058_concurrent_different_charts_do_not_bleed_into_each_other` |  |
| REG 059 | Repeated chart generation is stable | As expected | Pass | `tests/test_regression_api.py::test_REG_059_repeated_chart_generation_is_stable` |  |
| REG 060 | No birth detail is written to server logs | As expected | Pass | `tests/test_regression_api.py::test_REG_060_no_birth_detail_is_written_to_server_logs` |  |
| REG 061 | An unrelated question mid conversation does not repeat the last topic | As expected | Pass | `tests/test_regression_api.py::test_REG_061_an_unrelated_question_mid_conversation_does_not_repeat_the_last_topic` | D 07 |
| REG 062 | Shared transit scan matches a direct scan from the exact moment | As expected | Pass | `tests/test_regression_api.py::test_REG_062_shared_transit_scan_matches_a_direct_scan_from_the_exact_moment` | D 11 |
| REG 063 | Chart calculation stays fast | As expected | Pass | `tests/test_regression_api.py::test_REG_063_chart_calculation_stays_fast` | D 11 |
| REG 064 | Large responses are compressed and keep their security headers | As expected | Pass | `tests/test_regression_api.py::test_REG_064_large_responses_are_compressed_and_keep_their_security_headers` | D 20 |

### Browser end to end

Input for this group. Chrome driven by Playwright against a running server. Same invented birth. Screen size as stated.

| Test ID | Description and expected result | Actual result | Status | Evidence | Defect reference |
|---|---|---|---|---|---|
| E2E 001 | Landing page explains the product and shows a real sample chart | As expected | Pass | `tests/test_regression_browser.py::test_E2E_001_landing_page_explains_the_product_and_shows_a_real_sample_chart` | D 12 |
| E2E 002 | Footer credits the developer and has no source code link | As expected | Pass | `tests/test_regression_browser.py::test_E2E_002_footer_credits_the_developer_and_has_no_source_code_link` | U 14 |
| E2E 003 | Form names the missing detail and calculates nothing | As expected | Pass | `tests/test_regression_browser.py::test_E2E_003_form_names_the_missing_detail_and_calculates_nothing` |  |
| E2E 004 | Future and too old dates are stopped in the form | As expected | Pass | `tests/test_regression_browser.py::test_E2E_004_future_and_too_old_dates_are_stopped_in_the_form` | D 01, U 06 |
| E2E 005 | Unknown place says so and coordinates can be entered instead | As expected | Pass | `tests/test_regression_browser.py::test_E2E_005_unknown_place_says_so_and_coordinates_can_be_entered_instead` |  |
| E2E 006 | Ambiguous city lists choices with region and time zone | As expected | Pass | `tests/test_regression_browser.py::test_E2E_006_ambiguous_city_lists_choices_with_region_and_time_zone` |  |
| E2E 007 | Rejecting the identity returns to the form and an edit recalculates | As expected | Pass | `tests/test_regression_browser.py::test_E2E_007_rejecting_the_identity_returns_to_the_form_and_an_edit_recalculates` |  |
| E2E 008 | Settings change the chart and survive a reload | As expected | Pass | `tests/test_regression_browser.py::test_E2E_008_settings_change_the_chart_and_survive_a_reload` |  |
| E2E 009 | No screen scrolls sideways and chart text is never clipped (desktop) | As expected | Pass | `tests/test_regression_browser.py::test_E2E_009_no_screen_scrolls_sideways_and_chart_text_is_never_clipped[desktop]` | D 02, D 05, D 17 |
| E2E 009 | No screen scrolls sideways and chart text is never clipped (mobile) | As expected | Pass | `tests/test_regression_browser.py::test_E2E_009_no_screen_scrolls_sideways_and_chart_text_is_never_clipped[mobile]` | D 02, D 05, D 17 |
| E2E 009 | No screen scrolls sideways and chart text is never clipped (tablet) | As expected | Pass | `tests/test_regression_browser.py::test_E2E_009_no_screen_scrolls_sideways_and_chart_text_is_never_clipped[tablet]` | D 02, D 05, D 17 |
| E2E 010 | Kundli shows each point once in the sign the table gives | As expected | Pass | `tests/test_regression_browser.py::test_E2E_010_kundli_shows_each_point_once_in_the_sign_the_table_gives` |  |
| E2E 011 | Dashboard separates calculation from interpretation and shortcuts answer | As expected | Pass | `tests/test_regression_browser.py::test_E2E_011_dashboard_separates_calculation_from_interpretation_and_shortcuts_answer` | U 09, U 10 |
| E2E 012 | Empty question is ignored and follow ups give a different answer | As expected | Pass | `tests/test_regression_browser.py::test_E2E_012_empty_question_is_ignored_and_follow_ups_give_a_different_answer` | D 06, D 07, D 14 |
| E2E 013 | A dropped connection is retried without the user doing anything | As expected | Pass | `tests/test_regression_browser.py::test_E2E_013_a_dropped_connection_is_retried_without_the_user_doing_anything` | D 10 |
| E2E 014 | A slow engine shows a waiting notice that clears | As expected | Pass | `tests/test_regression_browser.py::test_E2E_014_a_slow_engine_shows_a_waiting_notice_that_clears` | D 10 |
| E2E 015 | A returning visitor sees a loading state then the chart | As expected | Pass | `tests/test_regression_browser.py::test_E2E_015_a_returning_visitor_sees_a_loading_state_then_the_chart` | D 10 |
| E2E 016 | A saved chart that cannot open explains why and offers a retry | As expected | Pass | `tests/test_regression_browser.py::test_E2E_016_a_saved_chart_that_cannot_open_explains_why_and_offers_a_retry` | D 10 |
| E2E 017 | Privacy page opens and deleting details clears the browser | As expected | Pass | `tests/test_regression_browser.py::test_E2E_017_privacy_page_opens_and_deleting_details_clears_the_browser` | D 21 |
| E2E 018 | Birth details leave the browser only to this site | As expected | Pass | `tests/test_regression_browser.py::test_E2E_018_birth_details_leave_the_browser_only_to_this_site` |  |
| E2E 019 | Dasha screen marks exactly one current period at each level | As expected | Pass | `tests/test_regression_browser.py::test_E2E_019_dasha_screen_marks_exactly_one_current_period_at_each_level` |  |

### Astronomical validation

Input for this group. 1 January 1990, 12.00 noon, Chennai, 13.0827 N 80.2707 E, Asia/Kolkata. Lahiri, mean node.

| Test ID | Description and expected result | Actual result | Status | Evidence | Defect reference |
|---|---|---|---|---|---|
| AST 001 | Julian day agrees to within the ut1 correction | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_001_julian_day_agrees_to_within_the_ut1_correction` |  |
| AST 002 | Lahiri ayanamsha agrees with the definition carried by precession | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_002_lahiri_ayanamsha_agrees_with_the_definition_carried_by_precession` |  |
| AST 003 | Sun and planets agree with vsop87 to one arcsecond | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_003_sun_and_planets_agree_with_vsop87_to_one_arcsecond` |  |
| AST 004 | Moon agrees within the accuracy of the meeus lunar theory | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_004_moon_agrees_within_the_accuracy_of_the_meeus_lunar_theory` |  |
| AST 005 | Mean node agrees with the meeus polynomial | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_005_mean_node_agrees_with_the_meeus_polynomial` |  |
| AST 006 | Ascendant agrees with sidereal time and obliquity | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_006_ascendant_agrees_with_sidereal_time_and_obliquity` |  |
| AST 007 | Rashi nakshatra pada and lord agree for every point | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_007_rashi_nakshatra_pada_and_lord_agree_for_every_point` |  |
| AST 008 | Retrograde status agrees with a finite difference of position | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_008_retrograde_status_agrees_with_a_finite_difference_of_position` |  |
| AST 009 | Vimshottari sequence balance and current periods agree | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_009_vimshottari_sequence_balance_and_current_periods_agree` |  |
| AST 010 | Pyjhora agrees once conventions are aligned | As expected | Pass | `tests/test_fixture_chennai.py::test_AST_010_pyjhora_agrees_once_conventions_are_aligned` |  |

## 5. Blocked tests

None of these is counted as passed.

| Test ID | Description | Input | Expected result | Actual result | Status | Reference |
|---|---|---|---|---|---|---|
| B 01 | Compare the fixture with Jagannatha Hora | Chennai fixture | Agreement within stated tolerances | Not run. Windows desktop program not available | Blocked | K 02 |
| B 02 | Cold start time on the live site | Live site after 20 minutes idle | Page appears, with waiting notice where applicable | Not run. The live site could not be timed from the audit environment | Blocked | K 04 |
| B 03 | Response times and rate limiting on the live site | Live site | Within targets | Not run. Same reason | Blocked | K 06 |
| B 04 | Read the deployed commit from Render | Render dashboard | Equals `main` | Not run. Dashboard not reachable. Inferred from the live page instead | Blocked | K 05 |
| B 05 | Full flow in Safari and Firefox | Same as E2E 001 to 019 | Same results | Not run. Browsers not installed | Blocked | K 11 |
| B 06 | Hand entered reference charts | `tests/golden/reference_charts.csv` | Agreement with an outside program | Skipped by pytest. The file holds no charts | Blocked | K 02 |

## 6. Measurements taken by hand during the audit

These were run and observed once on the audit machine. They are not part of the automated suite.

| ID | Measurement | Result |
|---|---|---|
| M 01 | All 14 screens at desktop, tablet and phone size, before changes | 0 console errors, 0 failed requests, 2 of 42 screens scroll sideways |
| M 02 | The same walk after changes | 0 console errors, 0 failed requests, 0 of 42 screens scroll sideways |
| M 03 | Chart calculation, 25 runs, before and after | Median 115.3 ms before, 16.7 ms after |
| M 04 | 100 charts sent 20 at a time, before and after | 19.6 s before, 2.2 s after. All succeeded |
| M 05 | Live rate limit with the limit set to 10 per minute | Requests 1 to 10 returned 200. Requests 11 to 14 returned 429 with Retry After 60 |
| M 06 | Landing page load in Chrome | Load event at 80 ms, sample chart drawn at 182 ms, 5 requests |
| M 07 | `pip-audit -r requirements.txt` | No known vulnerabilities found |
| M 08 | Chart response size with and without compression | 111.2 KB raw, 17.4 KB compressed |
| M 09 | Live site landing page fetched | Loads. Title and header read My Janma Patrika |
