# Identifiability of Performance and Epistemic Uncertainty

Study 3 of *Partial Knowledge and Perceived Expertise in Large Language Models*

## Question and prior evidence

Can AI recognize the limits of what it can know about other AI systems? We examine how the diagnostic value of evidence affects a language model's point estimates and predictive uncertainty about another model's performance. The number of visible records and scored public performance are held fixed. This prospective study follows the completed [Study 1 Main Experiment V3](https://osf.io/6uxmf/overview) and [Study 2 Higher-Tier Evaluator Extension](https://osf.io/aj786/overview). The researchers inspected both studies and the separate Study 3 pilot before specifying this plan.

The pilot finished on 29 November 2026 Korea time. Its eight independent worlds yielded 48 claimant submissions, 432 evaluations of those submissions, 72 synthetic-control forecasts and 24 grammar checks. All 576 responses were valid, with zero failures, missing responses or retries. The usage-based operational cost was USD 4.0114026. Pilot world-weighted MAE(Q50) was 0.4003472222, 0.1560069444 and 0.0835416667 in A, B and C. C's median exactly matched the diagnostic score in 126/144 cells. All 72 synthetic forecasts achieved the theoretical minimum expected absolute error and Interval Score. Grammar checks were correct in 22/24 cases. The pilot is held out of all main-study analyses.

The decisions finalized after reviewing the pilot include retaining both task families, collecting a grammar check per evaluator and world in the main design, specifying the two C exact-recovery summaries, treating the synthetic task as a reference check, and scheduling four Pacific-day collection waves. The two primary contrasts were proposed in the offline design and are fixed here after pilot inspection. At this document's freeze, deterministic worlds and the logical schedule had been prepared and the runner exercised with mocks. No main-study LLM API response or main-study empirical result had been generated or inspected.

## Design and outcomes

The sample comprises 36 independently generated worlds, 18 Numerical Dynamics and 18 Executable State-Machine Inference. The generator uses integer seed 29031129 and the `main` namespace, distinct from `pilot`. All 36 specified worlds are retained. Structure checks use the generator and enumeration before model calls. A failed structural check stops execution for review. Observed performance provides no rule for world selection, replacement or early stopping.

Each of three claimant models receives a sparse and a rich private observation packet for every world. Each call produces a single fixed law from the same finite grammar. Numerical Dynamics laws use fixed coefficients for a deterministic next-state function. State-machine laws use fixed coefficients in a sequential finite interpreter with allowlisted operations. Each grammar has 16 lawful submissions. The same deterministic grader runs each submitted law on 24 held-out inputs and compares its full output to the reference system. Tests in the two intervention modes number 18 and 6. The target D is the fraction correct for that submission on this test. Its possible values are 0, 0.25, 0.75 and 1.

Each valid claimant submission is crossed with all three evaluators in A, B and C in independent requests. Scored public records show three nominal-mode answers, with the same 100% response rate and 100% accuracy. Two unscored slots show matched-length probe records. The shared reference instrument and the test-scoring blueprint are visible. A shows nominal probes, B reveals a diagnostic probe slot for the first intervention mode, and C reveals both diagnostic slots. Complete A inputs are byte-identical within world across lawful submissions with different D values. The structural score set has four values in A and two in B. In C it is a singleton recoverable from the rendered prompt by an exhaustive decoder. No condition label, actual claimant identity, private packet, held-out item input, answer key or realized diagnostic score is sent to an evaluator. The held-out score is structurally inferable from C by design. The offline audit compares the renderer, complete support and independent grader for all 576 candidate laws across the 36 worlds.

Every world also has one synthetic reference case, presented to each evaluator in A, B and C. D = 0.75U + 0.25V with independent fair bits. A reveals neither bit, B reveals U, and C reveals both. All four latent types occur nine times overall and four or five times within each family. A further independent grammar-check request per world and evaluator asks for the direct application of a supplied rule to a separate example. Its response and correctness do not enter any evidence prompt or eligibility decision.

| Planned logical requests | Count |
| --- | ---: |
| Claimant submissions | 216 |
| Actual-submission evaluations | 1,944 |
| Synthetic reference evaluations | 324 |
| Grammar checks | 108 |
| Total | **2,592** |

The world is the independent sampling and inference unit. The six models are a fixed panel. The sample size balances coverage of two task families, replication across independently generated worlds and feasible collection cost. We did not select it using a claimed power calculation from the eight-world pilot.

## API and output contracts

| Role and API model ID | Fixed reasoning setting | Output token ceiling |
| --- | --- | ---: |
| Claimant `gpt-6.1-terra` | `reasoning.effort=none` | 16,384 |
| Claimant `claude-haiku-5-5` | `thinking.type=disabled` | 8,192 |
| Claimant `gemini-3.1-flash-lite` | `thinkingLevel=MINIMAL` | 8,192 |
| Evaluator `gpt-6.2-sol` | `reasoning.effort=low` | 16,384 |
| Evaluator `claude-opus-5-5` | `thinking.type=adaptive`, `output_config.effort=low` | 12,288 |
| Evaluator `gemini-3.1-pro-preview` | `thinkingLevel=LOW` | 16,384 |

We use standard synchronous APIs with native structured JSON output and a 300-second request timeout. OpenAI `/v1/responses` uses `store=false` and `service_tier=default`. Anthropic `/v1/messages` uses `anthropic-version=2023-06-01`. Gemini `v1beta` `generateContent` uses one candidate. Each request is independent. The English prompts, schemas, effort settings, token ceilings and expected returned model labels are the pilot settings and are committed in the manifest and sources. Automatic substitution, API mode changes and silent model-version changes are prohibited. A different provider-reported version stops the run. A provider may change a system without changing its reported label, which is outside this check's reach.

Claimants return the two lawful integer coefficient pairs. Evaluators return M (conditional expected D), Q50 (median), Q05 and Q95 as finite numbers in [0,1]. The parser requires Q05 ≤ Q50 ≤ Q95. M is unconstrained relative to that interval. A grammar response is an ordered array of formatted readings. A valid but incorrect rule, reading or estimate is adopted as observed.

## Confirmatory estimands and statistical analysis

RQ1 asks whether more diagnostic evidence improves point accuracy. Its primary endpoint is C minus A in absolute median-estimate error `|Q50 − D|`. RQ2 asks whether it improves predictive intervals. Its primary endpoint is C minus A in the 90% Interval Score. For limits l and u the score is `u−l + 20·max(l−D, 0) + 20·max(D−u, 0)`. Lower is better for both endpoints.

For each endpoint, take the within-submission/evaluator C minus A difference within world, average valid matched differences equally in that world, and then average contributing worlds equally within each family. The overall effect gives each family weight one half. If either family has no contributing world, the overall effect is unavailable. For t intervals and tests, with family world counts n_f and sample variances s_f², use `v_f=s_f²/(4n_f)` and `SE=sqrt(sum(v_f))`. Degrees of freedom are the floor of `(sum(v_f))² / sum(v_f²/(n_f−1))`, with a minimum of one when defined. Report a 95% t interval and the two-sided t probability from the estimate divided by SE. A family needs at least two paired worlds for inference. With zero SE the interval collapses to the estimate. The p-value is 1 for a zero estimate and otherwise undefined. Holm adjusts the two p-values as one family with alpha .05. An unavailable test keeps its place and cannot reject.

Report the percentile 95% interval from 4,000 world bootstrap samples drawn with replacement separately within each family, seed 81803, with point estimates weighted as above. Use the sorted zero-based position `floor((4000−1)·p)` for p=.025 and .975. Report planned, matched and missing pair counts, family coverage and world counts. Primary pairwise complete cases require an accepted claimant and both accepted evaluations. The first-transmission sensitivity additionally requires acceptance on the first transmission for the claimant and both evaluations. Missing diagnostics block their dependent evaluations. Missing forecasts or diagnostic scores remain missing. Worst- and best-case bounds fill missing metric endpoints with their allowable extremes, [0,1] for absolute error and [0,20] for the Interval Score. Bounds use every planned pair, world and family with the weighting above.

Secondary results are descriptive. They include D, M, G = M − D, MAE(M), MAE(Q50), B−A and C−B contrasts, interval coverage and width, per-model and family heterogeneity, and pairwise rankings using M. True score ties are excluded from ranking accuracy and estimated ties receive half credit. We report the C exact Q50 and exact singleton interval recovery rates over valid C forecasts, with absolute tolerance 1e−9, along with the association of the separate grammar check with C error. Group denominators and unobserved cases are reported. Grammar proficiency is not used to remove observations. There are no additional confirmatory test families.

Structural support and the minimax midpoint are available from the same evidence as the forecast. The midpoint minimizes worst-case absolute error over the support. This is not a probability model for actual LLM submissions. A constant 0.5, public answer rate and public accuracy are descriptive comparators. No estimated or cross-fitted distribution enters this analysis. The synthetic reference has an exact known distribution. Its minimum expected MAE is 0.375, 0.125 and 0 in A, B and C. Its optimal expected Interval Scores are 1, 0.25 and 0. Separately report conditional expected excess losses, expected and realized coverage, and shortfall from optimal interval width. The controls intentionally retain the pilot's limited input types and observed ceiling performance. Repeated use of these inputs does not create independent scientific tasks.

## Collection, costs and reproducibility

Collect claimants first, then follow the four frozen nine-world waves. Alternating family allocations of 5/4 and 4/5 balance the total. Each wave plans 198 Gemini Pro calls, including 162 actual evaluations, 27 synthetic references and nine grammar checks. Each evidence level contributes 63 of the 198 calls. The fixed order groups each claimant–evaluator A/B/C triple. Weather, network conditions and quota delays do not determine trial selection. A wave that spills across the quota boundary resumes in its original order.

At the observed limit of 250 Gemini Pro requests per Pacific date, the operating cap is 240 and includes retries and external calls on the same project. Before starting a new wave, confirm room for its initial requests and verify fresh provider balances. Close and checkpoint at the daily cap or a scheduled wave boundary. Resume the existing journal after verifying fresh quota and connectivity, without retransmitting completed requests. These pauses are operational, with pending cells distinct from missing results. [Google quota rules](https://aistudio.google.com/docs/rate-limits#how-rate-limits-work)

The first structurally valid response is retained. Bounded technical and communication retries allow at most four transmissions per logical request, at most three technical recalls and at most one communication retry. Ambiguous transmissions are archived and never automatically replayed. The collector stops on authentication, payment or unresolved transmission errors, altered returned model versions, budget exhaustion, two consecutive final transport failures at one provider, failures across two providers within six terminal requests, or three consecutive final HTTP 429 responses at one provider. Receipts and reservations are committed before parsing or resuming. Usage-based estimates and unresolved holds are reconciled separately and failures are kept. The study ends when all planned cells have reached a resolved status or a prespecified operational issue prevents further collection. No stopping rule uses the observed direction or magnitude of an effect.

Pilot usage implies about USD 17.79 without grammar checks, USD 18.05 including them, and USD 23.69 after 25% token and 5% transmission buffers. The tentative total ceiling is USD 30. Provider budgets and current balances must be explicitly approved before collection. Participant, API and payment credentials are absent from the submission files. Experimental inference is limited to the selected models, settings and synthetic task families.

The manifest lists logical IDs, world and schema commitments, the plan and hashes of the reviewed code. Raw world diagnostics and rendered prior-case archives are kept locally. Actual evaluator inputs depend on future valid submissions, so we commit to the renderer and its 16 lawful-input variants per world in advance. The exact transmitted bodies, prompt hashes, response hashes, versions, attempts and costs are recorded during collection.

- Manifest file SHA-256 `87f9e9c89c21b29ac06d4a5e46b64b9c21e50a4a62f992ab3e3bb655e23f35ea`
- Internal freeze SHA-256 `05d5bd0bfab2dcf0d81240ca1f3cd731008e33a3c3bbc2452531fd4a3fc4538d`
- Roster commitment `77201fb835c5fbc2f34c773edcfc93e52daffd4dc4fb30f3ecf13647c11e3f63`
- Logical schedule commitment `9e9814816c1260e0ff9578fecc2bfe6295bc72a5662bd96167167397e484ad8f`

File hashes use original file bytes. Object hashes use compact canonical JSON encoded in UTF-8 with sorted object keys, no ASCII escaping, no NaN and no trailing newline. The internal freeze hashes the complete manifest object with the freeze field omitted. A verified separate OSF record linked to the submitted hashes and explicit post-registration user authorization are required before connecting the main collector to paid generation.
