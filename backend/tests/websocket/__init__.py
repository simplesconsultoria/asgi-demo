"""End-to-end tests of the reader's websocket, against a committed site."""

STORY = {
    "type": "BreakingNews",
    "id": "salamina-sprint-2026",
    "title": "Salamina Sprint 2026",
}

PRIVATE_STORY = {
    "type": "BreakingNews",
    "id": "embargoed",
    "title": "Embargoed story",
}

#: A private section holding a published story: the catalog lets an anonymous
#: reader find the story, and only traversal stops them on the way to it.
PRIVATE_SECTION = {"type": "Document", "id": "newsroom", "title": "Newsroom"}

HIDDEN_STORY = {
    "type": "BreakingNews",
    "id": "draft-coverage",
    "title": "Draft coverage",
}

#: Updates added to the published story, oldest first.
UPDATES = (
    {"id": "first-standup", "title": "The first standup at RedTurtle"},
    {"id": "pasta-workshop", "title": "Pasta workshop tonight"},
)

POLICY_VIOLATION = 1008
