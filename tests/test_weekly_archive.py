import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from tempfile import TemporaryDirectory
from main import export_instagram_jobs

class ArchiveTests(unittest.TestCase):
    def test_retention_and_no_reappearance(self):
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        job = dict(id='a', company='A', title='Engineer', location='India',
                   url='https://example.com/a', experience='2 years', salary='Unknown', skills=[])
        with TemporaryDirectory() as directory:
            path = Path(directory)/'feed.json'
            export_instagram_jobs([job], path, now)
            export_instagram_jobs([], path, now + timedelta(days=6))
            self.assertEqual(len(json.loads(path.read_text())['jobs']), 1)
            export_instagram_jobs([job], path, now + timedelta(days=7))
            self.assertEqual(json.loads(path.read_text())['jobs'], [])
    def test_all_roles_exported(self):
        now = datetime(2026, 12, 1, tzinfo=timezone.utc)
        jobs = [dict(id=str(i), company='A', title='Engineer', location='India',
                     url=f'https://example.com/{i}', experience='2 years', salary='Unknown', skills=[]) for i in range(60)]
        with TemporaryDirectory() as directory:
            path = Path(directory)/'feed.json'
            export_instagram_jobs(jobs, path, now)
            self.assertEqual(len(json.loads(path.read_text())['jobs']), 60)
