"""Catalog maintenance for sites on plone.pgcatalog."""

from Acquisition import aq_base
from plone.base.utils import base_hasattr
from plone.base.utils import safe_callable
from Products.CMFPlone.Portal import PloneSite


def _is_content(obj, catalog) -> bool:
    """Return whether Plone's own rebuild would catalog ``obj``.

    The rule of ``CatalogTool.clearFindAndRebuild``: anything with a callable
    ``reindexObject``, except the catalog itself.

    :param obj: The object a catalog record points to.
    :param catalog: The site's ``portal_catalog``.
    :returns: ``True`` if the object belongs in the catalog.
    """
    if obj is None or aq_base(obj) is aq_base(catalog):
        return False
    return base_hasattr(obj, "reindexObject") and safe_callable(obj.reindexObject)


def uncatalog_non_content(site: PloneSite) -> list[str]:
    """Remove the catalog records of objects that are not content.

    plone.pgcatalog's ``clearFindAndRebuild`` catalogs every object below the
    site, portal tools and PAS plugins included (bluedynamics/plone-pgcatalog
    #279). Their records have no ``portal_type``, and serializing them fails,
    for example in the site root's ``items`` for a Manager. Records whose
    object no longer resolves are removed as well.

    :param site: The Plone site whose catalog is cleaned.
    :returns: The paths that were uncatalogued.
    """
    catalog = site.portal_catalog
    site_path = "/".join(site.getPhysicalPath())
    removed = []
    for brain in catalog.unrestrictedSearchResults(path=site_path):
        path = brain.getPath()
        obj = site.unrestrictedTraverse(path, None)
        if not _is_content(obj, catalog):
            catalog.uncatalog_object(path)
            removed.append(path)
    return removed
