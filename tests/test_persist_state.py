import unittest
from persist_state import merge_state, timestamp


class PersistStateTests(unittest.TestCase):
    def test_merge_preserves_previous_and_new_notifications(self):
        old = {"offset": 0, "jobs": {"a": {"status": "notified"}}}
        new = {"jobs": {"b": {"status": "notified"}}}
        merged = merge_state(old, new)
        self.assertEqual(set(merged["jobs"]), {"a", "b"})
        self.assertEqual(merged["offset"], 0)

    def test_latest_feed_wins(self):
        old = {"generated_at": "2026-12-06T16:30:00+00:00"}
        new = {"generated_at": "2026-12-06T17:05:00+00:00"}
        self.assertGreater(timestamp(new), timestamp(old))


if __name__ == "__main__":
    unittest.main()
