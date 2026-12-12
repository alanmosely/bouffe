"""Create example files or a new isolated demo library. Never modify an existing library."""

import argparse, copy, json, os
from pathlib import Path


def examples():
    lemon = json.loads(
        (Path(__file__).parent / "examples/recipe.json").read_text(encoding="utf8")
    )
    page = "https://example.org/cuisine/citron"
    source = dict(
        original_url=page,
        author="Bouffe",
        publisher="Example Kitchen",
        method="live",
        title="Citron à la menthe",
        accessed_url=page,
    )
    archived = copy.deepcopy(lemon)
    archived["source"] = dict(
        source,
        method="archive",
        archive_url="https://web.archive.org/web/20200102030405/" + page,
        archive_date="2020-01-02",
        accessed_url="https://web.archive.org/web/20200102030405/" + page,
    )
    archived["recipe"].update(
        title=source["title"],
        language="fr",
        **{"yield": "1 verre"},
        ingredients=[
            {"heading": "Boisson", "items": ["½ citron", "200 ml d’eau gazeuse"]},
            {"heading": "Garniture", "items": ["3 feuilles de menthe"]},
        ],
        steps=[
            {
                "heading": "Préparation",
                "items": ["Presser le citron dans un verre.", "Ajouter l’eau gazeuse."],
            },
            {"heading": "Finition", "items": ["Garnir de menthe."]},
        ]
    )
    note = dict(
        lemon,
        recipe=None,
        record_kind="note",
        source=dict(lemon["source"], title="Friday drinks"),
        reference_or_note="Chill the water before dinner.",
        suggested_tags=["Notes"],
    )
    reference = dict(
        note,
        record_kind="reference",
        source=dict(
            source,
            title="Citrus guide",
            original_url="https://example.org/fruit",
            accessed_url="https://example.org/fruit",
        ),
        reference_or_note="A guide to choosing citrus fruit.",
    )
    partial = dict(
        lemon,
        extraction_status="partial",
        recipe=dict(
            lemon["recipe"],
            title="Mint tea",
            steps=[],
            ingredients=[dict(heading=None, items=["Mint leaves", "Water"])],
        ),
        issues=["No method or quantities given."],
    )
    unavailable = dict(
        lemon,
        source=dict(
            source,
            title="Missing page",
            original_url="https://example.org/absent",
            method="unavailable",
            accessed_url=None,
        ),
        recipe=None,
        extraction_status="unavailable",
        issues=["No page or archived copy was available."],
    )
    return dict(
        recipe=lemon,
        archive=archived,
        note=note,
        reference=reference,
        partial=partial,
        unavailable=unavailable,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("destination", type=Path, help="New directory for the demo")
    args = p.parse_args()
    args.destination.mkdir(exist_ok=False, parents=True)
    os.environ["BOUFFE_DATA"] = str(args.destination.resolve())
    import app

    with app.db() as c:
        for name, candidate in examples().items():
            state = "saved" if candidate["extraction_status"] == "complete" else "draft"
            app.save(c, app.entry(candidate, state))
    print("Created four saved entries and two drafts in", args.destination)
