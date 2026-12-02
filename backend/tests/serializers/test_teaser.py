from asgidemo.serializers import teaser
from plone.app.testing import setRoles
from plone.app.testing import TEST_USER_ID
from plone.restapi.interfaces import ISerializeToJson
from plone.restapi.serializer import blocks
from zope.component import getMultiAdapter

import pytest


@pytest.fixture(autouse=True)
def manager(portal):
    """Search as a Manager: the catalog filters on the user's global roles.

    The ``portal`` marker's ``roles`` and ``api.env.adopt_roles`` do not
    change what ``user.getRoles()`` returns, which the catalog's
    ``allowedRolesAndUsers`` filter uses.
    """
    setRoles(portal, TEST_USER_ID, ["Manager"])


@pytest.fixture
def doc(portal):
    return portal.doc1


@pytest.fixture
def lookups(monkeypatch) -> list:
    """Record the URLs handed on to plone.restapi's own ``url_to_brain``."""
    calls = []
    original = teaser._original_url_to_brain

    def spy(url):
        calls.append(url)
        return original(url)

    monkeypatch.setattr(teaser, "_original_url_to_brain", spy)
    return calls


@pytest.mark.portal(
    content=[{"type": "Document", "id": "doc1", "title": "A document"}],
)
class TestUrlToBrain:
    def test_patch_is_applied(self):
        assert blocks.url_to_brain is teaser.url_to_brain

    def test_resolveuid(self, doc):
        brain = teaser.url_to_brain(f"resolveuid/{doc.UID()}")
        assert brain.getURL() == doc.absolute_url()

    def test_absolute_url_in_the_portal(self, doc, lookups):
        brain = teaser.url_to_brain(doc.absolute_url())
        assert brain.getURL() == doc.absolute_url()
        assert lookups == ["/doc1"]

    def test_portal_url(self, portal, lookups):
        teaser.url_to_brain(portal.absolute_url())
        assert lookups == [""]

    @pytest.mark.parametrize(
        "url",
        [
            "https://plone.org/news",
            "http://nohost/plone-other/doc1",
        ],
    )
    def test_absolute_url_elsewhere(self, url, lookups):
        """No catalog query: plone.pgcatalog rejects the path it would build."""
        assert teaser.url_to_brain(url) is None
        assert lookups == []

    def test_site_root_teaser(self, portal, doc, http_request):
        """The site root serializes its teasers twice; both passes resolve."""
        portal.blocks = {
            "teaser": {
                "@type": "teaser",
                "overwrite": False,
                "href": [{"@id": f"resolveuid/{doc.UID()}"}],
            }
        }
        portal.blocks_layout = {"items": ["teaser"]}
        result = getMultiAdapter((portal, http_request), ISerializeToJson)()
        href = result["blocks"]["teaser"]["href"][0]
        assert href["@id"] == doc.absolute_url()
        assert href["title"] == "A document"
