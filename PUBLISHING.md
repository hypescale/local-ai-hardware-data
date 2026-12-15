# Publishing the BuyAIHardware data

The website builds a public, allowlisted export from the same model and hardware catalogue as its calculator. This repository snapshots those files, runs the offline analysis and packages the results. Only the files specified by `release.py` enter the archives.

## Routine checks

The [refresh workflow](https://github.com/hypescale/local-ai-hardware-data/actions/workflows/refresh.yml) checks the source daily at 07:47 UTC and supports manual runs on main. It checks the deployed commit before and after the download, compares SHA-256 digests, verifies CSV and JSON parity and checks each join, context and memory tier. An invalid snapshot stops before the repository is updated. Dates and source checks can refresh without generating another release. A new data version triggers the notebook, a commit, and a tagged GitHub release. The GitHub archive is suitable for a Zenodo deposit.

Run the following checks from the repository root with Python 3.12. Use a fresh checkout for packaging. Refresh overwrites managed data files.

```sh
python -m pip install matplotlib==3.9.2
python release.py refresh
python render_notebook.py
python -m unittest -v
python release.py package
```

## Initial publication

- **Hugging Face** · Extract `huggingface.zip` at the root of a dedicated dataset repository. The README configures four separate tables and a loading example. Verify the default fit viewer, each remaining configuration and the CC BY 4.0 badge.
- **Kaggle** · Create a dataset named “Local LLM Hardware Compatibility and VRAM” with the four CSVs in `kaggle.zip`. Use `dist/kaggle-description.md` and CC BY 4.0. Import `analysis.ipynb` as a notebook, attach the published dataset and run all cells without internet. Check both charts and the default GPU memory filter.
- **Zenodo** · Use the [existing archive](https://doi.org/10.5281/zenodo.25241336) and its New version action for subsequent snapshots. Martin Kogut is the creator and BuyAIHardware is the source. The [first version](https://doi.org/10.5281/zenodo.25241337) covers only `3e83b00943367dc6`. After checking a new version's public downloads, add its DOI to the website's `archivedVersions` map. Avoid starting a second version history through a new deposit or GitHub integration.

## Optional automatic mirrors

Configure these Actions variables only for dedicated publisher-owned destinations. Keep tokens in Actions secrets. No destination is inferred from a personal login.

| Service | Repository variables | Authorization |
| --- | --- | --- |
| Hugging Face | `HF_REPO_ID=hypescale/local-llm-hardware` | [Trusted Publisher](https://huggingface.co/docs/hub/en/trusted-publishers) for the dataset |
| Kaggle | `KAGGLE_DATASET_ID=martinkogut/local-llm-hardware-compatibility-and-vram` and optionally `KAGGLE_NOTEBOOK_ID=martinkogut/how-much-vram-do-local-llms-need` | Repository secret `KAGGLE_API_TOKEN` |

For Hugging Face, use the dataset's Settings → Trusted Publishers. Restrict GitHub Actions to repository `hypescale/local-ai-hardware-data`, branch `main` and workflow `refresh.yml`. Enable the repository variable only after approving that specific publisher. The separate upload job has read access to GitHub contents and requests a short-lived credential scoped to that dataset. It uses the exact verified commit, including any data changes the release job just pushed.

After a new release, the two mirrors run independently from the verified revision. An unset dataset ID skips that service. Both jobs compare public downloads against the local package. Only enable the Kaggle notebook ID for a notebook intended to be public.

The default manual run keeps already released snapshots unchanged. Use `retry_huggingface` to sync the card after editorial changes. Use `retry_notebook` to run the public notebook against a verified Kaggle dataset without uploading another version. Use `retry_kaggle` only when a new dataset version is needed. It also runs the notebook if configured.

The Kaggle job checks that its client starts, compares the four anonymous CSV downloads with the release, then waits for the submitted notebook version to reach `COMPLETE`. If a run times out after submission, check that specific version on Kaggle before starting another run.

## Release verification

Compare the four CSV checksums with the matching metadata file and confirm the notebook runs with those files. Check the live [source page](https://buyaihardware.com/datasets), [calculator](https://buyaihardware.com/tools/vram-calculator) and [methodology](https://buyaihardware.com/methodology). Use the release URL and version when citing a particular analysis.
