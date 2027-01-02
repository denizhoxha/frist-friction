import datetime
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from pipeline import run_cycle


class ResearchResumeTests(unittest.TestCase):
    def test_digest_and_story_are_draftable(self):
        self.assertTrue(run_cycle.should_draft("story"))
        self.assertTrue(run_cycle.should_draft("digest"))
        self.assertFalse(run_cycle.should_draft("none"))
        self.assertFalse(run_cycle.should_draft("digest", dry=True))

    def test_snapshot_paths_are_tier_specific(self):
        root = Path("/tmp/frist-friction-test")
        self.assertNotEqual(
            run_cycle.research_snapshot_path("free", root),
            run_cycle.research_snapshot_path("paid", root),
        )

    def test_resume_requires_matching_tier_artifact(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            data = root / "data"
            data.mkdir()
            snapshot = data / "research-free-latest.json"
            snapshot.write_text(json.dumps({"verdict": "story"}))
            events = data / "cycle-events.jsonl"
            now = datetime.datetime(2027, 1, 2, tzinfo=datetime.timezone.utc)
            event = {
                "ts": "2027-01-02T10:00:00+00:00",
                "cycle": "free",
                "stage": "research",
                "to": "done",
                "research_file": str(snapshot),
            }
            events.write_text(json.dumps(event) + "\n")
            with patch.object(run_cycle, "ROOT", root):
                self.assertTrue(run_cycle._research_done_for_today(
                    "free", events_path=events, now=now))
                self.assertFalse(run_cycle._research_done_for_today(
                    "paid", events_path=events, now=now))
                event.pop("research_file")
                events.write_text(json.dumps(event) + "\n")
                self.assertFalse(run_cycle._research_done_for_today(
                    "free", events_path=events, now=now))


if __name__ == "__main__":
    unittest.main()
