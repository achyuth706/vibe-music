"""
Standalone test for the artist diversity cap in curator().
No API calls, no LLM — patches chat() to return a dummy string.
"""
import sys, unittest
from unittest.mock import patch

# Ensure project root is on the path
sys.path.insert(0, ".")

DUMMY_LINER = "A great playlist."

def _make_track(name, artist, preview=None):
    return {"name": name, "artist": artist, "preview_url": preview, "duration": 200}

def _artist_counts(playlist):
    counts = {}
    for t in playlist:
        k = t["artist"].lower().strip()
        counts[k] = counts.get(k, 0) + 1
    return counts


class TestArtistCap(unittest.TestCase):

    def _run_curator(self, sequenced, candidates=None, fa_rejected=None):
        """Call curator() with a dummy chat() so no network is needed."""
        from agents.nodes import curator
        state = {
            "user_prompt": "test",
            "brief": {"target_length": 12, "tags": ["ambient"], "arc": "calm", "tempo_range": [60, 120]},
            "sequenced": sequenced,
            "candidates": candidates or [],
            "rejected": fa_rejected or [],
            "final_playlist": [],
            "liner_notes": "",
            "scout_iterations": 1,
            "messages": [],
        }
        with patch("agents.nodes.chat", return_value=DUMMY_LINER):
            return curator(state)

    def test_cap_removes_excess_tracks(self):
        """6 C418 + 6 Aphex Twin in sequenced -> max 2 each in final_playlist."""
        sequenced = (
            [_make_track(f"C418 Track {i}", "C418") for i in range(6)]
            + [_make_track(f"Aphex Twin Track {i}", "Aphex Twin") for i in range(6)]
        )
        result = self._run_curator(sequenced)
        fp = result["final_playlist"]
        counts = _artist_counts(fp)
        print(f"\ntest_cap_removes_excess_tracks -> {counts}")
        self.assertLessEqual(counts.get("c418", 0), 2, f"c418 count {counts.get('c418')} > 2")
        self.assertLessEqual(counts.get("aphex twin", 0), 2, f"aphex twin count {counts.get('aphex twin')} > 2")
        self.assertLessEqual(len(fp), 12)

    def test_cap_with_mixed_case_artist(self):
        """Artist comparison must be case-insensitive: 'ARTIST', 'Artist', 'artist' are the same."""
        sequenced = [
            _make_track("Track 1", "ARTIST"),
            _make_track("Track 2", "Artist"),
            _make_track("Track 3", "artist"),
            _make_track("Track 4", "ARTIST"),
        ]
        result = self._run_curator(sequenced)
        fp = result["final_playlist"]
        counts = _artist_counts(fp)
        print(f"\ntest_cap_with_mixed_case_artist -> {counts}")
        total = sum(counts.values())
        self.assertLessEqual(total, 2, f"Should have kept at most 2 total, got {total}")

    def test_cap_with_whitespace_artist(self):
        """'  Boards of Canada  ' and 'Boards of Canada' are the same artist."""
        sequenced = [
            _make_track("Track 1", "Boards of Canada"),
            _make_track("Track 2", "  Boards of Canada  "),
            _make_track("Track 3", "Boards of Canada"),
        ]
        result = self._run_curator(sequenced)
        fp = result["final_playlist"]
        counts = _artist_counts(fp)
        print(f"\ntest_cap_with_whitespace_artist -> {counts}")
        self.assertLessEqual(counts.get("boards of canada", 0), 2)

    def test_backfill_respects_cap(self):
        """Backfill from overflow pool must not push any artist past the cap."""
        # 3 C418 in sequenced (cap cuts one), 4 more C418 in fa_rejected as overflow
        sequenced = [_make_track(f"C418 Track {i}", "C418") for i in range(3)]
        # Add enough other artists to fill target through sequenced first
        for i in range(3):
            sequenced.append(_make_track(f"Tycho Track {i}", "Tycho"))

        fa_rejected = [
            {**_make_track(f"C418 Overflow {i}", "C418"), "reject_reason": "overflow: pool exceeded target"}
            for i in range(4)
        ]
        result = self._run_curator(sequenced, fa_rejected=fa_rejected)
        fp = result["final_playlist"]
        counts = _artist_counts(fp)
        print(f"\ntest_backfill_respects_cap -> {counts}")
        self.assertLessEqual(counts.get("c418", 0), 2, f"backfill pushed c418 to {counts.get('c418')}")

    def test_diverse_artists_unaffected(self):
        """12 tracks by 12 different artists -> all 12 pass through."""
        sequenced = [_make_track(f"Track", f"Artist {i}") for i in range(12)]
        result = self._run_curator(sequenced)
        fp = result["final_playlist"]
        print(f"\ntest_diverse_artists_unaffected -> {len(fp)} tracks, {len(_artist_counts(fp))} artists")
        self.assertEqual(len(fp), 12)
        for artist, count in _artist_counts(fp).items():
            self.assertEqual(count, 1, f"{artist} appears {count} times")

    def test_no_violations_in_final_playlist(self):
        """Comprehensive: realistic mix of artists, no violations allowed."""
        sequenced = (
            [_make_track(f"C418-{i}", "c418") for i in range(5)]
            + [_make_track(f"AT-{i}", "Aphex Twin") for i in range(5)]
            + [_make_track(f"BOC-{i}", "Boards of Canada") for i in range(2)]
        )
        result = self._run_curator(sequenced)
        fp = result["final_playlist"]
        counts = _artist_counts(fp)
        print(f"\ntest_no_violations_in_final_playlist -> {counts}")
        for artist, count in counts.items():
            self.assertLessEqual(count, 2, f"VIOLATION: {artist} appears {count} times")


if __name__ == "__main__":
    unittest.main(verbosity=2)
