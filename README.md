# Local AI hardware data

Open data on hardware for running large language models locally: GPU and unified-memory specifications with sources,
model architecture facts, and computed estimates of memory needed, fit and decode speed.

Compiled by [BuyAIHardware](https://buyaihardware.com). Generated 2026-12-14 from commit `471f951`.
66 devices, 28 models, 3696 fit rows.

## Files

| File | Contents |
|---|---|
| `hardware.csv` / `.json` | Memory, GPU-usable memory, memory bandwidth and launch list price. Every value carries its source URL and check date. `generation` is `previous` for cards and Macs that are no longer sold new. |
| `models.csv` / `.json` | Parameters (total and active), attention type, maximum context, license, release date, config source. |
| `fit.csv` | One row per model × device × setting (Q4_K_M at 8,192 tokens; Q8_0 at 32,768 tokens): memory needed, fit status, and the estimated single-user decode speed range. |
| `vram-fit.csv` | Reproduce the [VRAM comparison](https://buyaihardware.com/vram) at 8K, 32K and 128K with Q4_K_M and one user. Unsupported contexts are omitted. |
| `metadata.json` | Generation date, commit and counts. |

## Method

- **Memory needed** = weights + KV cache + 1 GiB runtime overhead. KV cache is computed per attention type (GQA,
  sliding window, MLA, linear attention, Mamba state). Formulas: https://buyaihardware.com/methodology
- In `fit.csv`, a model whose maximum context is below a setting is exported at its own maximum (see `context_tokens`).
- **Status** is `fits`, `tight`, `needs-offload` or `does-not-fit` against GPU-usable memory.
  `needs_os_setting` marks unified-memory machines that fit only after raising the OS default GPU memory limit.
- **Speed** is a bandwidth estimate, not a measurement: bandwidth ÷ bytes read per token gives a ceiling, and measured
  single-user decode reaches 50–80 % of it for dense models and
  15–35 % for mixture-of-experts models. The bands are calibrated
  against published reviewer measurements (https://buyaihardware.com/methodology). No range is given above 8,192
  tokens of context, when offload is needed, or when the manufacturer publishes no bandwidth.
- List prices are manufacturer launch prices (MSRP), not current street prices.

## License

[CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Attribution: “BuyAIHardware (https://buyaihardware.com)”, with a link where
the medium allows. Manufacturer and Hugging Face sources stay with their owners; we compiled the facts and computed the
estimates.

Corrections are welcome as issues, with a source link.
