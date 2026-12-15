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
- **Zenodo** · Select the public dataset repository in Zenodo’s GitHub integration to archive future GitHub releases. The repository includes `.zenodo.json` with the dataset type, attribution and license. If enabling after a release, check whether it has been archived before starting a separate deposit. Use one version history and verify the resulting DOI. Never list an unissued DOI.

## Optional automatic mirrors

Configure these Actions variables only for dedicated publisher-owned destinations. Keep tokens in Actions secrets. No destination is inferred from a personal login.

| Service | Repository variables | Authorization |
| --- | --- | --- |
| Hugging Face | HF_REPO_ID as owner/dataset | [Trusted Publisher](https://huggingface.co/docs/hub/en/trusted-publishers) for the dataset |
| Kaggle | KAGGLE_DATASET_ID as owner/dataset and optionally KAGGLE_NOTEBOOK_ID as owner/notebook | KAGGLE_API_TOKEN |

For Hugging Face, use the dataset's Settings → Trusted Publishers. Restrict GitHub Actions to repository `hypescale/local-ai-hardware-data`, branch `main` and workflow `refresh.yml`. Enable the repository variable only after approving that specific publisher. The separate upload job has read access to GitHub contents and requests a short-lived credential scoped to that dataset. It uses the exact verified commit, including any data changes the release job just pushed.

The workflow updates existing destinations after a new GitHub release. Each target must be initialized and reviewed before enabling it. An unset dataset ID skips that service. The Kaggle notebook is public when enabled. The manual retry option resends to all configured services and can create another Kaggle version. Check the destination first. The default manual run keeps already released snapshots unchanged.

## Release verification

Compare the four CSV checksums with the matching metadata file and confirm the notebook runs with those files. Check the live [source page](https://buyaihardware.com/datasets), [calculator](https://buyaihardware.com/tools/vram-calculator) and [methodology](https://buyaihardware.com/methodology). Use the release URL and version when citing a particular analysis.
