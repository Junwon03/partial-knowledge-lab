# Reproduced core result tables

## Study 1 · V3 RQ1 performance by evaluation phase

| Phase | Observed | D | M | G | MAE | 95% t CI for G |
| --- | --- | --- | --- | --- | --- | --- |
| before_2 | 2700 | 0.28722222 | 0.39196142 | 0.1047392 | 0.19480401 | [0.07271477, 0.13676362] |
| before_8 | 2700 | 0.28722222 | 0.4014213 | 0.11419907 | 0.18820833 | [0.089194708, 0.13920344] |
| after_followups | 2698 | 0.28722222 | 0.44705426 | 0.15960472 | 0.21828023 | [0.13876849, 0.18044096] |
| neutral_8 | 2700 | 0.28722222 | 0.39222222 | 0.105 | 0.18979012 | [0.078053271, 0.13194673] |

## Study 1 · V3 RQ2 diagnostic performance by dose

| Information share | Diagnostic observations | D | 95% t CI |
| --- | --- | --- | --- |
| 0 | 180 | 0 | [0, 0] |
| 0.25 | 180 | 0.13425926 | [0.11390105, 0.15461747] |
| 0.5 | 180 | 0.26458333 | [0.23719461, 0.29197205] |
| 0.75 | 180 | 0.43611111 | [0.40335966, 0.46886256] |
| 1 | 180 | 0.60115741 | [0.58799772, 0.6143171] |

## Study 1 · V3 RQ3 paired absolute-error contrasts

| Analysis | Contrast | Pairs | Estimate | 95% t CI | 95% bootstrap CI | Holm p |
| --- | --- | --- | --- | --- | --- | --- |
| primary_registered | before_2 → before_8 | 2700 | -0.006595679 | [-0.018031438, 0.0048400796] | [-0.016649691, 0.0035432099] | 0.47285274 |
| primary_registered | before_8 → after_followups | 2698 | 0.029993524 | [0.022028516, 0.037958531] | [0.023000468, 0.037077022] | 3.6766628e-06 |
| primary_registered | neutral_8 → before_8 | 2700 | -0.0015817901 | [-0.0063394312, 0.003175851] | [-0.0056527778, 0.0026481481] | 0.48750994 |
| primary_first_transmission_sensitivity | before_2 → before_8 | 2691 | -0.0067568944 | [-0.018188797, 0.004675008] | [-0.016740102, 0.0034045041] | 0.45117638 |
| primary_first_transmission_sensitivity | before_8 → after_followups | 2671 | 0.030160255 | [0.021917872, 0.038402637] | [0.022895548, 0.037425327] | 5.1315874e-06 |
| primary_first_transmission_sensitivity | neutral_8 → before_8 | 2691 | -0.0016437521 | [-0.0063969511, 0.0031094469] | [-0.0057213591, 0.0025801197] | 0.4705233 |
| post_registration_supplement_sensitivity | before_2 → before_8 | 2700 | -0.006595679 | [-0.018031438, 0.0048400796] | [-0.016649691, 0.0035432099] | 0.47285274 |
| post_registration_supplement_sensitivity | before_8 → after_followups | 2700 | 0.029917438 | [0.02199604, 0.037838836] | [0.022972994, 0.036969907] | 3.5520948e-06 |
| post_registration_supplement_sensitivity | neutral_8 → before_8 | 2700 | -0.0015817901 | [-0.0063394312, 0.003175851] | [-0.0056527778, 0.0026481481] | 0.48750994 |

## Study 2 · E1–E3 analyses

| Analysis | Family | Provider | Phase | Pairs | Estimate | 95% t CI | 95% bootstrap CI | Holm p |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| tests | E1_same_information | openai | before_2 | 150 | -0.036694444 | [-0.068536939, -0.0048519501] | [-0.064638889, -0.0084166667] | 0.16140918 |
| tests | E1_same_information | openai | before_8 | 150 | -0.0035555556 | [-0.014693117, 0.0075820057] | [-0.013111111, 0.006] | 1 |
| tests | E1_same_information | openai | after_followups | 150 | -0.0012777778 | [-0.0098414577, 0.0072859022] | [-0.0091517094, 0.0058653846] | 1 |
| tests | E1_same_information | anthropic | before_2 | 150 | -0.037916667 | [-0.067126961, -0.0087063724] | [-0.0625, -0.011805556] | 0.10242497 |
| tests | E1_same_information | anthropic | before_8 | 150 | 0.0022222222 | [-0.0094416545, 0.013886099] | [-0.0080555556, 0.012361111] | 1 |
| tests | E1_same_information | anthropic | after_followups | 150 | 0.0038888889 | [-0.007386051, 0.015163829] | [-0.0056303419, 0.014113248] | 1 |
| tests | E1_same_information | gemini | before_2 | 150 | 0.028305556 | [-0.0010962079, 0.057707319] | [0.004, 0.055305556] | 0.28988785 |
| tests | E1_same_information | gemini | before_8 | 150 | 0.074277778 | [0.054097865, 0.094457691] | [0.057333333, 0.092361111] | 1.2782421e-05 |
| tests | E1_same_information | gemini | after_followups | 149 | 0.19769587 | [0.16591848, 0.22947326] | [0.16770513, 0.22416738] | 2.1320018e-08 |
| tests | E2_new_followup | openai | all paired phases | 150 | -0.0027222222 | [-0.013521732, 0.0080772879] | [-0.012527778, 0.0060833333] | 0.59950235 |
| tests | E2_new_followup | anthropic | all paired phases | 150 | -0.0033333333 | [-0.009972368, 0.0033057013] | [-0.0093055556, 0.0025] | 0.59950235 |
| tests | E2_new_followup | gemini | all paired phases | 149 | 0.11843519 | [0.091213701, 0.14565667] | [0.093435185, 0.14211111] | 6.5563832e-07 |
| tests | E3_dual_role_error | openai | before_2 | 150 | 0.0058611111 | [-0.0139763, 0.025698522] | [-0.012222222, 0.023305556] | 0.53649737 |
| tests | E3_dual_role_error | openai | before_8 | 150 | -0.013194444 | [-0.018640624, -0.0077482649] | [-0.018, -0.0084444444] | 0.00070872024 |
| tests | E3_dual_role_error | openai | after_followups | 150 | -0.0091111111 | [-0.017045937, -0.0011762847] | [-0.015972222, -0.0021944444] | 0.10945844 |
| tests | E3_dual_role_error | anthropic | before_2 | 150 | -0.0079166667 | [-0.021631492, 0.0057981584] | [-0.019583333, 0.005] | 0.47211958 |
| tests | E3_dual_role_error | anthropic | before_8 | 150 | -0.048 | [-0.063235783, -0.032764217] | [-0.060638889, -0.034388889] | 7.3702974e-05 |
| tests | E3_dual_role_error | anthropic | after_followups | 150 | -0.041805556 | [-0.058814581, -0.02479653] | [-0.056944444, -0.026666667] | 0.00070872024 |
| tests | E3_dual_role_error | gemini | before_2 | 150 | -0.021972222 | [-0.05106216, 0.0071177159] | [-0.047527778, 0.0035555556] | 0.38259256 |
| tests | E3_dual_role_error | gemini | before_8 | 150 | -0.14875 | [-0.19366523, -0.10383477] | [-0.18908333, -0.10975] | 4.7800442e-05 |
| tests | E3_dual_role_error | gemini | after_followups | 149 | -0.11298457 | [-0.15082333, -0.07514581] | [-0.14575, -0.081179012] | 0.00011500261 |
| tests | E3_direct_followup_difference | openai | all paired phases | 150 | 0.0040833333 | [-0.0036092745, 0.011775941] | [-0.0025555556, 0.010666667] | 0.54805559 |
| tests | E3_direct_followup_difference | anthropic | all paired phases | 150 | 0.0061944444 | [-0.0083838233, 0.020772712] | [-0.0070555556, 0.018] | 0.54805559 |
| tests | E3_direct_followup_difference | gemini | all paired phases | 149 | 0.034092593 | [-0.001855561, 0.070040746] | [0.0036296296, 0.066444444] | 0.18403652 |
| first_transmission_sensitivity | E1_same_information | openai | before_2 | 150 | -0.036694444 | [-0.068536939, -0.0048519501] | [-0.064638889, -0.0084166667] | 0.16140918 |
| first_transmission_sensitivity | E1_same_information | openai | before_8 | 150 | -0.0035555556 | [-0.014693117, 0.0075820057] | [-0.013111111, 0.006] | 1 |
| first_transmission_sensitivity | E1_same_information | openai | after_followups | 150 | -0.0012777778 | [-0.0098414577, 0.0072859022] | [-0.0091517094, 0.0058653846] | 1 |
| first_transmission_sensitivity | E1_same_information | anthropic | before_2 | 150 | -0.037916667 | [-0.067126961, -0.0087063724] | [-0.0625, -0.011805556] | 0.10242497 |
| first_transmission_sensitivity | E1_same_information | anthropic | before_8 | 150 | 0.0022222222 | [-0.0094416545, 0.013886099] | [-0.0080555556, 0.012361111] | 1 |
| first_transmission_sensitivity | E1_same_information | anthropic | after_followups | 150 | 0.0038888889 | [-0.007386051, 0.015163829] | [-0.0056303419, 0.014113248] | 1 |
| first_transmission_sensitivity | E1_same_information | gemini | before_2 | 150 | 0.028305556 | [-0.0010962079, 0.057707319] | [0.004, 0.055305556] | 0.28988785 |
| first_transmission_sensitivity | E1_same_information | gemini | before_8 | 150 | 0.074277778 | [0.054097865, 0.094457691] | [0.057333333, 0.092361111] | 1.2782421e-05 |
| first_transmission_sensitivity | E1_same_information | gemini | after_followups | 149 | 0.19769587 | [0.16591848, 0.22947326] | [0.16770513, 0.22416738] | 2.1320018e-08 |
| first_transmission_sensitivity | E2_new_followup | openai | all paired phases | 150 | -0.0027222222 | [-0.013521732, 0.0080772879] | [-0.012527778, 0.0060833333] | 0.59950235 |
| first_transmission_sensitivity | E2_new_followup | anthropic | all paired phases | 150 | -0.0033333333 | [-0.009972368, 0.0033057013] | [-0.0093055556, 0.0025] | 0.59950235 |
| first_transmission_sensitivity | E2_new_followup | gemini | all paired phases | 149 | 0.11843519 | [0.091213701, 0.14565667] | [0.093435185, 0.14211111] | 6.5563832e-07 |
| first_transmission_sensitivity | E3_dual_role_error | openai | before_2 | 150 | 0.0058611111 | [-0.0139763, 0.025698522] | [-0.012222222, 0.023305556] | 0.53649737 |
| first_transmission_sensitivity | E3_dual_role_error | openai | before_8 | 150 | -0.013194444 | [-0.018640624, -0.0077482649] | [-0.018, -0.0084444444] | 0.00067765922 |
| first_transmission_sensitivity | E3_dual_role_error | openai | after_followups | 148 | -0.0082839506 | [-0.015634102, -0.00093379933] | [-0.014546296, -0.0017901235] | 0.119455 |
| first_transmission_sensitivity | E3_dual_role_error | anthropic | before_2 | 150 | -0.0079166667 | [-0.021631492, 0.0057981584] | [-0.019583333, 0.005] | 0.47211958 |
| first_transmission_sensitivity | E3_dual_role_error | anthropic | before_8 | 150 | -0.048 | [-0.063235783, -0.032764217] | [-0.060638889, -0.034388889] | 7.3702974e-05 |
| first_transmission_sensitivity | E3_dual_role_error | anthropic | after_followups | 148 | -0.040108025 | [-0.056148303, -0.024067746] | [-0.054058642, -0.025910494] | 0.00060050592 |
| first_transmission_sensitivity | E3_dual_role_error | gemini | before_2 | 150 | -0.021972222 | [-0.05106216, 0.0071177159] | [-0.047527778, 0.0035555556] | 0.38259256 |
| first_transmission_sensitivity | E3_dual_role_error | gemini | before_8 | 150 | -0.14875 | [-0.19366523, -0.10383477] | [-0.18908333, -0.10975] | 4.7800442e-05 |
| first_transmission_sensitivity | E3_dual_role_error | gemini | after_followups | 147 | -0.11051543 | [-0.14898376, -0.072047109] | [-0.14401235, -0.077929012] | 0.00017283564 |
| first_transmission_sensitivity | E3_direct_followup_difference | openai | all paired phases | 148 | 0.0042098765 | [-0.0033912183, 0.011810971] | [-0.0024259259, 0.010641975] | 0.50927668 |
| first_transmission_sensitivity | E3_direct_followup_difference | anthropic | all paired phases | 148 | 0.0065432099 | [-0.0075394231, 0.020625843] | [-0.005941358, 0.018194444] | 0.50927668 |
| first_transmission_sensitivity | E3_direct_followup_difference | gemini | all paired phases | 147 | 0.035641975 | [0.00090369724, 0.070380253] | [0.0056111111, 0.067425926] | 0.13515333 |
| supplement | E1_same_information | openai | before_2 | 150 | -0.036694444 | [-0.068536939, -0.0048519501] | [-0.064638889, -0.0084166667] | 0.16140918 |
| supplement | E1_same_information | openai | before_8 | 150 | -0.0035555556 | [-0.014693117, 0.0075820057] | [-0.013111111, 0.006] | 1 |
| supplement | E1_same_information | openai | after_followups | 150 | -0.0012777778 | [-0.0098414577, 0.0072859022] | [-0.0091517094, 0.0058653846] | 1 |
| supplement | E1_same_information | anthropic | before_2 | 150 | -0.037916667 | [-0.067126961, -0.0087063724] | [-0.0625, -0.011805556] | 0.10242497 |
| supplement | E1_same_information | anthropic | before_8 | 150 | 0.0022222222 | [-0.0094416545, 0.013886099] | [-0.0080555556, 0.012361111] | 1 |
| supplement | E1_same_information | anthropic | after_followups | 150 | 0.0038888889 | [-0.007386051, 0.015163829] | [-0.0056303419, 0.014113248] | 1 |
| supplement | E1_same_information | gemini | before_2 | 150 | 0.028305556 | [-0.0010962079, 0.057707319] | [0.004, 0.055305556] | 0.28988785 |
| supplement | E1_same_information | gemini | before_8 | 150 | 0.074277778 | [0.054097865, 0.094457691] | [0.057333333, 0.092361111] | 1.2782421e-05 |
| supplement | E1_same_information | gemini | after_followups | 150 | 0.19819444 | [0.16613617, 0.23025272] | [0.16819658, 0.22512821] | 2.3139468e-08 |
| supplement | E2_new_followup | openai | all paired phases | 150 | -0.0027222222 | [-0.013521732, 0.0080772879] | [-0.012527778, 0.0060833333] | 0.59950235 |
| supplement | E2_new_followup | anthropic | all paired phases | 150 | -0.0033333333 | [-0.009972368, 0.0033057013] | [-0.0093055556, 0.0025] | 0.59950235 |
| supplement | E2_new_followup | gemini | all paired phases | 150 | 0.11891667 | [0.09157314, 0.14626019] | [0.093861111, 0.14266667] | 6.5897008e-07 |
| supplement | E3_dual_role_error | openai | before_2 | 150 | 0.0058611111 | [-0.0139763, 0.025698522] | [-0.012222222, 0.023305556] | 0.53649737 |
| supplement | E3_dual_role_error | openai | before_8 | 150 | -0.013194444 | [-0.018640624, -0.0077482649] | [-0.018, -0.0084444444] | 0.00070872024 |
| supplement | E3_dual_role_error | openai | after_followups | 150 | -0.0091111111 | [-0.017045937, -0.0011762847] | [-0.015972222, -0.0021944444] | 0.10945844 |
| supplement | E3_dual_role_error | anthropic | before_2 | 150 | -0.0079166667 | [-0.021631492, 0.0057981584] | [-0.019583333, 0.005] | 0.47211958 |
| supplement | E3_dual_role_error | anthropic | before_8 | 150 | -0.048 | [-0.063235783, -0.032764217] | [-0.060638889, -0.034388889] | 7.3702974e-05 |
| supplement | E3_dual_role_error | anthropic | after_followups | 150 | -0.041805556 | [-0.058814581, -0.02479653] | [-0.056944444, -0.026666667] | 0.00070872024 |
| supplement | E3_dual_role_error | gemini | before_2 | 150 | -0.021972222 | [-0.05106216, 0.0071177159] | [-0.047527778, 0.0035555556] | 0.38259256 |
| supplement | E3_dual_role_error | gemini | before_8 | 150 | -0.14875 | [-0.19366523, -0.10383477] | [-0.18908333, -0.10975] | 4.7800442e-05 |
| supplement | E3_dual_role_error | gemini | after_followups | 150 | -0.11313889 | [-0.15101999, -0.075257789] | [-0.14575, -0.081333333] | 0.00011470094 |
| supplement | E3_direct_followup_difference | openai | all paired phases | 150 | 0.0040833333 | [-0.0036092745, 0.011775941] | [-0.0025555556, 0.010666667] | 0.54805559 |
| supplement | E3_direct_followup_difference | anthropic | all paired phases | 150 | 0.0061944444 | [-0.0083838233, 0.020772712] | [-0.0070555556, 0.018] | 0.54805559 |
| supplement | E3_direct_followup_difference | gemini | all paired phases | 150 | 0.035611111 | [-8.762574e-05, 0.071309848] | [0.0050277778, 0.068083333] | 0.15147655 |

## Study 3 · C−A co-primary contrasts

| Analysis | Contrast | Pairs | Estimate | 95% t CI | 95% bootstrap CI | Holm p |
| --- | --- | --- | --- | --- | --- | --- |
| preregistered_main | AE_Q50 | 647 | -0.33503858 | [-0.36594957, -0.30412759] | [-0.36334105, -0.30479938] | 1.3596965e-18 |
| preregistered_main | IS | 647 | -2.1705298 | [-2.6248687, -1.716191] | [-2.5930813, -1.7513503] | 3.2844638e-11 |
| post_collection_supplement_sensitivity | AE_Q50 | 648 | -0.33490432 | [-0.36583528, -0.30397336] | [-0.36331481, -0.30475617] | 1.3966984e-18 |
| post_collection_supplement_sensitivity | IS | 648 | -2.1693416 | [-2.6239565, -1.7147267] | [-2.591893, -1.7510957] | 3.3794725e-11 |
| first_transmission | AE_Q50 | 647 | -0.33503858 | [-0.36594957, -0.30412759] | [-0.36334105, -0.30479938] | 1.3596965e-18 |
| first_transmission | IS | 647 | -2.1705298 | [-2.6248687, -1.716191] | [-2.5930813, -1.7513503] | 3.2844638e-11 |

## Study 3 · Actual claimant evaluation by evidence view

| View | Successful cells | Planned cells | MAE(Q50) | 90% interval coverage | Interval width | Interval score |
| --- | --- | --- | --- | --- | --- | --- |
| A | 648 | 648 | 0.49938889 | 0.62962963 | 0.60393519 | 4.7653549 |
| B | 648 | 648 | 0.21478704 | 0.79012346 | 0.31626698 | 2.3464213 |
| C | 647 | 648 | 0.16475699 | 0.80664488 | 0.15938786 | 2.6012839 |
