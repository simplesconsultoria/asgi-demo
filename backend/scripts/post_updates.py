# /// script
# requires-python = ">=3.12"
# dependencies = ["plone-client>=1.0.0a4"]
# ///
"""Post updates to a Breaking News story at a steady pace, for live demos.

Every update goes through plone.restapi, with plone-client, as an editor's
would, so readers with the story open see each one arrive::

    uv run --script scripts/post_updates.py
    uv run --script scripts/post_updates.py --interval 10 --count 5

It posts the updates below in order, one every ``--interval`` seconds, and
stops after the last one (or after ``--count``). Updates whose title the
story already has are skipped, so a second run picks up where the first
stopped. Ctrl-C stops it at once.

The credentials come from ``PLONE_CLIENT_USERNAME`` and
``PLONE_CLIENT_PASSWORD`` (default ``admin``/``admin``), and the site's
URL from ``--url`` or ``PLONE_URL``. Without either, it is the local Docker
stack: ``http://`` plus ``STACK_HOSTNAME``, or this machine's address on the
local network, as ``make stack-start`` uses. The
updates continue the Salamina Sprint story from its third day, based on
the sprint's public notes.
"""

from plone_client import PloneClient
from plone_client.exceptions import PloneClientError

import argparse
import html
import os
import socket
import sys
import time


UPDATES: list[dict[str, str]] = [
    {
        "title": "Back at it",
        "body": "Laptops open again after the standup. The theming "
        "discussion from yesterday goes on this morning.",
        "image": "coding",
    },
    {
        "title": "Contents view under test",
        "body": "Giulia is reviewing and testing Aurora's Contents view. "
        "She found a few bugs and accessibility issues, and is working on them.",
    },
    {
        "title": "Video and audio in Aurora",
        "body": "Matheus is adding video and audio to Aurora, next to his "
        "accordion and grid block pull requests.",
        "image": "typing",
    },
    {
        "title": "Users and groups, in one place",
        "body": "Sabrina is implementing the single users and groups control "
        "panel from Monday's PLIP.",
    },
    {
        "title": "An undo control panel",
        "body": "Giulio is implementing the undo control panel for Aurora.",
    },
    {
        "title": "Links and URLs",
        "body": "Ilaria is working on a CMSUI view to manage links and URLs.",
        "image": "the-office",
    },
    {
        "title": "Filters for the listing block?",
        "body": "Maik is finishing block style settings in the registry, and "
        "wants to discuss whether filters belong in the upstream listing block.",
    },
    {
        "title": "This story, live",
        "body": "Érico is working on Plone ASGI and websockets today. It is "
        "how this update reached your screen without a reload: two backends, "
        "PostgreSQL LISTEN/NOTIFY between them, and a websocket to your browser.",
        "image": "sprint-shirt",
    },
    {
        "title": "A demo site for companies",
        "body": "Philip is writing the Aurora part of the body class feature, "
        "and content for a company use case on the demo site.",
    },
    {
        "title": "Docs, accessible",
        "body": "Mack keeps the Aurora documentation site in step with this "
        "week's merges, and is working on its accessibility.",
    },
    {
        "title": "Spotted on the shelf",
        "body": "Yet another Lego set: a racing car this time.",
        "image": "lego-mclaren",
    },
    {
        "title": "Leftovers",
        "body": "Some of last night's tortellini made it to the office.",
        "image": "tortellini-tray",
    },
    {
        "title": "Dinner at I Tri Scalin",
        "body": "Tonight's dinner is at I Tri Scalin, a traditional "
        "restaurant. Good night from Ferrara.",
    },
]


def image_uids(client: PloneClient, folder: str) -> dict[str, tuple[str, str]]:
    """Map image ids to UIDs and titles, to show them in an update's body.

    :param client: The plone-client client.
    :param folder: The path of the folder holding the images.
    :returns: Image id to ``(UID, title)``; empty when the folder does not exist.
    """
    if not client.content.exists(folder):
        return {}
    return {
        item["@id"].rsplit("/", 1)[-1]: (item["UID"], item["title"])
        for item in client.content.children(
            folder, portal_type="Image", metadata_fields="UID"
        )
    }


def body_html(entry: dict[str, str], uids: dict[str, tuple[str, str]]) -> str:
    """The update's body, with its image first when the site has it.

    The image's title is its alternative text.

    :param entry: An entry from :data:`UPDATES`.
    :param uids: Image id to ``(UID, title)``, from :func:`image_uids`.
    :returns: The body as HTML.
    """
    markup = f"<p>{entry['body']}</p>"
    found = uids.get(entry.get("image", ""))
    if found:
        uid, title = found
        markup = (
            f'<p><img class="image-richtext" alt="{html.escape(title)}" '
            f'src="resolveuid/{uid}/@@images/image/large" /></p>{markup}'
        )
    return markup


def default_url() -> str:
    """The site's URL when ``--url`` is not given.

    ``PLONE_URL`` first, then the local Docker stack, which answers only on
    ``STACK_HOSTNAME``: by default the address of the interface that holds the
    default route, found by asking the system which source address a UDP
    socket would use. Nothing is sent.

    :returns: The URL.
    """
    if url := os.environ.get("PLONE_URL"):
        return url
    host = os.environ.get("STACK_HOSTNAME")
    if not host:
        try:
            with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
                probe.connect(("192.0.2.1", 80))
                host = probe.getsockname()[0]
        except OSError:
            host = "localhost"
    return f"http://{host}"


def parse_args(argv: list[str]) -> argparse.Namespace:
    """
    :param argv: The command-line arguments.
    :returns: The parsed options.
    """
    parser = argparse.ArgumentParser(
        description="Post updates to a Breaking News story at a steady pace."
    )
    parser.add_argument(
        "--url",
        default=default_url(),
        help="the site's URL (default: %(default)s)",
    )
    parser.add_argument(
        "--story",
        default="salamina-sprint-2026",
        help="the story's path (default: %(default)s)",
    )
    parser.add_argument(
        "--images",
        default="images/salamina-sprint-2026",
        help="the images folder (default: %(default)s)",
    )
    parser.add_argument(
        "--interval",
        type=float,
        default=20,
        help="seconds between updates (default: %(default)s)",
    )
    parser.add_argument(
        "--count",
        type=int,
        default=len(UPDATES),
        help="how many updates to post (default: all %(default)s)",
    )
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    """Post the updates the story does not have yet, one per interval.

    :param argv: The command-line arguments.
    :returns: The exit status.
    """
    args = parse_args(argv)
    with PloneClient(
        args.url,
        username=os.environ.get("PLONE_CLIENT_USERNAME", "admin"),
        password=os.environ.get("PLONE_CLIENT_PASSWORD", "admin"),
    ) as client:
        uids = image_uids(client, args.images)
        posted = {
            item["title"]
            for item in client.content.children(
                args.story, portal_type="BreakingNewsUpdate"
            )
        }
        entries = [entry for entry in UPDATES if entry["title"] not in posted]
        if not entries:
            print(f"{args.story} already has every update.")
        else:
            print(f"{args.story}: {len(entries)} updates left to post.", flush=True)
        entries = entries[: max(args.count, 0)]
        for position, entry in enumerate(entries, start=1):
            if position > 1:
                time.sleep(args.interval)
            update = client.content.create(
                args.story,
                "BreakingNewsUpdate",
                title=entry["title"],
                body={
                    "data": body_html(entry, uids),
                    "content-type": "text/html",
                    "encoding": "utf-8",
                },
            )
            print(
                f"[{position}/{len(entries)}] {entry['title']}: {update['@id']}",
                flush=True,
            )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except KeyboardInterrupt:
        sys.exit(130)
    except PloneClientError as error:
        print(error, file=sys.stderr)
        sys.exit(1)
