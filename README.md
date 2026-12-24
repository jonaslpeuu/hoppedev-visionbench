# VisionBench · OpenRouter pilot

[HoppeDev Research](https://research.hoppedev.app) · independent software evaluation

> **Exploratory pilot**, not a final leaderboard. The dataset contains 20 CC0 photographs with source-title labels and predefined aliases. Independent visual adjudication is still required. Models receive the identical published English prompt and image bytes. All measurements are routed through OpenRouter rather than direct provider APIs.

## Reproduce the experiment

1. Review `dataset/sources.json` and the downloaded images and attribution manifest. The importer requires CC0 metadata from Wikimedia Commons and strips EXIF when resizing to a maximum of 384 px. It refuses to benchmark if any file fails license or download verification.
2. Add a private GitHub Actions secret `OPENROUTER_API_KEY` with a total spending ceiling of $0.50. Never commit the key.
3. Run the workflow manually (or its initial setup push). The script checks the key limit, selects vision-capable models based on the live catalog and reserves conservatively before every batch. The internal estimated spending cap is $0.45, with bounded parallelism and no retries. Model fees can vary; the reservation is an estimate, not a billing guarantee.
4. Review `results/pilot.json`, `results/records.jsonl`, catalog snapshot and the image manifest. The workflow publishes only the pilot artifacts. No claim of institutional affiliation, scientific validation or comprehensive model ranking is made.

## Metrics

Accuracy = correct strict JSON responses / all 20 reference-labeled images for a completed model. Normalization uses fixed aliases; invalid output, abstentions, API failures and timeouts count as incorrect. Median/p95 use successful completed API requests only. Cost is provider-reported USD, unknown if any attempt has unreported billing. Incomplete models are not ranked. Include the provider route and exact model identifier. Public source images may occur in training data, labels have not been independently reviewed, and the sample is small and unbalanced. Therefore scores are provisional and not suitable as a general vision performance index.

## License

The image manifest links each source and verifies its CC0 metadata. Resized copies are derived from those sources. The code is made available under MIT; no third-party trademarks are endorsed. Public project contact: research@hoppedev.app.
