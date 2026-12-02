"""Make teaser serialization safe on plone.pgcatalog.

plone.restapi's ``url_to_brain`` looks up a teaser's ``href``. For a URL
without ``resolveuid`` it falls back to a path query built by prefixing the
URL with the site's path, so an absolute URL becomes
``/Plonehttp:/host/page``. ZCatalog finds nothing for such a path;
plone.pgcatalog rejects it with ``ValueError: Invalid path`` and the page
fails to serialize.

Two cases send an absolute URL there:

* A teaser on the site root. Its ``href`` is serialized twice, by
  ``TeaserBlockSerializerRoot`` (``IPloneSiteRoot``) and by
  ``TeaserBlockSerializer`` (``IBlocks``): the first resolves the UID and
  stores the absolute URL, the second looks that URL up.
* A teaser that points to another site.

This module replaces ``url_to_brain`` in ``plone.restapi.serializer.blocks``:
an absolute URL inside the portal is turned into the path relative to it,
any other absolute URL finds nothing. Everything else is passed on.
"""

from plone import api
from plone.restapi.serializer import blocks

import re


_original_url_to_brain = blocks.url_to_brain

_ABSOLUTE = re.compile(r"^[a-z][a-z0-9+.-]*://", re.IGNORECASE)


def url_to_brain(url):
    """Find the catalog brain for a URL, accepting absolute URLs.

    :param url: A teaser ``href``: ``resolveuid/<uid>``, a path relative to
        the portal, or an absolute URL.
    :returns: The brain, or ``None`` if nothing visible is found.
    """
    if url and _ABSOLUTE.match(url) and not blocks.RESOLVE_UID_REGEXP.search(url):
        portal_url = api.portal.get().absolute_url()
        if url != portal_url and not url.startswith(f"{portal_url}/"):
            return None
        url = url[len(portal_url) :]
    return _original_url_to_brain(url)


blocks.url_to_brain = url_to_brain
