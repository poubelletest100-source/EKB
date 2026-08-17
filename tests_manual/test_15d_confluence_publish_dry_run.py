from pathlib import Path
import sys
import json
import tempfile
from collections import Counter, defaultdict


PROJECT_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT_ROOT))

import config
import modules.chunking as chunking
import modules.confluencer as confluencer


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


# =============================================================================
# ARTICLES STALE CONFIRMES PAR TEST 12h
# =============================================================================

STALE_ARTICLES = {
    "099", "100", "101",
    "165",
    "186", "187", "188",
    "240", "241",

    *{
        str(i)
        for i in range(362, 378)
    },

    *{
        str(i)
        for i in range(404, 411)
    },
}


# =============================================================================
# FAUX CLIENT CONFLUENCE
#
# Il respecte uniquement l'interface utilisée par publish_regulation().
# Aucun appel réseau.
# =============================================================================

class FakeConfluenceClient:

    def __init__(self):

        self.counter = 0

        self.pages = {}

        self.children = defaultdict(list)

        self.calls = []


    def create_or_update_page(
        self,
        title,
        body,
        parent_id,
    ):

        self.counter += 1

        page_id = str(
            self.counter
        )

        self.pages[
            page_id
        ] = {
            "id": page_id,
            "title": title,
            "body": body,
            "parent_id": str(parent_id),
        }

        self.children[
            str(parent_id)
        ].append(
            page_id
        )

        self.calls.append(
            {
                "id": page_id,
                "title": title,
                "body": body,
                "parent_id": str(parent_id),
            }
        )

        return (
            page_id,
            "created",
        )


# =============================================================================
# GENERATION DU CHUNKED JSON EN MEMOIRE
# =============================================================================

source_data = json.loads(
    json_path.read_text(
        encoding="utf-8"
    )
)


chunks = []


for doc in source_data:

    chunks.extend(
        chunking.chunk_document(
            doc
        )
    )


print("=" * 120)
print("TEST 15d — DRY RUN publish_regulation()")
print("=" * 120)

print(
    "Objets source :",
    len(source_data),
)

print(
    "Chunks générés :",
    len(chunks),
)


# =============================================================================
# TEMP FILE
#
# publish_regulation attend un chemin JSON.
# On utilise tempfile : aucune modification permanente du projet.
# =============================================================================

with tempfile.TemporaryDirectory() as temp_dir:

    temp_path = (
        Path(temp_dir)
        / f"{REG_ID}_chunked.json"
    )

    temp_path.write_text(
        json.dumps(
            chunks,
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )


    client = FakeConfluenceClient()

    root_page_id = "ROOT"


    stats = (
        confluencer.publish_regulation(
            REG_ID,
            temp_path,
            client,
            root_page_id,
        )
    )


# =============================================================================
# STATS
# =============================================================================

print()
print("=" * 120)
print("RESULTAT publish_regulation")
print("=" * 120)

print(
    "Stats :",
    stats,
)

print(
    "Nombre appels create_or_update_page :",
    len(
        client.calls
    ),
)


# =============================================================================
# ARBRE DES PAGES
# =============================================================================

root_children = (
    client.children[
        "ROOT"
    ]
)


print()
print("=" * 120)
print("RACINE")
print("=" * 120)

print(
    "Pages directement sous ROOT :",
    len(root_children),
)


for page_id in root_children:

    page = client.pages[
        page_id
    ]

    print(
        page_id,
        repr(
            page["title"]
        ),
    )


# =============================================================================
# PAGE REGLEMENT
# =============================================================================

if root_children:

    regulation_page_id = (
        root_children[0]
    )

else:

    regulation_page_id = None


if regulation_page_id:

    regulation_page = (
        client.pages[
            regulation_page_id
        ]
    )

    level1_page_ids = (
        client.children[
            regulation_page_id
        ]
    )


    print()
    print("=" * 120)
    print("PAGE REGLEMENT")
    print("=" * 120)

    print(
        "ID :",
        regulation_page_id,
    )

    print(
        "Titre :",
        regulation_page[
            "title"
        ],
    )

    print(
        "Nombre enfants level1 :",
        len(
            level1_page_ids
        ),
    )


    print()
    print(
        "Level1 publiés :"
    )


    for level1_id in (
        level1_page_ids
    ):

        page = client.pages[
            level1_id
        ]

        children = (
            client.children[
                level1_id
            ]
        )

        print(
            repr(
                page["title"]
            ),
            "->",
            len(children),
            "page(s) article",
        )


# =============================================================================
# CLASSIFICATION DES PAGES
# =============================================================================

page_depth = {}


def walk(
    page_id,
    depth,
):

    page_depth[
        page_id
    ] = depth

    for child in (
        client.children[
            page_id
        ]
    ):

        walk(
            child,
            depth + 1,
        )


for root_child in root_children:

    walk(
        root_child,
        0,
    )


depth_counts = Counter(
    page_depth.values()
)


print()
print("=" * 120)
print("PROFONDEUR REELLE DES PAGES CREEES")
print("=" * 120)


for depth, count in sorted(
    depth_counts.items()
):

    print(
        "Depth",
        depth,
        ":",
        count,
        "page(s)",
    )


# =============================================================================
# IDENTIFICATION DES PAGES ARTICLE
# =============================================================================

article_pages = []


for page_id, depth in (
    page_depth.items()
):

    # règlement = depth 0
    # level1    = depth 1
    # article   = depth 2

    if depth == 2:

        article_pages.append(
            client.pages[
                page_id
            ]
        )


print()
print("=" * 120)
print("PAGES ARTICLE")
print("=" * 120)

print(
    "Nombre :",
    len(
        article_pages
    ),
)


# =============================================================================
# DUPLICATION TITRES / MARKDOWN
# =============================================================================

markdown_body_pages = []

duplicate_title_body_pages = []


for page in article_pages:

    body = page[
        "body"
    ]

    title = page[
        "title"
    ]


    if (
        "<p>#" in body
        or "<p>##" in body
    ):

        markdown_body_pages.append(
            page
        )


    if (
        title
        and title.casefold()
        in body.casefold()
    ):

        duplicate_title_body_pages.append(
            page
        )


print(
    "Pages article avec Markdown heading dans body :",
    len(
        markdown_body_pages
    ),
)

print(
    "Pages dont titre apparaît aussi dans body :",
    len(
        duplicate_title_body_pages
    ),
)


# =============================================================================
# ARTICLES STALE PUBLIÉS
# =============================================================================

stale_pages = []


for page in article_pages:

    title = page[
        "title"
    ]


    for stale in STALE_ARTICLES:

        # Exemple :
        # Article 99 :
        # Article 404 :
        pattern = (
            f"Article {str(stale).lstrip('0')} "
        )

        pattern_colon = (
            f"Article {str(stale).lstrip('0')} :"
        )


        if (
            title.casefold().startswith(
                pattern.casefold()
            )
            or title.casefold().startswith(
                pattern_colon.casefold()
            )
        ):

            stale_pages.append(
                (
                    stale,
                    page,
                )
            )

            break


print()
print("=" * 120)
print("ARTICLES STALE DANS LE PLAN DE PUBLICATION")
print("=" * 120)

print(
    "Pages stale identifiées :",
    len(
        stale_pages
    ),
)


for stale, page in stale_pages:

    print(
        stale,
        "->",
        repr(
            page["title"]
        ),
    )


# =============================================================================
# TITRES TRONQUES
# =============================================================================

truncated_pages = []


for page in article_pages:

    if len(
        page[
            "title"
        ]
    ) == 240:

        truncated_pages.append(
            page
        )


print()
print("=" * 120)
print("PAGES AVEC TITRE LONG / POTENTIELLEMENT TRONQUE")
print("=" * 120)

print(
    "Titres de longueur exactement 240 :",
    len(
        truncated_pages
    ),
)


for page in truncated_pages:

    print()
    print(
        len(
            page[
                "title"
            ]
        ),
        repr(
            page[
                "title"
            ]
        ),
    )


# =============================================================================
# CONTAMINATIONS 92A / 510
# =============================================================================

print()
print("=" * 120)
print("CONTAMINATIONS PARTIELLES PUBLIEES")
print("=" * 120)


checks = [
    (
        "Article 92a",
        "Article 45d(4) or 45h(2)",
    ),
    (
        "Article 510",
        "By 28 June 2025",
    ),
]


for title_prefix, signature in checks:

    matches = [
        page
        for page in article_pages
        if page[
            "title"
        ].casefold().startswith(
            title_prefix.casefold()
        )
    ]


    print()
    print(
        title_prefix,
    )

    print(
        "Pages trouvées :",
        len(
            matches
        ),
    )


    for page in matches:

        print(
            "Signature présente :",
            signature
            in page[
                "body"
            ],
        )


# =============================================================================
# EXEMPLE COMPLET ARTICLE 36
# =============================================================================

print()
print("=" * 120)
print("EXEMPLE ARTICLE 36")
print("=" * 120)


matches_36 = [
    page
    for page in article_pages
    if page[
        "title"
    ].startswith(
        "Article 36 "
    )
]


for page in matches_36:

    parent = client.pages[
        page[
            "parent_id"
        ]
    ]

    print(
        "Parent Confluence :",
        parent[
            "title"
        ],
    )

    print(
        "Article :",
        page[
            "title"
        ],
    )


# =============================================================================
# RESUME
# =============================================================================

print()
print("=" * 120)
print("RESUME")
print("=" * 120)

print(
    "Pages créées :",
    len(
        client.calls
    ),
)

print(
    "Pages article :",
    len(
        article_pages
    ),
)

print(
    "Markdown body pages :",
    len(
        markdown_body_pages
    ),
)

print(
    "Stale pages :",
    len(
        stale_pages
    ),
)

print(
    "Stats failed :",
    stats.get(
        "failed"
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)