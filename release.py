"""Validate and package the public BuyAIHardware release. Run from the repository root."""
import csv
from hashlib import sha256
from io import BytesIO, StringIO
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.request import Request, urlopen
from zipfile import BadZipFile, ZipFile, ZIP_DEFLATED

SITE = 'https://buyaihardware.com'
CSV = {'fit.csv': 'fitRows', 'hardware.csv': 'hardware', 'models.csv': 'models', 'vram-fit.csv': 'vramRows'}
TABLES = [*CSV, 'models.json', 'hardware.json']
FILES = [*TABLES, 'metadata.json', 'README.md']
OUT = Path('dist')
LICENSE = 'https://creativecommons.org/licenses/by/4.0/'


def require(value, message):
    if not value:
        raise ValueError(message)


def validate(files):
    m = json.loads(files['metadata.json'])
    require(m['url'] == SITE + '/datasets' and m['license'] == LICENSE, 'Unexpected source or license')
    require(re.fullmatch('[a-f0-9]{16}', m['version']), 'Invalid version')
    require(re.fullmatch('[a-f0-9]{40}', m['commit']), 'Invalid production revision')
    require(m['version'].encode() in files['README.md'], 'Mismatched documentation')
    require(set(m['sha256']) == set(TABLES), 'Unexpected table set')
    for name in TABLES:
        require(sha256(files[name]).hexdigest() == m['sha256'][name], 'Checksum mismatch for ' + name)
    rows = {}
    for name, count in CSV.items():
        rows[name] = list(csv.DictReader(StringIO(files[name].decode())))
        require(len(rows[name]) == m[count] > 0, 'Invalid count for ' + name)
    for table in ('hardware', 'models'):
        raw = json.loads(files[table + '.json'])
        def encode(v):
            return '' if v is None else str(v).lower() if isinstance(v, bool) else str(v)
        require([{k: encode(v) for k, v in r.items()} for r in raw] == rows[table + '.csv'], table + ' CSV and JSON differ')
    devices = {r['id'] for r in rows['hardware.csv']}
    models = {r['slug']: int(r['max_context_tokens']) for r in rows['models.csv']}
    require(len(devices) == m['hardware'] and len(models) == m['models'], 'Duplicate IDs')
    settings = {'Q4_K_M': 8192, 'Q8_0': 32768}
    seen = set()
    for r in rows['fit.csv']:
        key = r['model'], r['hardware'], r['quant']
        require(key not in seen and key[0] in models and key[1] in devices, 'Invalid fit join')
        require(int(r['context_tokens']) == min(settings[key[2]], models[key[0]]), 'Unexpected context')
        require(r['needs_os_setting'] in ('true', 'false') and float(r['memory_needed_gb']) > 0, 'Missing memory data')
        seen.add(key)
    require(len(seen) == len(devices)*len(models)*len(settings), 'Incomplete matrix')
    pairs = {(model, c) for model, limit in models.items() for c in (8192, 32768, 131072) if c <= limit}
    for r in rows['vram-fit.csv']:
        pairs.remove((r['model_slug'], int(r['context_tokens'])))
        require(r['quantization'] == 'Q4_K_M' and r['users'] == '1' and r['kv_precision'] == 'F16', 'VRAM assumptions changed')
        for gb in (16, 24, 32):
            fits = r[f'fit_{gb}gb'] in ('fits', 'tight')
            require(fits == (int(r['estimated_bytes']) <= gb * 2**30), 'Invalid VRAM status')
    require(not pairs, 'Missing VRAM rows')
    return m


def fetch(path):
    request = Request(SITE + path, headers={
        'User-Agent': 'BuyAIHardware-Data/1.0 (+https://github.com/hypescale/local-ai-hardware-data)',
        'Cache-Control': 'no-cache',
    })
    with urlopen(request, timeout=30) as res:
        require(res.geturl() == SITE + path and res.status == 200, 'Unexpected response for ' + path)
        body = res.read(32 * 1024 * 1024)
        require(len(body) < 32 * 1024 * 1024, 'File too large')
        return body


def public_file(url):
    request = Request(url, headers={'User-Agent': 'BuyAIHardware-Data/1.0', 'Cache-Control': 'no-cache'})
    with urlopen(request, timeout=30) as response:
        body = response.read(32 * 1024 * 1024)
        require(response.status == 200 and len(body) < 32 * 1024 * 1024, 'Invalid mirror response')
        return body


def verify_kaggle():
    dataset = os.environ['KAGGLE_DATASET_ID']
    raw = public_file('https://www.kaggle.com/api/v1/datasets/download/' + dataset)
    with ZipFile(BytesIO(raw)) as archive:
        require(sorted(archive.namelist()) == sorted(CSV), 'Unexpected Kaggle files')
        for name in CSV:
            local = Path(name).read_bytes()
            require(archive.getinfo(name).file_size == len(local) and archive.read(name) == local,
                    'Kaggle mismatch for ' + name)


def run_notebook():
    from kaggle import api
    folder = OUT / 'notebook'
    spec = json.loads((folder / 'kernel-metadata.json').read_text())
    require(spec['id'] == os.environ['KAGGLE_NOTEBOOK_ID'] and
            spec['dataset_sources'] == [os.environ['KAGGLE_DATASET_ID']], 'Wrong notebook or data source')
    result = api.kernels_push(str(folder))
    require(not result.error and not result.invalid_dataset_sources and result.version_number,
            f'Kaggle rejected the notebook or its data source: {result.error}')
    # The latest successful version could still be the previous one.
    version = f"{spec['id']}/{result.version_number}"
    for attempt in range(41):
        if attempt:
            time.sleep(15)
        run = api.kernels_status(version)
        status = run.status.name
        print(version, status)
        if status == 'COMPLETE':
            return
        require(status in ('NEW_SCRIPT', 'QUEUED', 'RUNNING'), f'Notebook {status}: {run.failure_message}')
    raise TimeoutError(f'Kaggle notebook still pending: {version}')


def verify_hub():
    base = 'https://huggingface.co/datasets/' + os.environ['HF_REPO_ID'] + '/resolve/main/'
    for name in [*CSV, 'README.md', 'LICENSE']:
        require(public_file(base + name) == (OUT / 'huggingface' / name).read_bytes(),
                'Hugging Face mismatch for ' + name)


def verify_public(check, attempts=5):
    for attempt in range(attempts):
        try:
            check()
            print('Public mirror verified against the packaged files.')
            return
        except (BadZipFile, OSError, ValueError):
            if attempt == attempts - 1:
                raise
            print('Awaiting public files, retrying in 15 seconds.')
            time.sleep(15)


def refresh():
    revision = fetch('/version.txt').decode().strip()
    incoming = {name: fetch('/data/' + name) for name in FILES}
    m = validate(incoming)
    require(m['commit'] == revision == fetch('/version.txt').decode().strip(), 'Deployment changed during download')
    previous = json.loads(Path('metadata.json').read_text())
    changed = previous.get('version') != m['version']
    if changed or any(previous.get(k) != m.get(k) for k in ('creator', 'archive', 'doi', 'mirrors')) or any(
        Path(n).read_bytes() != incoming[n] for n in FILES if n != 'metadata.json'
    ):
        for name, body in incoming.items():
            Path(name).write_bytes(body)
    print('Validated site revision', revision, 'and dataset', m['version'])
    if 'GITHUB_OUTPUT' in os.environ:
        with open(os.environ['GITHUB_OUTPUT'], 'a') as out:
            print('changed=' + str(changed).lower(), file=out)
            print('version=' + m['version'], file=out)


def package():
    files = {name: Path(name).read_bytes() for name in FILES}
    m = validate(files)
    notebook = Path('analysis.ipynb').read_bytes()
    require(len(json.loads(notebook)['cells']) > 4, 'Missing analysis cells')
    root = OUT
    root.mkdir(exist_ok=True)
    hf = root / 'huggingface'
    kaggle = root / 'kaggle'
    kernel = root / 'notebook'
    for folder in (hf, kaggle, kernel):
        folder.mkdir(exist_ok=True)
    csvs = {n: files[n] for n in CSV}
    license_file = Path('LICENSE').read_bytes()
    configs = ['---', 'license: cc-by-4.0', 'language: [en]', 'pretty_name: "Local LLM Hardware Compatibility and VRAM Requirements"',
               'tags: [tabular, llm, gpu, vram, inference]', 'configs:']
    for name in CSV:
        configs.append('- config_name: ' + name[:-4])
        if name == 'fit.csv':
            configs.append('  default: true')
        configs += ['  data_files:', '  - split: train', '    path: ' + name]
    configs.append('---')
    example = """## Load a table

Each configuration is one complete table. The train split is a file label. There is no prescribed prediction target or evaluation split.

```python
from datasets import load_dataset

rows = load_dataset("REPOSITORY", "fit", split="train")
default_fits = rows.filter(lambda r: r["status"] in ("fits", "tight") and not r["needs_os_setting"])
```

Use the hardware and models configurations for source links and vram-fit to compare memory tiers at a fixed quantization.
"""
    repo = os.getenv('HF_REPO_ID')
    if not repo:
        example = example.replace('"REPOSITORY"', 'input("Hugging Face owner/dataset: ")')
    else:
        require(re.fullmatch(r'[\w.-]+/[\w.-]+', repo), 'Invalid Hub ID')
        example = example.replace('REPOSITORY', repo)
    card = '\n'.join(configs) + '\n\n' + files['README.md'].decode() + '\n' + example
    hf_files = {**csvs, 'README.md': card.encode(), 'LICENSE': license_file}
    for folder, contents in ((hf, hf_files), (kaggle, csvs), (kernel, {'analysis.ipynb': notebook})):
        for name, body in contents.items():
            (folder / name).write_bytes(body)
    title = 'Local LLM Hardware Compatibility and VRAM'
    description = """Which models fit into 16, 24 or 32 GB at 8K and 128K? Explore the cost of longer prompts, compare GPUs by list price or test an upgrade from an RTX 3090. Use vram-fit.csv to vary context at fixed quantization. Use fit.csv for individual computers.

""" + files['README.md'].decode().split('\n', 2)[2].replace('## Choose a file', '## Files')
    (root / 'kaggle-description.md').write_text(description)
    kaggle_id = os.getenv('KAGGLE_DATASET_ID')
    notebook_id = os.getenv('KAGGLE_NOTEBOOK_ID')
    if kaggle_id:
        require(re.fullmatch(r'[\w.-]+/[\w.-]+', kaggle_id), 'Invalid Kaggle ID')
        metadata = dict(id=kaggle_id, title=title, subtitle='Model fit, context costs, GPU specifications and list prices for local inference',
                        licenses=[{'name': 'CC-BY-4.0'}], description=description)
        (kaggle / 'dataset-metadata.json').write_text(json.dumps(metadata, indent=2))
        if notebook_id:
            require(re.fullmatch(r'[\w.-]+/[\w.-]+', notebook_id), 'Invalid notebook ID')
            spec = dict(id=notebook_id, title='How much VRAM do local LLMs need?', code_file='analysis.ipynb',
                        language='python', kernel_type='notebook', is_private=False, enable_gpu=False,
                        enable_internet=False, dataset_sources=[kaggle_id])
            (kernel / 'kernel-metadata.json').write_text(json.dumps(spec, indent=2))
    archive = {**files, 'analysis.ipynb': notebook, 'LICENSE': license_file}
    for label, contents in (('local-llm-hardware', archive), ('huggingface', hf_files), ('kaggle', csvs)):
        with ZipFile(root / (label + '.zip'), 'w', compression=ZIP_DEFLATED) as z:
            for name, body in contents.items():
                z.writestr(name, body)
    notes = f"""**{m['models']} models · {m['hardware']} devices · {m['fitRows']:,} fit estimates · {m['vramRows']} tier comparisons**

By [Martin Kogut]({SITE}/about/martin-kogut) · [Zenodo archive](https://doi.org/10.5281/zenodo.25241336)

Download **local-llm-hardware.zip** for all tables, checksums and the offline notebook. The Kaggle and Hugging Face archives contain the same four CSVs packaged for import.

[Dataset and attribution]({SITE}/datasets) · [Methodology]({SITE}/methodology) · [Calculator]({SITE}/tools/vram-calculator) · [CC BY 4.0]({LICENSE})

Memory and speed are estimates. Compare Q4_K_M at a fixed context and exclude rows requiring OS changes when evaluating default settings.
"""
    (root / 'release.md').write_text(notes)
    print('Packaged', m['version'], 'in', root)


if __name__ == '__main__':
    {'refresh': refresh, 'package': package,
     'verify-hub': lambda: verify_public(verify_hub),
     'run-notebook': run_notebook,
     'verify-kaggle': lambda: verify_public(verify_kaggle, attempts=13)}[sys.argv[1]]()
