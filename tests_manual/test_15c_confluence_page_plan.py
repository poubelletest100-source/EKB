from pathlib import Path
import sys
import json
import re
from collections import Counter, defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking


REG_ID = "02013R0575-20260626"

base_dir = (
    Path(config.DATA_PATH)
    / config.INPUTS_FOLDER
    / REG_ID
)

json_path = (
    base_dir
    / "json"
    / f"{REG_ID}.json"
)

data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


# =============================================================================
# OUTILS
# =============================================================================

def canonical_article(value):

    value = str(value or "").strip()

    if not value:
        return None

    if value.upper().startswith(
        "PREAMBLE:"
    ):
        return None

    match = re.fullmatch(
        r"0*(\d+)([A-Za-z]*)",
        value,
    )

    if not match:
        return None

    return (
        str(int(match.group(1)))
        + match.group(2).upper()
    )


def hierarchy_path(metadata):

    values = []

    for i in range(1, 6):

        value = metadata.get(
            f"level {i}"
        )

        if value:

            values.append(
                str(value)
            )

    return tuple(values)


# =============================================================================
# ARTICLES
# =============================================================================

articles = []


for doc in data:

    metadata = doc.get(
        "metadata",
        {}
    )

    article_id = canonical_article(
        metadata.get(
            "Article_number"
        )
    )

    if not article_id:
        continue

    articles.append(
        (
            article_id,
            doc,
        )
    )


print("=" * 120)
print("TEST 15c — PLAN DE PAGES CONFLUENCE")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)


# =============================================================================
# PROFONDEUR SOURCE
# =============================================================================

depth_distribution = Counter()

articles_with_lost_depth = []

prefixes_by_depth = {
    i: set()
    for i in range(
        1,
        6,
    )
}


for article_id, doc in articles:

    metadata = doc.get(
        "metadata",
        {}
    )

    path = hierarchy_path(
        metadata
    )

    depth = len(path)

    depth_distribution[
        depth
    ] += 1


    if depth > 1:

        articles_with_lost_depth.append(
            article_id
        )


    for size in range(
        1,
        len(path) + 1,
    ):

        prefixes_by_depth[
            size
        ].add(
            path[:size]
        )


print()
print("=" * 120)
print("PROFONDEUR HIERARCHIQUE SOURCE")
print("=" * 120)


for depth, count in sorted(
    depth_distribution.items()
):

    print(
        f"Profondeur {depth} :",
        count,
        "article(s)",
    )


print()
print(
    "Articles avec au moins level 2 :",
    len(
        articles_with_lost_depth
    ),
)


print(
    "Part des articles dont la navigation "
    "Confluence perd au moins un niveau :",
    round(
        100
        * len(
            articles_with_lost_depth
        )
        / len(
            articles
        ),
        4,
    ),
    "%",
)


print()
print(
    "Nombre de noeuds hiérarchiques "
    "source distincts par profondeur :"
)


for depth in range(
    1,
    6,
):

    print(
        f"depth {depth} :",
        len(
            prefixes_by_depth[
                depth
            ]
        ),
    )


# =============================================================================
# PROJECTION CONFLUENCE ACTUELLE
#
# publish_regulation :
#
# règlement
#   └── level 1
#         └── Article_Title
# =============================================================================

level1_groups = defaultdict(
    list
)


for article_id, doc in articles:

    metadata = doc.get(
        "metadata",
        {}
    )

    level1 = str(
        metadata.get(
            "level 1",
            "General",
        )
    )

    title = str(
        metadata.get(
            "Article_Title"
        )
        or metadata.get(
            "Article_number"
        )
        or article_id
    )

    level1_groups[
        level1
    ].append(
        {
            "article": article_id,
            "title": title,
            "title_240": title[:240],
            "path": hierarchy_path(
                metadata
            ),
        }
    )


print()
print("=" * 120)
print("PROJECTION CONFLUENCE")
print("=" * 120)

print(
    "Pages level 1 prévues :",
    len(
        level1_groups
    ),
)

print(
    "Pages article prévues :",
    sum(
        len(values)
        for values
        in level1_groups.values()
    ),
)

print(
    "Pages totales sous le règlement "
    "(level1 + articles) :",
    (
        len(
            level1_groups
        )
        + sum(
            len(values)
            for values
            in level1_groups.values()
        )
    ),
)


print()
print(
    "Répartition articles par level 1 :"
)


for level1, values in sorted(
    level1_groups.items()
):

    print(
        repr(level1),
        "->",
        len(values),
        "article(s)",
    )


# =============================================================================
# COLLISIONS DE TITRES ARTICLE SOUS LE MEME PARENT
# =============================================================================

exact_collisions = []

truncation_collisions = []


for level1, values in (
    level1_groups.items()
):

    exact = defaultdict(
        list
    )

    truncated = defaultdict(
        list
    )


    for item in values:

        exact[
            item["title"]
        ].append(
            item["article"]
        )

        truncated[
            item["title_240"]
        ].append(
            (
                item["article"],
                item["title"],
            )
        )


    for title, article_ids in (
        exact.items()
    ):

        if len(
            article_ids
        ) > 1:

            exact_collisions.append(
                (
                    level1,
                    title,
                    article_ids,
                )
            )


    for title_240, items in (
        truncated.items()
    ):

        original_titles = {
            title
            for _, title
            in items
        }

        if (
            len(items) > 1
            and len(
                original_titles
            ) > 1
        ):

            truncation_collisions.append(
                (
                    level1,
                    title_240,
                    items,
                )
            )


print()
print("=" * 120)
print("COLLISIONS TITRES")
print("=" * 120)

print(
    "Collisions Article_Title exactes "
    "sous même level1 :",
    len(
        exact_collisions
    ),
)

print(
    "Collisions créées uniquement "
    "par troncature 240 caractères :",
    len(
        truncation_collisions
    ),
)


for item in exact_collisions[:30]:

    print()
    print(
        "EXACT :",
        item,
    )


for item in truncation_collisions[:30]:

    print()
    print(
        "TRUNCATION :",
        item,
    )


# =============================================================================
# LONGUEURS TITRES
# =============================================================================

long_titles = []


for article_id, doc in articles:

    title = str(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_Title",
            ""
        )
    )

    if len(title) > 240:

        long_titles.append(
            (
                article_id,
                len(title),
                title,
            )
        )


print()
print("=" * 120)
print("TITRES > 240 CARACTERES")
print("=" * 120)

print(
    "Nombre :",
    len(
        long_titles
    ),
)


for item in sorted(
    long_titles,
    key=lambda x: x[1],
    reverse=True,
)[:30]:

    print()
    print(
        "Article :",
        item[0],
    )

    print(
        "Longueur :",
        item[1],
    )

    print(
        "Titre :",
        item[2],
    )

    print(
        "Publié :",
        item[2][:240],
    )


# =============================================================================
# ARTICLE PRESENT DANS PLUSIEURS LEVEL 1 ?
# =============================================================================

article_level1 = defaultdict(
    set
)


# On le fait sur les chunks afin de tester aussi
# une éventuelle incohérence metadata intra-article.

for article_id, doc in articles:

    chunks = chunking.chunk_document(
        doc
    )

    for chunk in chunks:

        level1 = str(
            chunk.get(
                "metadata",
                {}
            ).get(
                "level 1",
                "General",
            )
        )

        article_level1[
            article_id
        ].add(
            level1
        )


multi_level1 = {
    article: values
    for article, values
    in article_level1.items()
    if len(values) > 1
}


print()
print("=" * 120)
print("COHERENCE ARTICLE -> LEVEL 1")
print("=" * 120)

print(
    "Articles associés à plusieurs level1 :",
    len(
        multi_level1
    ),
)


for item in list(
    multi_level1.items()
)[:30]:

    print(item)


# =============================================================================
# EXEMPLES SOURCE -> CONFLUENCE
# =============================================================================

print()
print("=" * 120)
print("EXEMPLES DE PROJECTION")
print("=" * 120)


sample_articles = [
    "1",
    "18",
    "36",
    "92A",
    "224",
    "269A",
    "325W",
    "395",
    "510",
]


for wanted in sample_articles:

    found = next(
        (
            doc
            for article_id, doc
            in articles
            if article_id == wanted
        ),
        None,
    )

    if found is None:
        continue


    metadata = found.get(
        "metadata",
        {}
    )

    path = hierarchy_path(
        metadata
    )

    page_title = str(
        metadata.get(
            "Article_Title"
        )
        or wanted
    )[:240]


    print()
    print("-" * 120)

    print(
        "ARTICLE :",
        wanted,
    )

    print(
        "SOURCE :"
    )

    if path:

        for index, value in enumerate(
            path,
            start=1,
        ):

            print(
                "   "
                * (index - 1)
                + "└── "
                + value
            )

    print(
        "   " * len(path)
        + "└── "
        + page_title
    )


    print()
    print(
        "CONFLUENCE ACTUEL :"
    )

    print(
        "└──",
        metadata.get(
            "level 1",
            "General",
        )
    )

    print(
        "    └──",
        page_title,
    )


# =============================================================================
# HIERARCHIE IGNORÉE PAR LA PROJECTION
# =============================================================================

ignored_nodes = set()


for _, doc in articles:

    path = hierarchy_path(
        doc.get(
            "metadata",
            {}
        )
    )

    for size in range(
        2,
        len(path) + 1,
    ):

        ignored_nodes.add(
            path[:size]
        )


print()
print("=" * 120)
print("NOEUDS STRUCTURELS NON REPRESENTES COMME PAGES")
print("=" * 120)

print(
    "Préfixes hiérarchiques level2..5 "
    "présents dans la source mais ignorés "
    "dans l'arborescence Confluence :",
    len(
        ignored_nodes
    ),
)


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)

print(
    "Pages level1 :",
    len(
        level1_groups
    ),
)

print(
    "Articles perdant >= 1 niveau navigation :",
    len(
        articles_with_lost_depth
    ),
)

print(
    "Collisions titres exactes :",
    len(
        exact_collisions
    ),
)

print(
    "Collisions après troncature :",
    len(
        truncation_collisions
    ),
)

print(
    "Titres > 240 :",
    len(
        long_titles
    ),
)

print(
    "Articles multi-level1 :",
    len(
        multi_level1
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)