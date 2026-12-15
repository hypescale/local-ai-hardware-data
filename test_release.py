import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import release


class ReleaseTests(unittest.TestCase):
    def setUp(self):
        self.files = {name: Path(name).read_bytes() for name in release.FILES}

    def test_incomplete_or_corrupt_snapshot_rejected(self):
        m = release.validate(self.files)
        self.files['fit.csv'] += b'broken'
        with self.assertRaisesRegex(ValueError, 'Checksum'):
            release.validate(self.files)
        m['sha256']['fit.csv'] = sha256(self.files['fit.csv']).hexdigest()
        self.files['metadata.json'] = json.dumps(m).encode()
        with self.assertRaisesRegex(ValueError, 'count'):
            release.validate(self.files)

    def test_version_cannot_change_mid_download(self):
        def fetch(path):
            return b'0' * 40 if path == '/version.txt' else self.files[path.split('/')[-1]]
        with patch.object(release, 'fetch', fetch), self.assertRaisesRegex(ValueError, 'Deployment'):
            release.refresh()

    def test_source_and_mirror_packages(self):
        ids = dict(KAGGLE_DATASET_ID='example/hardware-data', KAGGLE_NOTEBOOK_ID='example/vram-usage',
                   HF_REPO_ID='example/hardware-data')
        with tempfile.TemporaryDirectory() as temp, patch.object(release, 'OUT', Path(temp)), patch.dict(release.os.environ, ids):
            release.package()
            for label in ('kaggle', 'huggingface', 'local-llm-hardware'):
                with ZipFile(Path(temp) / (label + '.zip')) as z:
                    self.assertIsNone(z.testzip())
                    for name in release.CSV:
                        self.assertEqual(self.files[name], z.read(name))
                    if label == 'kaggle':
                        self.assertEqual(set(z.namelist()), set(release.CSV))
                    elif label == 'huggingface':
                        card = z.read('README.md').decode()
                        self.assertEqual(card.count('config_name:'), 4)
                        self.assertIn('license: cc-by-4.0', card)
                        self.assertIn(ids['HF_REPO_ID'], card)
                    else:
                        self.assertIn('analysis.ipynb', z.namelist())
                        self.assertIn('LICENSE', z.namelist())
            metadata = json.loads((Path(temp) / 'kaggle/dataset-metadata.json').read_text())
            self.assertTrue(6 <= len(metadata['title']) <= 50)
            self.assertTrue(20 <= len(metadata['subtitle']) <= 80)
            self.assertEqual(metadata['licenses'], [{'name': 'CC-BY-4.0'}])
            spec = json.loads((Path(temp) / 'notebook/kernel-metadata.json').read_text())
            self.assertEqual(spec['dataset_sources'], [ids['KAGGLE_DATASET_ID']])
            self.assertFalse(spec['enable_internet'])
            self.assertEqual(json.loads(Path('.zenodo.json').read_text())['upload_type'], 'dataset')
