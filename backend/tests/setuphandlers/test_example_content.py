from asgidemo.live.messages import serialize
from asgidemo.setuphandlers.initial import EXAMPLE_CONTENT_FOLDER
from pathlib import Path
from PIL import Image
from plone import api

import ast
import pytest
import re


IMG = re.compile(r"<img\b")
POST_UPDATES = Path(__file__).parents[2] / "scripts" / "post_updates.py"

STORIES = {
    # id: (title, live, number of updates, first update, last update), in UTC
    "axolote-sprint-2026": (
        "Axolote Sprint 2026",
        False,
        8,
        "2026-10-26T15:30:00+00:00",
        "2026-10-30T22:00:00+00:00",
    ),
    "cerrado-sprint-2026": (
        "Cerrado Sprint 2026",
        False,
        8,
        "2026-11-03T12:30:00+00:00",
        "2026-11-06T20:00:00+00:00",
    ),
    "salamina-sprint-2026": (
        "Salamina Sprint 2026",
        True,
        22,
        "2026-11-29T15:24:00+00:00",
        "2026-12-02T08:58:00+00:00",
    ),
}


def post_updates_entries() -> list[dict]:
    """The ``UPDATES`` list of ``scripts/post_updates.py``, without importing it."""
    tree = ast.parse(POST_UPDATES.read_text())
    for node in tree.body:
        if isinstance(node, ast.AnnAssign) and node.target.id == "UPDATES":
            return ast.literal_eval(node.value)
    raise AssertionError("UPDATES not found")


def teaser_uids(blocks: dict) -> list[str]:
    """The UIDs the teasers in ``blocks`` point to, in page order."""
    uids = []
    for block in blocks.values():
        if block["@type"] == "teaser":
            uids.append(block["href"][0]["@id"].split("resolveuid/")[1])
    return uids


class TestSite:
    def test_title(self, portal):
        assert portal.title == "Plone News Network"
        assert api.portal.get_registry_record("plone.site_title") == (
            "Plone News Network"
        )

    def test_front_page_teasers(self, portal):
        """The live story first, then the earlier coverage in a grid."""
        blocks = portal.blocks
        layout = portal.blocks_layout["items"]
        top = [blocks[bid] for bid in layout if blocks[bid]["@type"] == "teaser"]
        assert teaser_uids(dict(enumerate(top))) == [
            portal["salamina-sprint-2026"].UID()
        ]
        grid = next(blocks[b] for b in layout if blocks[b]["@type"] == "gridBlock")
        inner = {bid: grid["blocks"][bid] for bid in grid["blocks_layout"]["items"]}
        assert teaser_uids(inner) == [
            portal["cerrado-sprint-2026"].UID(),
            portal["axolote-sprint-2026"].UID(),
        ]


class TestStories:
    @pytest.mark.parametrize("story_id", STORIES)
    def test_story(self, portal, story_id):
        title, live, count, first, last = STORIES[story_id]
        story = portal[story_id]
        updates = sorted(story.objectValues(), key=lambda update: update.datetime)
        assert story.portal_type == "BreakingNews"
        assert story.title == title
        assert story.live is live
        assert api.content.get_state(story) == "published"
        assert story.image is not None
        assert len(updates) == count
        assert {u.portal_type for u in updates} == {"BreakingNewsUpdate"}
        assert updates[0].datetime.isoformat() == first
        assert updates[-1].datetime.isoformat() == last

    def test_at_most_one_image_per_update(self, updates):
        counts = [len(IMG.findall(update.body.raw)) for update in updates]
        assert max(counts) == 1

    def test_not_every_update_has_an_image(self, updates):
        counts = [len(IMG.findall(update.body.raw)) for update in updates]
        assert 0 < sum(counts) < len(updates)

    def test_images_reach_readers_as_site_paths(self, story, updates):
        """Images are linked by UID, and sent to readers as site paths."""
        with_image = next(u for u in updates if IMG.search(u.body.raw))
        assert "resolveuid/" in with_image.body.raw
        body = serialize(with_image, story)["body"]
        assert re.search(
            r'src="/images/salamina-sprint-2026/[a-z-]+/@@images/image[^"]*"', body
        )


class TestImages:
    def test_one_folder_per_story(self, portal):
        folder = portal["images"]
        assert api.content.get_state(folder) == "published"
        assert sorted(folder.objectIds()) == sorted(STORIES)

    def test_images_are_credited(self, portal):
        images = api.content.find(context=portal["images"], portal_type="Image")
        assert len(images) == 40
        for brain in images:
            image = brain.getObject()
            assert image.rights.startswith("Photo: "), image.absolute_url()

    def test_files_are_small_16_9_jpegs(self):
        """Every picture in the export went through scripts/prepare_photos.py."""
        files = sorted((EXAMPLE_CONTENT_FOLDER / "content").glob("*/image/*"))
        assert len(files) == 43
        for path in files:
            with Image.open(path) as image:
                assert (image.format, image.size) == ("JPEG", (1280, 720)), path
            assert path.stat().st_size < 200 * 1024, path


class TestPostUpdates:
    """scripts/post_updates.py continues the live story."""

    def test_new_titles(self, story):
        titles = {update.title for update in story.objectValues()}
        entries = post_updates_entries()
        assert len(entries) >= 10
        assert not titles & {entry["title"] for entry in entries}

    def test_images_exist(self, portal):
        folder = portal["images"]["salamina-sprint-2026"]
        images = {
            entry["image"] for entry in post_updates_entries() if "image" in entry
        }
        assert images
        assert images <= set(folder.objectIds())
