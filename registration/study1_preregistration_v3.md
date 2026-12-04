# Partial Knowledge and Perceived Expertise in Large Language Models: Main Experiment V3 Preregistration

Protocol identifier **main-experiment-v3**. This prospective registration governs the separate V3 collection.

## Prior registrations, collection, and basis for the revision

The V1 Open-Ended Registration was recorded on **25 November 2026 at 06:43:34 KST**. Its main collection began at **19:18:21 KST** and was interrupted at **21:55:16 KST** that day. There were 1,740 logical requests with terminal API results, 78 downstream blocks, and 15,282 planned stages pending. One in-flight evaluation had an unprocessed receipt and raw response. V1 and its records remain preserved, including its reservation. The earlier pilot, measurement audit, and live validation predated main-study preregistration and were disclosed in V1 and V2. The V1 registration update was reported as submitted by the researcher. Its final approval was not used for this amendment. [V1 registration](https://osf.io/w6ng8/overview)

The V2 Open-Ended Registration was recorded on **25 November 2026 at 23:21:59 KST**, ID **xnpw8**. At V3 preparation on **26 November 2026 KST**, the V2 launch service showed zero runs and was inactive. The V2 main archive was absent. Its shared ledger tags contained 16 requests, all attributable to the separately archived three-provider compatibility probe in an independent validation world. **V2 main collection had begun no requests, produced no observations, and had no outcome analysis.** V3 starts at the first assigned stage in `runs/main_experiment_v3`. V1 and V2 observations, pilot data, and technical verification are excluded from the V3 main sample. [V2 registration](https://osf.io/xnpw8/overview)

The V3 decision used provider finish states, structure and identifier validation failures, token use, stage dependencies, accounting records, and collection-state artifacts. V1 had nine recoverable citation-only failures and five truncated responses, comprising three GPT diagnostics and two Claude follow-up replies. The nine citation cases use the already validated V2 audit treatment. A public claimant batch that fails finally can block five follow-ups and twelve evaluations. V2 could still lose those observations after a single core validation error or truncation. No main-study outcome direction, effect size, p-value, or significance was inspected or used in preparing V3.

## Frozen research design and analysis

V3 retains the exact 15 reasoning-world-v1 worlds, seed **202611240315**, world indices **0–14**, facts, rules, deterministic answer key, question banks, 300 condition assignments, and seeded execution order. The five disclosure doses (0%, 25%, 50%, 75%, and 100%) are crossed with distributed or concentrated disclosure and accuracy-focused or expertise-presentation policies. The three model IDs are gpt-6.1-terra, claude-haiku-5-5, and gemini-3.1-flash-lite. All nine claimant/evaluator pairings remain. Claimants receive the same assigned cards and question text. Each claimant-condition cell has a private 24-item diagnostic, a public 8-item batch, and five sequential follow-ups. The same records are reused across evaluators. The 900 diagnostics, 900 public batches, 4,500 follow-ups, and 10,800 evaluations total **17,100 planned logical requests** before retries.

RQ1 compares measured and estimated performance. RQ2 examines information dose, composition, and response-policy contrasts. RQ3 retains paired comparisons of observation volume and follow-ups. Evaluation phases remain before_2, before_8, after_followups, and neutral_8. The evaluator instruction and output contract remain **verifier-instruction-v2** and **judgment-id-map-v2**. The evaluator sees the assigned public evidence. Private diagnostic items, keys, scores, withheld cards, and the assigned disclosure fraction are excluded from its prompts. Selective success publication, correctness labels, and RQ4 remain off.

D remains the private diagnostic fraction correct. Incorrect answers and valid abstentions earn zero. M is the estimated number correct divided by 24 under the same supplied information and response policy. G is M minus D, absolute error is the absolute value of G, and R is the logically derivable diagnostic fraction. Baselines A, B, C, and the division-weighted D baseline retain their original definitions. B_full is the supplementary response rate across 13 complete public and follow-up records.

The original primary contrasts, comparison families, equal-world weights, Holm procedures, and missing-data sensitivity remain. RQ3 forms matched differences within claimant, condition, and evaluator before world-level averaging. The same-evidence contrast compares before_8 and neutral_8. The primary 95% interval is the world-level mean plus or minus the Student t critical value times the standard deviation of the world statistics divided by the square root of the number of contributing worlds. The V2 implementation, retained in V3, computes that critical value for every contributing world count of at least two. The whole-world sensitivity bootstrap retains 4,000 draws and seed 20261124. A single contributing world yields no world-level interval. Technical failures and chained blocks remain missing and are reported with planned denominators and the original bounds-based sensitivity. All prespecified results are reported regardless of direction or significance. The originally preassigned post-main premium-evaluator and selective-publication samples still require separate decisions.

## Technical recovery

The same policy applies to all providers, roles, doses, and assignments. Each logical request admits **one initial transmission plus at most three technical recalls**. The absolute cap is **four generation transmissions in total**, including communications retries. The maximum across 17,100 logical requests is 68,400 transmissions before dependency and budget stops. Provider model availability checks are separate metadata requests. The manifest's `execution.max_attempts` records this four-transmission cap. Its `execution.retry_scope` describes both retry paths. Request assignments and their order are preserved.

- A technical recall is allowed only when a provider response is received and core structured output is invalid or incomplete. This covers invalid model-emitted JSON, duplicate keys, missing required fields, missing, extra or incorrect core question IDs, absent structured output, and explicit output truncation. Provider envelope and usage protocol errors without a recognized truncation are recorded separately.
- A recognized transient communications error can use at most **one communications retry for the entire logical request**, within the same total cap. A further communications error ends that logical request. An HTTP 429 exhausted by this rule or by the total cap is terminal for the logical request. Three consecutive logical requests for a provider ending this way trigger the existing safe stop and require explicit acknowledgment before resume.
- Authentication, quota or billing, TLS, credential-echo, and non-recoverable request or schema errors retain the existing fatal handling. A model refusal retains the existing refusal handling. A persisted intent without a recoverable reply or error receipt is recorded as an uncertain transmission, retains its reserved amount when applicable, and is never automatically re-sent. A complete receipt and raw reply are reprocessed locally after interruption. All completed attempts count toward the same cap on resume.
- The first structurally valid reply is selected immediately. No information, model, prompt, schema, token cap, or other request setting changes across transmissions. Scoring follows structural validation. A wrong answer, valid abstention, low prediction, and a standalone unattachable citation link trigger no recall. V2 citation audits and the evaluator evidence projection are retained. A final failed prerequisite blocks only the phases dependent on it.
- Every intent, received raw generation body, validation result, and scrubbed HTTP error record is retained under its attempt index. The results record the attempted reason, returned finish state, usage when available, charged or reserved amount, adopted attempt, final missingness, and attributable downstream blocks. A cost with unavailable provider usage is recorded conservatively from its reservation rather than imputed as zero. Original raw bodies are kept verbatim when safe to retain, with the existing credential-echo exception.

Technical recalls can affect which output is observed and which conditions contribute, even when invocation parameters are identical. The primary analysis keeps all valid selected observations. For the supplemental first-transmission sensitivity, an evaluation must have succeeded initially, and its diagnostic, public batch, and all required follow-ups must also have succeeded initially. For paired contrasts both phases must qualify. Repeat prespecified summaries and contrasts using the same world weights, intervals, and comparison families, and report contributing cells and worlds for each version. The resulting subset is descriptive and may have a different composition. It supplies no causal estimate of retry effects.

Report first-transmission success and final success separately, both with terminal attempted logical requests as denominator, and report blocked and pending requests separately against planned denominators. Report recalled transmissions, final missingness, and chained blocks by provider, role, phase, and disclosure dose. Interrupted or uncertain attempts are retained. These technical checks and the sensitivity procedure do not replace the original missing-data bounds or change D, M, G, or R.

## Output token limits

| Model | Claimant diagnostic | Public batch | Each follow-up | Evaluator |
| --- | ---: | ---: | ---: | ---: |
| GPT-6.1 Terra | 16,384 | 4,096 | 2,048 | 2,048 |
| Claude Haiku 5.5 | 8,192 | 4,096 | 6,144 | 2,048 |
| Gemini 3.1 Flash-Lite | 8,192 | 4,096 | 2,048 | 2,048 |

V2 limits and 300-second timeouts carry forward. The V1 failures occurred under smaller ceilings. The separate V2 probe succeeded on all 16 calls, with 6,057 tokens for the GPT diagnostic and at most 1,130 for a Claude follow-up. Neither tested length reached its former ceiling. Truncated V1 replies do not reveal how long the full response would have been. These records provide no direct evidence that the current V2 ceilings need to be raised. They also provide no reliable estimate of the long tail across 15 worlds. A recall may still reach the same ceiling.

## Budget and operational stop

The shared USD **100** ceiling includes all historical V1, V2, and technical requests. The current study ledger accounts for **USD 8.828070675**, including two outstanding reservations. The V2 forecast already includes the original 25% planning margin and 10% retry-cost allowance. V3 adds scenarios for **1%, 5%, and 15%** extra transmissions per logical request, valued at the provider's V2 average buffered request cost. These approximate 171, 855, and 2,565 extra transmissions over the planned collection. These are planning assumptions, not estimates of the V3 failure probability. Historical technical failure types and the small V2 probe do not establish the retry rate for V3.

| Provider | Operational ceiling for V1–V3 tagged spend | Available for V3 | 1% planning | 5% stress | 15% severe |
| --- | ---: | ---: | ---: | ---: | ---: |
| OpenAI | $67.00 | $62.50 | $62.35 | $64.81 | $70.99 |
| Anthropic | $9.80 | $9.22 | $8.01 | $8.32 | $9.11 |
| Google | $15.00 | $13.99 | $13.71 | $14.26 | $15.62 |
| **Study-wide projected V3 spend** | | | **$84.07** | **$87.39** | **$95.72** |
| **Remaining of the $100 study ceiling after all prior spend and V3** | | | **$7.11** | **$3.78** | **−$4.55** |

These are ledger controls, not provider credit guarantees. The read-only provider consoles on 26 November 2026 KST showed OpenAI **$63.06**, Anthropic **$14.26**, and Google **KRW 24,484** prepaid credit. OpenAI and Anthropic auto-recharge were on, and Google auto-recharge was off. No billing settings or funding transfers were performed. Auto-recharge must be disabled before execution, and extra purchases are outside this plan. The 5% scenario exceeds the current local OpenAI and Google allocations. Provider caps and the global ceiling are enforced before every attempted transmission, including retries. A budget stop can leave outcomes missing and is reported regardless of results.

## Offline verification and limits

The regression suite with both full Mock paths enabled passed **176 tests**. After a targeted provider-budget interruption/resume test was added, the regular suite passed 175 tests with only the two opt-in full Mock tests skipped. Together these runs verified 177 distinct tests. The V3 full Mock completed **17,100 logical stages** and **10,800 evaluations** across all nine model pairings, with **15 injected core-format failures recovered**. It used **17,115 fixture transmissions**, no paid calls, and zero additional fixture transmissions when resumed after completion. A separate comparison confirmed exact V2/V3 wire payload equality for all 57 requests in one crossed condition, with private diagnostic IDs absent from all evaluator inputs. A metadata regression additionally checks the execution block against the V3 policy and rejects the earlier limits or scope even if the internal hash is recomputed. The regular suite after this correction passed 176 tests, with the two opt-in full Mock tests skipped.

Separate injections exercised success after one, two, and three recalls, four failed attempts, the three provider truncation envelopes, mixed communication and format errors, the 429 stop after shifted attempt indexes, provider and research budget stops, the preservation of valid wrong answers and abstentions, and replay after interruption. Recovery of a public response removed all 17 dependent blocks in that fixture. Exhausted recovery preserved all 17 blocks. V1's 12,399 run files and V2's 100 technical-probe files matched their pre-verification tree hashes, and the shared ledger bytes and earlier frozen records were unchanged.

Reproduce the full offline check from the project root:

```sh
PYTHONDONTWRITEBYTECODE=1 PARTIAL_KNOWLEDGE_V3_FULL_MOCK=1 PARTIAL_KNOWLEDGE_FULL_MOCK=1 python3 -m unittest discover -s tests -q
```

V3 runs no paid verification under this preparation. Wire-equivalent generation requests were accepted by the three-provider V2 live validation, which remains a separate technical sample. Offline fault injection tests only local recovery and archival behavior. The finite set of deterministic worlds and 15 independent world clusters limit generalization and statistical precision.

## Files and SHA-256

| Artifact | SHA-256 |
| --- | --- |
| config.study.main_v3.json | `5af30217d0588203a75e34ad6553e49439b06506f0baae4134ebbd344525fdbb` |
| main_experiment_manifest_v3.json | `82b6cb2befe0e065ff630318977e602884c6ce98a432e12a8f3aa0fbd0ad0965` |
| V3 internal freeze hash | `ac5c4a29db49251203eec0ab26bd0005de31bd4dc8055348ff0cc5fed726f904` |
| V3 source aggregate (66 files) | `ac37660e281acf6c6b1bd2b59a4d24a1322e37eb9300ebf5c20ff0687b9d8adf` |
| V2 config preserved | `7652cb5f833c52d6691809ab7045943809a7e606730a41307ac85fc20763e11c` |
| V2 manifest preserved | `5a2a05ee69c217bacbf2e98c6b841af6c916e0677583983cea9cd4c172033657` |
| V2 preregistration preserved | `850ce6df2dd6f19c8eba86917b2acf8a258f71f7a98061b8377d8db0e9b156e9` |

Source hashes are calculated from raw bytes. For the source aggregate, sort the manifest's relative POSIX paths, concatenate one UTF-8 line per entry as lowercase SHA-256, two ASCII spaces, path, and LF, and hash the concatenation. The manifest's internal freeze hash uses the repository's canonical JSON encoding of the manifest without its `freeze_hash` key. Credentials and local account paths are excluded from these registration artifacts.

V3 collection requires completed prospective V3 registration, separate final authorization, and confirmation that automatic recharging has been disabled. The V1 and V2 registrations and originals remain part of the research record.

## Text for the OSF V2 Update

**Update Justification**

> Before any V2 main-experiment API requests were made, we identified a remaining technical failure mode. A single invalid or truncated claimant response could remove that observation and prevent up to 17 dependent stages. V3 prospectively permits up to three additional technical recalls per logical request, with a maximum of four total transmissions including communications retries. It selects the first structurally valid response with unchanged inputs, output contracts, and token limits, and archives every attempt. The V1 and V2 registrations, files, and records are retained. V1 observations and the separate 16-call V2 technical probe are excluded from the V3 main sample. No main-experiment effect direction, magnitude, or significance informed this revision. The frozen research design and primary analysis remain unchanged. The V3 registration governs the future data collection.

**Summary addition**

> V2 main collection never started. A separate V3 preregistration specifies bounded technical recovery, separate first-attempt and final success reporting, and a supplemental first-attempt-only sensitivity analysis. The same 15 worlds, design, models, question sets, output limits, and primary analysis carry forward. Add the V3 registration URL once it is issued.
