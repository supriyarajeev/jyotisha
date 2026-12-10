# Yoga validation, version 0.7.0

## Method

`guide.yoga_audit` restates each rule as explicit conditions and marks each one met or not met for the chart. It then classifies the yoga.

| Class | Meaning |
|---|---|
| Fully established | Every condition met and no reducing factor found |
| Modified | Every condition met, with a factor tradition reads as reducing the result |
| Disputed | Conditions met only under a reading on which authorities differ |
| Not established | At least one condition not met |

The audit never adds a yoga. It asserts that its verdict equals the engine's own rule for every chart, and fails loudly otherwise. YOG 002 runs this over 60 random charts and an earlier run covered 120.

## Rules audited

| Rule ID | Yoga | Conditions | Reducing factors checked |
|---|---|---|---|
| YOGA_GAJAKESARI | Gajakesari | Jupiter in the 1st, 4th, 7th or 10th from the Moon | Debilitation, combustion, house of difficulty, rulership of one |
| YOGA_BUDHADITYA | Budhaditya | Sun and Mercury in one sign | Same |
| YOGA_CHANDRA_MANGALA | Chandra Mangala | Moon and Mars in one sign | Same |
| YOGA_RUCHAKA, BHADRA, HAMSA, MALAVYA, SHASHA | Five Mahapurusha yogas | Planet in own, Moolatrikona or exaltation sign. Planet in a kendra from the Lagna | Same. A kendra counted only from the Moon is reported and not accepted |
| YOGA_RAJA | Raja | A kendra lord and a trikona lord linked by conjunction, mutual aspect or exchange, or one planet ruling both | Same, for each planet involved |
| YOGA_DHANA | Dhana | Lords of the 2nd, 5th, 9th and 11th linked | Same |
| YOGA_VIPARITA_RAJA | Viparita Raja | A lord of the 6th, 8th or 12th in the 6th, 8th or 12th | Conjunction with another planet. Disputed when the planet is also the Lagna lord |
| YOGA_PARIVARTANA | Parivartana | Two planets in each other's signs | Dainya and Khala types are marked modified |
| LAGNA_LORD_STRONG | Well placed Lagna lord | Lagna lord in a kendra or trikona. Not debilitated or in an enemy's sign | Combustion |

## Result for the reference birth, 15 January 1990, 06.30, Bengaluru

| Yoga | Class | Deciding fact |
|---|---|---|
| Raja | Fully established | Mercury, lord of 7 and 10, and Jupiter, lord of 1 and 4, exchange signs |
| Parivartana | Fully established | Mercury and Jupiter |
| Viparita Raja | Fully established | 6th lord Venus in the 2nd is not counted. 8th lord Moon in the 9th is not counted. 12th lord Mars in the 12th |
| Dhana | Modified | Venus and Saturn conjunct. Venus is combust and also rules the 6th |
| Budhaditya | Not established | Sun in Makara, Mercury in Dhanu |
| Hamsa | Not established | Jupiter is in a kendra and in Mithuna, an enemy's sign |
| Gajakesari, Chandra Mangala, Ruchaka, Bhadra, Malavya, Shasha, Well placed Lagna lord | Not established | The unmet condition is listed in the application |

Where the brief lists Budhaditya, Hamsa and a well placed Lagna lord, those belong to the owner's chart. They are audited the same way for every chart and shown with their conditions.

## Frequency over 120 random charts

Raja fired in 110, Dhana in 79, Viparita Raja in 70, Parivartana in 51. These are broad rules. The application says that met means the rule holds and does not promise the result.

## Open concerns

1. No rule carries a verified classical citation. The source line gives the rule identifier and says so. No verse is quoted.
2. Cancellation rules such as Neecha Bhanga are not evaluated.
3. Strength is not graded beyond the four classes.
4. A practicing astrologer has not reviewed the rules.
