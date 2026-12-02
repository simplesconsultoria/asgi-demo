from asgidemo.catalog import uncatalog_non_content

import pytest


# Tools and PAS plugins that plone.pgcatalog's rebuild catalogs (#279).
NOT_CONTENT = ("portal_setup", "acl_users", "acl_users/auto_group")


@pytest.fixture
def catalog(portal):
    return portal.portal_catalog


@pytest.fixture
def catalog_tools(portal, catalog):
    """Catalog tools and plugins, as plone.pgcatalog's rebuild does."""
    site_path = "/".join(portal.getPhysicalPath())
    paths = []
    for name in NOT_CONTENT:
        path = f"{site_path}/{name}"
        catalog.catalog_object(portal.unrestrictedTraverse(path), path)
        paths.append(path)
    return paths


def catalogued(catalog, path: str) -> bool:
    return bool(catalog.unrestrictedSearchResults(path={"query": path, "depth": 0}))


@pytest.mark.portal(
    content=[{"type": "Document", "id": "doc1", "title": "A document"}],
    roles=["Manager"],
)
class TestUncatalogNonContent:
    def test_tool_records_are_catalogued(self, catalog, catalog_tools):
        """The starting point: the records a pgcatalog rebuild leaves."""
        for path in catalog_tools:
            assert catalogued(catalog, path) is True

    def test_removes_tool_records(self, portal, catalog, catalog_tools):
        removed = uncatalog_non_content(portal)
        assert sorted(removed) == sorted(catalog_tools)
        for path in catalog_tools:
            assert catalogued(catalog, path) is False

    def test_keeps_content(self, portal, catalog, catalog_tools):
        uncatalog_non_content(portal)
        assert catalogued(catalog, "/".join(portal.doc1.getPhysicalPath())) is True

    def test_keeps_site_root(self, portal, catalog, catalog_tools):
        site_path = "/".join(portal.getPhysicalPath())
        before = catalogued(catalog, site_path)
        uncatalog_non_content(portal)
        assert catalogued(catalog, site_path) is before

    def test_nothing_to_remove(self, portal):
        assert uncatalog_non_content(portal) == []
