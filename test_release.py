import json
from io import BytesIO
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
            zenodo = json.loads(Path('.zenodo.json').read_text())
            self.assertEqual(zenodo['upload_type'], 'dataset')
            self.assertEqual(zenodo['creators'], [{'name': 'Kogut, Martin'}])
            self.assertIn('Martin Kogut', (Path(temp) / 'release.md').read_text())
            self.assertIn('Martin Kogut', (Path(temp) / 'notebook/analysis.ipynb').read_text())

    def test_verify_public_files_and_reject_stale_versions(self):
        ids = dict(KAGGLE_DATASET_ID='example/hardware-data', HF_REPO_ID='example/llm')
        with tempfile.TemporaryDirectory() as temp, patch.object(release, 'OUT', Path(temp)), patch.dict(release.os.environ, ids):
            release.package()
            with patch.object(release, 'public_file', return_value=(Path(temp) / 'kaggle.zip').read_bytes()):
                release.verify_kaggle()
            old = BytesIO()
            with ZipFile(old, 'w') as archive:
                for name in release.CSV:
                    archive.writestr(name, b'old' if name == 'models.csv' else self.files[name])
            with patch.object(release, 'public_file', return_value=old.getvalue()):
                with self.assertRaisesRegex(ValueError, 'Kaggle mismatch for models.csv'):
                    release.verify_kaggle()
            def read(url):
                return (Path(temp) / 'huggingface' / url.split('/')[-1]).read_bytes()
            with patch.object(release, 'public_file', side_effect=read):
                release.verify_hub()
            with patch.object(release, 'public_file', return_value=b'old'):
                with self.assertRaisesRegex(ValueError, 'Hugging Face mismatch'):
                    release.verify_hub()

    def test_eventual_visibility_and_bounded_retries(self):
        with patch.object(release.time, 'sleep') as sleep:
            check = unittest.mock.Mock(side_effect=[ValueError('not ready'), None])
            release.verify_public(check)
            sleep.assert_called_once_with(15)
            check = unittest.mock.Mock(side_effect=OSError('unavailable'))
            with self.assertRaises(OSError):
                release.verify_public(check)
            self.assertEqual(check.call_count, 5)
