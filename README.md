# The Strange Case of the Perfect Score

Partial Knowledge Lab reproduction package for Studies 1–3. Download the [verified reproduction ZIP](releases/Partial_Knowledge_Lab_Reproducibility_v3.zip) from the [v1.0.1 release](https://github.com/Junwon03/partial-knowledge-lab/releases/tag/v1.0.1).

This package covers Study 1 (V3 rerun), Study 2 (Higher-Tier Evaluator Extension), and Study 3 (Identifiability of Performance).

The `releases/` directory contains the checked ZIP from v1.0.0. The v1.0.1 Zenodo source snapshot preserves that ZIP at `releases/Partial_Knowledge_Lab_Reproducibility_v3.zip`. See [package checksums](SHA256SUMS).

## Reproduce

Run from the repository root or the extracted package root with Python 3.11 (verified on 3.11.8).

~~~sh
python3 -B reproduce.py --out reproduced
~~~

The analysis uses only the standard library and disables network connections. It regenerates core_tables.md, reproduced_results.json and verification.json and checks the archived checksums for all 11 result sections. [Transmitted prompt and accepted response counts](transcripts/coverage.json) are separate from the analysis checks. Python 3.12 changes floating-point summation and can fail the byte-exact Study 2 checks. Use Python 3.11 for checksum verification.

### Reproduce Figure 2 from the Korean manuscript

Use Matplotlib (verified with 3.9.2) and a Hangul-capable font. On macOS the script will find Arial Unicode MS. In other environments provide a local TTF or TTC file with --font.

~~~sh
python3 -B figures/make_figures.py --archive-root . \
  --figure-2-case examples/study3_figure2_case.json --output-dir reproduced/figures
~~~

The figure script regenerates the synthetic world, re-executes the submitted law, and compares all three reconstructed evaluation prompts and candidate scores against the archived example. A PNG and a vector PDF are produced. [Figure source](figures/make_figures.py) · [Archived Figure 2 PNG](figures/figure_2.png) · [Figure 2 PDF](figures/figure_2.pdf)

### Reproduce the English manuscript figures

Use Python 3.11, Matplotlib 3.9.2 and locally installed Times New Roman Regular and Bold.

~~~sh
python3 -B figures/make_figures_en.py --out reproduced/figures_en
~~~

The script uses the packaged Study 1 and Study 2 observations for Figure 1, the audited A/B/C case for Figure 2, and the reproduced Study 3 main analysis for Figure 3. It writes vector PDFs with embedded fonts and 600 dpi PNGs. On systems where the fonts are installed outside the standard font directories, supply their paths with `--font-regular` and `--font-bold`. Times New Roman font files are obtained separately.

| English figure | Vector PDF | PNG |
|---|---|---|
| 1 | [PDF](figures/figure_1_en.pdf) | [PNG](figures/figure_1_en.png) |
| 2 | [PDF](figures/figure_2_en.pdf) | [PNG](figures/figure_2_en.png) |
| 3 | [PDF](figures/figure_3_en.pdf) | [PNG](figures/figure_3_en.png) |

## Files

| Study | Worlds and assignments | Full research prompts and accepted normalized responses | Scoring and analysis |
|---|---|---|---|
| 1 | [Original configuration and seed 202611240315](registration/study1_config_v3.json), [frozen schedule](registration/study1_manifest_v3.json), [world generator](reasoning_lab/world.py), [frozen worlds](world_inputs/study1/worlds/), [questions](world_inputs/study1/questions/), [disclosure assignments](world_inputs/study1/exposure/) | [V3 rerun](transcripts/study1_main.jsonl.gz), [separate supplements](transcripts/study1_supplement.jsonl), [manuscript example](examples/study1_example.json) | [Deterministic scoring](reasoning_lab/scoring.py), [inference engine](reasoning_lab/engine.py), [analysis](scripts/main_v3_analysis.py), [audited analysis observations](data/study1.json) |
| 2 | [Frozen sample, source IDs and seed 202611280501](registration/study2_manifest.json). Reuses the Study 1 worlds and scoring. | [Main](transcripts/study2_main.jsonl), [separate supplement](transcripts/study2_supplement.jsonl). The linked Study 1 records are in the Study 1 transcripts. | [Analysis](flagship_stats.py), [paired observations](data/study2.json) |
| 3 | [Worlds and seeds 29031129 and 36181129](registration/study3_manifest.json), [world generator](study3/worlds.py), [evidence renderer](study3/evidence.py) | [Main](transcripts/study3_main.jsonl), [separate supplements](transcripts/study3_supplement.jsonl), [manuscript A/B/C example](examples/study3_figure2_case.json) | [Simulator and deterministic scoring](study3/worlds.py), [analysis](study3/main_experiment/analysis.py), [audited analytical inputs](data/study3.json) |

[Study 1 preregistration](registration/study1_preregistration_v3.md) · [Study 2 preregistration](registration/study2_preregistration.md) · [Study 3 preregistration](registration/study3_preregistration.md) · [Archived core results table](results/core_tables.md) · [Main and sensitivity checksums](expected_sections.json) · [Package file hashes](SHA256SUMS)

## Licensing and reuse

- **CC BY 4.0** applies to the author-owned research data, result tables, and figures in `data/`, `world_inputs/`, `results/`, `examples/`, `transcripts/`, and the figure PNGs and PDFs, to the extent Junwon Lee holds the applicable rights.
- **MIT** applies to the author-owned reproduction code, including the Python analysis and figure-generation scripts and their supporting modules.
- **Model responses and third-party material** retain their applicable terms. This includes model-generated passages in transcripts and observations, any third-party content, and the font subsets embedded in the figure PDFs. The full scope, font terms, and provider references are in [LICENSES.txt](LICENSES.txt).

## Provenance

The repository stores the Study 1 main transcript as `transcripts/study1_main.jsonl.gz`. To read its JSONL directly, use `gzip -dc transcripts/study1_main.jsonl.gz`. The release ZIP contains the same transcript as plain JSONL.

Each transcript row identifies one study request. The prompt fields preserve the system and user text, or the complete single prompt for Study 3. Each accepted response preserves the stored normalized research content. A missing original response is represented with null and remains separate from any later successful supplement. Transcripts contain the completed main cohorts and separate supplements. Study 1's interrupted V3 cohort is represented only in the pre-existing matched exploratory analytical view. Provider-level byte-to-score auditing and operational records were retained in the private archive. Public examples include study IDs, complete research prompts, accepted values and provenance hashes so the excerpts can be traced without account envelopes. [Public exclusions](PUBLIC_EXCLUSIONS.md)

Study 3 recomputes private 24-item scores from the frozen generator. Small t-tail probabilities use the registered statistic and degrees of freedom with cancellation-resistant evaluation.
