# VisionBench · OpenRouter pilot

[HoppeDev Research](https://research.hoppedev.app) · independent software evaluation

> **Exploratory pilot completed December 24, 2026.** The dataset contains 20 CC0 photographs with source-title labels and predefined aliases. Independent visual adjudication is still required. Models receive the identical published English prompt and image bytes. All measurements are routed through OpenRouter rather than direct provider APIs.

## Pilot results · December 24, 2026

| Images | Configurations attempted | API requests | Configurations with responses | Zero failure batches |
|---:|---:|---:|---:|---:|
| 20 | 30 | 600 | 16 | 7 |

**277 requests produced a completed API response.** Provider-reported spend: **$0.00878879** (only attempts with reported costs); $0.1061 was conservatively reserved for unreported attempts, not billed spend. 14 configurations provided no completed responses and are excluded from the ranking. Scores use all 20 attempted images as denominator for each included configuration.

| Model (OpenRouter) | Accuracy | Failure rate | USD / 1k images | Median ms | p95 ms |
|---|---:|---:|---:|---:|---:|
| Tencent: Hy4 flash | 85% | 0% | 0.0171 | 799.0 | 982 |
| Google: Gemma 4 26B A4B  (TEE) | 85% | 0% | 0.0203 | 819.5 | 1075 |
| Qwen: Qwen3.7 Flash | 85% | 0% | 0.0269 | 1130.0 | 1330 |
| Qwen: Qwen4 35B A3B (TEE) | 85% | 0% | 0.0276 | 880.0 | 1068 |
| Tencent: Hy4.1 flash | 85% | 0% | 0.0298 | 2886.0 | 3612 |
| DeepSeek: DeepSeek Flash Latest | 80% | 0% | 0.0176 | 1056.5 | 1928 |
| DeepSeek: DeepSeek V4.1 Flash 1214 | 80% | 0% | 0.0183 | 780.5 | 1120 |
| Google: Gemma 3 4B | 80% | 5% | 0.0246 | 614.5 | 718 |
| Thinking Machines: Inkling 2 Mini (TEE) | 75% | 5% | 0.0872 | 2875.0 | 4125 |
| Qwen: Qwen4 35B A3B | 65% | 20% | — | 1266.0 | 6467 |
| Thinking Machines: Inkling 2 Mini | 45% | 40% | 0.0285 | 2722.0 | 8223 |
| Google: Gemma 4 26B A4B  (free) | 40% | 50% | — | 2318.5 | 2602 |
| Google: Gemma 3 12B | 30% | 70% | 0.0378 | 1004.0 | 1721 |
| Amazon: Nova Lite 1.0 | 25% | 70% | 0.0714 | 771.0 | 1062 |
| ScaleDown: Summarize | 25% | 65% | — | 11405.5 | 14284 |
| Google: Gemma 4 31B (free) | 5% | 95% | — | 13179.0 | 13179 |

[Raw records](results/records.jsonl) · [Full result JSON and failed configurations](results/pilot.json) · [Catalog snapshot](results/catalog.json) · [Verified image manifest](dataset/manifest.json) · [Exact prompt](prompt.txt)

### Dataset preview

[![vb-001 — computer mouse](dataset/images/vb-001.jpg)](https://commons.wikimedia.org/wiki/File:TG_Computer_Mouse.jpg) [![vb-002 — keyboard](dataset/images/vb-002.jpg)](https://commons.wikimedia.org/wiki/File:Black_Computer_keyboard.jpg) [![vb-003 — cucumber](dataset/images/vb-003.jpg)](https://commons.wikimedia.org/wiki/File:Cucumber_fresh_from_harvest.jpg) [![vb-004 — scissors](dataset/images/vb-004.jpg)](https://commons.wikimedia.org/wiki/File:Scissors_-_public_domain_01.jpg) [![vb-005 — spoon](dataset/images/vb-005.jpg)](https://commons.wikimedia.org/wiki/File:Essl%C3%B6ffel_und_Teel%C3%B6ffel.JPG) [![vb-006 — apple](dataset/images/vb-006.jpg)](https://commons.wikimedia.org/wiki/File:Apple_fruit_in_illorin.jpg) [![vb-007 — banana](dataset/images/vb-007.jpg)](https://commons.wikimedia.org/wiki/File:Ripe-bananas.jpg) [![vb-008 — carrot](dataset/images/vb-008.jpg)](https://commons.wikimedia.org/wiki/File:Fresh_orange_carrots.jpg) [![vb-009 — screwdriver](dataset/images/vb-009.jpg)](https://commons.wikimedia.org/wiki/File:Screwdriver_Phillips.jpg) [![vb-010 — calculator](dataset/images/vb-010.jpg)](https://commons.wikimedia.org/wiki/File:Calculator-TI-30XA-rev2015.jpg) [![vb-011 — toothbrush](dataset/images/vb-011.jpg)](https://commons.wikimedia.org/wiki/File:Toothbrush.jpg) [![vb-012 — umbrella](dataset/images/vb-012.jpg)](https://commons.wikimedia.org/wiki/File:Abstract_photography_umbrella.jpg) [![vb-013 — computer](dataset/images/vb-013.jpg)](https://commons.wikimedia.org/wiki/File:Computer.jpg) [![vb-014 — computer mouse](dataset/images/vb-014.jpg)](https://commons.wikimedia.org/wiki/File:ComputerMouseCloseup.jpg) [![vb-015 — keyboard](dataset/images/vb-015.jpg)](https://commons.wikimedia.org/wiki/File:Keyboard_BTC.jpg) [![vb-016 — banana](dataset/images/vb-016.jpg)](https://commons.wikimedia.org/wiki/File:Bunch_of_bananna.jpg) [![vb-017 — calculator](dataset/images/vb-017.jpg)](https://commons.wikimedia.org/wiki/File:Deli_calculator.jpg) [![vb-018 — apple](dataset/images/vb-018.jpg)](https://commons.wikimedia.org/wiki/File:Jonagold_(apple)_1.jpg) [![vb-019 — screwdriver](dataset/images/vb-019.jpg)](https://commons.wikimedia.org/wiki/File:L-shaped_screwdriver.jpg) [![vb-020 — keyboard](dataset/images/vb-020.jpg)](https://commons.wikimedia.org/wiki/File:GamingKeyboard.jpg)

### Interpretation

A post-run visual inspection confirms object diversity but also highlights label problems, e.g. vb-013 depicts a laptop while the initial alias list omits "laptop". No aliases have been changed after seeing the results. The primary metric is an exploratory endpoint-reliability and recognition score, not pure model ability: HTTP errors count as incorrect. The raw report includes 14 entirely unavailable configurations (including several batch endpoints). Future evaluations should exclude batch-only/noninteractive endpoints during discovery, validate the image labels before scoring, enlarge the sample, and repeat the experiment. No costs, scores, or provider routes have been inferred when absent.

## Reproduce the experiment

1. Review `dataset/sources.json` and the downloaded images and attribution manifest. The importer requires CC0 metadata from Wikimedia Commons and strips EXIF when resizing to a maximum of 384 px. It refuses to benchmark if any file fails license or download verification.
2. Add a private GitHub Actions secret `OPENROUTER_API_KEY` with a total spending ceiling of $0.50. Never commit the key.
3. Run the workflow manually (or its initial setup push). The script checks the key limit, selects vision-capable models based on the live catalog and reserves conservatively before every batch. The internal estimated spending cap is $0.45, with bounded parallelism and no retries. Model fees can vary; the reservation is an estimate, not a billing guarantee.
4. Review `results/pilot.json`, `results/records.jsonl`, catalog snapshot and the image manifest. The workflow publishes only the pilot artifacts. No claim of institutional affiliation, scientific validation or comprehensive model ranking is made.

## Metrics

Accuracy = correct strict JSON responses / all 20 reference-labeled images for a completed model. Normalization uses fixed aliases; invalid output, abstentions, API failures and timeouts count as incorrect. Median/p95 use successful completed API requests only. Cost is provider-reported USD, unknown if any attempt has unreported billing. Incomplete models are not ranked. Include the provider route and exact model identifier. Public source images may occur in training data, labels have not been independently reviewed, and the sample is small and unbalanced. Therefore scores are provisional and not suitable as a general vision performance index.

## License

The image manifest links each source and verifies its CC0 metadata. Resized copies are derived from those sources. The code is made available under MIT; no third-party trademarks are endorsed. Public project contact: research@hoppedev.app.
