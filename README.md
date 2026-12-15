# Local LLM Hardware Compatibility & VRAM Requirements

Compare 28 local language models across 66 GPUs and computers. Download 3,696 fit estimates, speed ranges where available and VRAM comparisons at 8K, 32K and 128K.

By [Martin Kogut](https://buyaihardware.com/about/martin-kogut) · [BuyAIHardware](https://buyaihardware.com/datasets) · version `3e83b00943367dc6`

[Python notebook](https://github.com/hypescale/local-ai-hardware-data/blob/main/analysis.ipynb) · [Zenodo archive](https://doi.org/10.5281/zenodo.25241336) · [Hugging Face](https://huggingface.co/datasets/hypescale/local-llm-hardware) · [Kaggle](https://www.kaggle.com/datasets/martinkogut/local-llm-hardware-compatibility-and-vram)

## Choose a file

| Table | Rows | Contents |
| --- | ---: | --- |
| [fit.csv](https://buyaihardware.com/data/fit.csv) | 3696 | Model, device, quantization, context, memory breakdown, fit and estimated single-user decode speed where available. |
| [hardware.csv](https://buyaihardware.com/data/hardware.csv) | 66 | GPU and computer specifications, memory limits, bandwidth, manufacturer list prices in USD and sources. |
| [models.csv](https://buyaihardware.com/data/models.csv) | 28 | Total and active parameters, attention type, maximum context, model license and configuration source. |
| [vram-fit.csv](https://buyaihardware.com/data/vram-fit.csv) | 80 | [16, 24 and 32 GB comparisons](https://buyaihardware.com/vram) at three context lengths with Q4_K_M weights. Unsupported contexts are omitted. |

Use the bundled files for the exact snapshot. The links above point to the latest data. Join `fit.hardware` to `hardware.id` and both `fit.model` and `vram-fit.model_slug` to `models.slug`. The [GitHub repository](https://github.com/hypescale/local-ai-hardware-data) also has JSON versions of hardware and models, and metadata with SHA-256 checksums.

## Reading the estimates

- `fit.csv` pairs Q4_K_M with 8,192 tokens and Q8_0 with 32,768 tokens. The context is capped at the model maximum. Use `vram-fit.csv` to isolate the effect of context length.
- Each estimate assumes one user, F16 KV cache, weights and 1 GiB runtime overhead. GB memory columns use 2³⁰ bytes and are rounded. Status uses unrounded values. See the [formulas and limitations](https://buyaihardware.com/methodology) or try the [VRAM calculator](https://buyaihardware.com/tools/vram-calculator).
- Count `fits` and `tight` for full residency. Tight means less than 10% spare memory or a required OS change. For factory settings also require `needs_os_setting=false`. On affected Macs compare `default_gpu_memory_gb` with `gpu_usable_memory_gb`. The other outcomes are `needs-offload` and `does-not-fit`.
- Speed is a bandwidth estimate. The ranges use 50–80% of the theoretical ceiling for dense models and 15–35% for mixture-of-experts models. Blank speed values indicate unavailable estimates, including contexts above 8,192 tokens, missing bandwidth or offload.
- Blank cells indicate missing or inapplicable values. Only prices marked `launch` identify launch prices. Manufacturer list prices come from different dates and exclude resale and live retail offers.

## Attribution and corrections

Martin Kogut. *Local LLM Hardware Compatibility & VRAM Requirements*. Version `3e83b00943367dc6`. Zenodo. [https://doi.org/10.5281/zenodo.25241337](https://doi.org/10.5281/zenodo.25241337)

The compilation and estimates are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Credit Martin Kogut and BuyAIHardware, link to the license and indicate changes. The model license field applies to each model separately. This release excludes model weights, reviewer measurements, images and affiliate links.

[Report a correction](https://github.com/hypescale/local-ai-hardware-data/issues) with the row identifier and a source link.
