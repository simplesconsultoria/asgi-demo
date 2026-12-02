from collections.abc import Generator
from plone import api
from plone.app.testing import applyProfile
from Products.CMFPlone.Portal import PloneSite

import pytest


@pytest.fixture(scope="class")
def portal(portal_class) -> Generator[PloneSite]:
    """Yield the class-scoped Plone site, with the example content imported."""
    with api.env.adopt_roles(["Manager"]):
        applyProfile(portal_class, "asgidemo:initial")
    yield portal_class


@pytest.fixture
def story(portal):
    """The live story."""
    return portal["salamina-sprint-2026"]


@pytest.fixture
def updates(story) -> list:
    """The live story's updates, oldest first."""
    return sorted(story.objectValues(), key=lambda update: update.datetime)
