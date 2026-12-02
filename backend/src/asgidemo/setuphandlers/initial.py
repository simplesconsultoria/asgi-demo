from asgidemo import logger
from pathlib import Path
from plone import api
from plone.exportimport import importers
from Products.GenericSetup.tool import SetupTool


EXAMPLE_CONTENT_FOLDER = Path(__file__).parent / "examplecontent"


def create_example_content(portal_setup: SetupTool):
    """Import the content in the examplecontent folder.

    It holds the whole Plone News Network: the front page, the sprint stories
    with their updates, and their images. Change it on a site, then export it
    again with ``make update-example-content``.

    The import runs in the caller's transaction: plone.exportimport's
    intermediate commits are turned off, so a failed import leaves nothing
    half done, and the profile can be applied in tests.
    """
    portal = api.portal.get()
    importer = importers.get_importer(portal)
    for step in importer.importers.values():
        step.intermediate_commits = False
    for line in importer.import_site(EXAMPLE_CONTENT_FOLDER):
        logger.info(line)
