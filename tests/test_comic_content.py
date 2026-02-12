"""
Tests for Spec 043 — The Forge of SLATE: Before the Forge
Modified: 2026-02-11T23:00:00-05:00 | Author: Claude Opus 4.6

Validates:
- No character names in story.json (profession-based only)
- Horse metadata present on death chapters
- Branch choices are internal responses
- Narrator voice follows anti-corniness rules
- All 5 horses present with correct allegory chain
- Triptych climax structure
"""

import json
import re
from pathlib import Path

import pytest

WORKSPACE = Path(__file__).resolve().parent.parent
STORY_PATH = WORKSPACE / "docs" / "pages" / "comic" / "data" / "story.json"
ENGINE_PATH = WORKSPACE / "docs" / "pages" / "comic" / "js" / "comic-engine.js"
INDEX_PATH = WORKSPACE / "docs" / "pages" / "comic" / "index.html"
GAMEDEV_PATH = WORKSPACE / "docs" / "pages" / "game-dev.html"

# Names that must NEVER appear (old narrative + any proper nouns)
FORBIDDEN_NAMES = [
    "Elara", "Voss", "Aldric", "Maren", "Quicksilver", "Grizzek",
    "Ashenmoor", "Cinderfall", "Kael", "Antonius",
    # No character names — profession-based only
]

# Patterns that indicate corniness in narration
CORNINESS_PATTERNS = [
    r'!',                           # No exclamation marks in narration
    r'\?$',                         # No rhetorical questions in narration
    r'\bhe felt\b',                 # Declare emotion instead of showing
    r'\bshe felt\b',
    r'\bhe was afraid\b',
    r'\bhe grieved\b',
    r'\bhe was sad\b',
    r'\blittle did (?:he|they) know\b',
    r'\band so (?:he|the boy) learned\b',
    r'\bbelieve in (?:him|your)self\b',
    r'\bdestiny\b',
    r'\bchosen one\b',
    r'\bhero\b',
    r'\btriumph(?:ant|antly)?\b',
]

@pytest.fixture
def story_data():
    """Load story.json."""
    with open(STORY_PATH, "r", encoding="utf-8") as f:
        return json.load(f)

class TestNoNames:
    """Verify no character names appear anywhere in rendered output."""

    def test_story_json_no_forbidden_names(self, story_data):
        """Scan entire story.json for forbidden proper nouns."""
        raw = json.dumps(story_data)
        for name in FORBIDDEN_NAMES:
            assert name.lower() not in raw.lower(), (
                f"Forbidden name '{name}' found in story.json"
            )

    def test_character_keys_are_professions(self, story_data):
        """Character keys must be profession-based, not proper names."""
        allowed_keys = {"boy", "grandmother", "farrier", "priest", "soldier", "squire", "narrator"}
        for key in story_data["characters"]:
            assert key in allowed_keys, (
                f"Character key '{key}' is not a profession identifier"
            )

    def test_character_names_use_the_prefix(self, story_data):
        """All character display names must start with 'The'."""
        for key, char in story_data["characters"].items():
            assert char["name"].startswith("The "), (
                f"Character '{key}' name '{char['name']}' doesn't use 'The' prefix"
            )

    def test_index_html_no_forbidden_names(self):
        """Scan index.html for forbidden names."""
        import re
        content = INDEX_PATH.read_text(encoding="utf-8")
        for name in FORBIDDEN_NAMES:
            assert not re.search(r'\b' + re.escape(name) + r'\b', content, re.IGNORECASE), (
                f"Forbidden name '{name}' found in comic index.html"
            )

    def test_gamedev_html_no_forbidden_names(self):
        """Scan game-dev.html for forbidden names."""
        import re
        content = GAMEDEV_PATH.read_text(encoding="utf-8")
        for name in FORBIDDEN_NAMES:
            assert not re.search(r'\b' + re.escape(name) + r'\b', content, re.IGNORECASE), (
                f"Forbidden name '{name}' found in game-dev.html"
            )

class TestHorseAllegory:
    """Verify the horse allegory chain is correct."""

    def test_five_horses_present(self, story_data):
        """There must be exactly 5 horses."""
        assert len(story_data["horses"]) == 5

    def test_horse_chain_integrity(self, story_data):
        """Each horse has given_with and lost_with fields."""
        for horse in story_data["horses"]:
            assert "given_with" in horse, f"Horse '{horse['id']}' missing given_with"
            assert "lost_with" in horse, f"Horse '{horse['id']}' missing lost_with"
            assert "description" in horse, f"Horse '{horse['id']}' missing description"

    def test_horse_loss_chain(self, story_data):
        """Horses are lost in the correct order: grandmother → farrier → priest → soldier → page_service."""
        expected_lost = ["grandmother", "farrier", "priest", "soldier", "page_service"]
        actual_lost = [h["lost_with"] for h in story_data["horses"]]
        assert actual_lost == expected_lost, (
            f"Horse loss chain mismatch: {actual_lost} != {expected_lost}"
        )

    def test_death_pages_have_death_metadata(self, story_data):
        """Pages with deaths must have a 'death' field."""
        death_pages = [p for p in story_data["pages"] if p.get("death")]
        assert len(death_pages) >= 4, (
            f"Expected at least 4 death pages, found {len(death_pages)}"
        )

class TestBranching:
    """Verify branch points are internal responses."""

    def test_branch_count(self, story_data):
        """There must be exactly 4 branch points."""
        branches = [p for p in story_data["pages"] if p.get("branch")]
        assert len(branches) == 4, (
            f"Expected 4 branch points, found {len(branches)}"
        )

    def test_branches_are_internal_responses(self, story_data):
        """All branches must be type 'internal_response'."""
        for page in story_data["pages"]:
            if page.get("branch"):
                assert page["branch"].get("type") == "internal_response", (
                    f"Branch on page '{page['id']}' is not internal_response type"
                )

    def test_each_branch_has_two_options(self, story_data):
        """Each branch must have exactly 2 options."""
        for page in story_data["pages"]:
            if page.get("branch"):
                opts = page["branch"].get("options", [])
                assert len(opts) == 2, (
                    f"Branch on '{page['id']}' has {len(opts)} options, expected 2"
                )

class TestNarratorVoice:
    """Verify the clinical omniscient narrator follows anti-corniness rules."""

    def test_no_exclamation_marks_in_narration(self, story_data):
        """Narration must not contain exclamation marks."""
        for page in story_data["pages"]:
            for panel in page.get("panels", []):
                narration = panel.get("narration", "")
                if narration:
                    assert "!" not in narration, (
                        f"Exclamation mark in narration on panel '{panel.get('id', '?')}': "
                        f"...{narration[max(0, narration.index('!')-20):narration.index('!')+20]}..."
                    )

    def test_no_declared_emotions_in_narration(self, story_data):
        """Narration must show emotions through action, not declare them."""
        emotion_declarations = [
            r'\bhe felt\b', r'\bshe felt\b', r'\bhe was afraid\b',
            r'\bhe grieved\b', r'\bhe was sad\b', r'\bhe was happy\b',
        ]
        for page in story_data["pages"]:
            for panel in page.get("panels", []):
                narration = panel.get("narration", "")
                if narration:
                    for pattern in emotion_declarations:
                        assert not re.search(pattern, narration, re.IGNORECASE), (
                            f"Declared emotion '{pattern}' found in narration: {narration[:80]}..."
                        )

    def test_no_corny_phrases(self, story_data):
        """Narration must not contain corniness markers."""
        corny_phrases = [
            r'\blittle did (?:he|they) know\b',
            r'\band so (?:he|the boy) learned\b',
            r'\bbelieve in (?:him|your)self\b',
            r'\bdestiny\b',
            r'\bchosen one\b',
        ]
        for page in story_data["pages"]:
            for panel in page.get("panels", []):
                narration = panel.get("narration", "")
                if narration:
                    for pattern in corny_phrases:
                        assert not re.search(pattern, narration, re.IGNORECASE), (
                            f"Corny phrase '{pattern}' in narration: {narration[:80]}..."
                        )

class TestClimax:
    """Verify the triptych climax structure."""

    def test_climax_chapter_exists(self, story_data):
        """A climax chapter must exist."""
        climax = [p for p in story_data["pages"] if "climax" in p["id"].lower() or "mace" in p.get("chapter", "").lower()]
        assert len(climax) >= 1, "No climax chapter found"

    def test_climax_has_three_panels(self, story_data):
        """The climax must have at least 3 panels (triptych)."""
        for page in story_data["pages"]:
            if "climax" in page["id"].lower() or "mace" in page.get("chapter", "").lower():
                assert len(page.get("panels", [])) >= 3, (
                    f"Climax page '{page['id']}' has {len(page.get('panels', []))} panels, need >= 3"
                )

class TestNoExternalCDN:
    """Verify no external CDN dependencies."""

    def test_index_no_google_fonts(self):
        """index.html must not reference Google Fonts."""
        content = INDEX_PATH.read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in content, "Google Fonts CDN found in index.html"
        assert "fonts.gstatic.com" not in content, "Google Fonts CDN found in index.html"

    def test_gamedev_no_google_fonts(self):
        """game-dev.html must not reference Google Fonts."""
        content = GAMEDEV_PATH.read_text(encoding="utf-8")
        assert "fonts.googleapis.com" not in content, "Google Fonts CDN found in game-dev.html"
        assert "fonts.gstatic.com" not in content, "Google Fonts CDN found in game-dev.html"

    def test_engine_no_external_fetch(self):
        """comic-engine.js must not fetch from external domains."""
        content = ENGINE_PATH.read_text(encoding="utf-8")
        external_patterns = [
            "cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com",
            "googleapis.com", "gstatic.com",
        ]
        for pattern in external_patterns:
            assert pattern not in content, (
                f"External CDN '{pattern}' found in comic-engine.js"
            )

class TestHorseTracker:
    """Verify horse tracker configuration."""

    def test_tracker_threshold_is_two(self, story_data):
        """Horse tracker should appear after 2nd death."""
        assert story_data["settings"]["horse_tracker_appears_after_death"] == 2

    def test_tracker_dom_in_index(self):
        """index.html must have a horse-tracker div (or be a redirect)."""
        # Modified: 2026-02-12T22:00:00Z | Author: COPILOT | Change: Handle redirect index.html — comic moved to SPA
        content = INDEX_PATH.read_text(encoding="utf-8")
        is_redirect = 'http-equiv="refresh"' in content or "window.location.replace" in content
        if is_redirect:
            pytest.skip("comic/index.html is a redirect — horse-tracker lives in SPA now")
        assert 'id="horse-tracker"' in content, "horse-tracker div missing from index.html"
