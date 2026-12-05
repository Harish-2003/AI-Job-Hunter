import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from main import export_instagram_jobs


class InstagramFeedTests(unittest.TestCase):
    def test_feed_contains_only_grounded_fields(self):
        job = dict(id='abc',company='example',title='Backend Engineer',
                   location='India',url='https://example.com/job',
                   experience='2–4 years (mentioned)',salary='Not disclosed',
                   skills=['Python'],description='Unnecessary description')
        with TemporaryDirectory() as directory:
            path = Path(directory)/'instagram_jobs.json'
            export_instagram_jobs([job], path)
            feed = json.loads(path.read_text(encoding='utf-8'))
            self.assertEqual(feed['jobs'][0]['url'], job['url'])
            self.assertNotIn('description', feed['jobs'][0])
            self.assertEqual(feed['source'], 'AI-Job-Hunter')

    def test_empty_feed_does_not_recycle_old_jobs(self):
        with TemporaryDirectory() as directory:
            path=Path(directory)/'instagram_jobs.json'
            export_instagram_jobs([],path)
            self.assertEqual(json.loads(path.read_text())['jobs'], [])
