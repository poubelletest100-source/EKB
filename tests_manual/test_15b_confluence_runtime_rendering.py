from pathlib import Path
import sys
import json
import re
import html as html_lib

from lxml import etree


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


def strict_xml_error(body):

    wrapped = (
        "<root>"
        + body
        + "</root>"
    )

    try:

        etree.fromstring(
            wrapped.encode(
                "utf-8"
            )
        )

        return None

    except Exception as exc:

        return str(exc)


def strip_storage(body):

    """
    Extrait grossièrement le texte du storage généré.
    Suffisant pour les mesures de ce harnais.
    """

    value = re.sub(
        r"<br\s*/?>",
        "\n",
        body,
        flags=re.IGNORECASE,
    )

    value = re.sub(
        r"</?p>",
        "\n",
        value,
        flags=re.IGNORECASE,
    )

    value = html_lib.unescape(
        value
    )

    return value


# =============================================================================
# INVENTAIRE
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

    if article_id:

        articles.append(
            (
                article_id,
                doc,
            )
        )


print("=" * 120)
print("TEST 15b — RENDU CONFLUENCE BASELINE REEL")
print("=" * 120)

print(
    "Articles :",
    len(articles),
)


# =============================================================================
# CONSTRUCTION DES BODIES AVEC LA VRAIE FONCTION
# =============================================================================

bodies = {}

invalid_xml = []

bodies_starting_markdown_heading = []

page_title_repeated_in_body = []

raw_angle_bracket_in_storage_text = []

raw_ampersand_problem = []


for article_id, doc in articles:

    chunks = chunking.chunk_document(
        doc
    )

    body = confluencer._build_article_body(
        chunks
    )

    bodies[
        article_id
    ] = body


    # -------------------------------------------------------------------------
    # XML strict
    # -------------------------------------------------------------------------

    error = strict_xml_error(
        body
    )

    if error:

        invalid_xml.append(
            (
                article_id,
                error,
            )
        )


    # -------------------------------------------------------------------------
    # Texte reconstruit
    # -------------------------------------------------------------------------

    plain = strip_storage(
        body
    ).lstrip()


    # -------------------------------------------------------------------------
    # Markdown heading rendu littéralement
    # -------------------------------------------------------------------------

    if re.match(
        r"^#{1,6}\s+",
        plain,
    ):

        first_line = (
            plain.splitlines()[0]
            if plain.splitlines()
            else ""
        )

        bodies_starting_markdown_heading.append(
            (
                article_id,
                first_line,
            )
        )


    # -------------------------------------------------------------------------
    # Titre page également présent dans body
    # -------------------------------------------------------------------------

    article_title = str(
        doc.get(
            "metadata",
            {}
        ).get(
            "Article_Title",
            ""
        )
    ).strip()


    if (
        article_title
        and article_title.casefold()
        in plain.casefold()
    ):

        page_title_repeated_in_body.append(
            article_id
        )


    # -------------------------------------------------------------------------
    # Vérification échappement
    #
    # Dans le storage brut, les < autorisés devraient correspondre
    # seulement aux balises <p>, </p>, <br/>.
    # -------------------------------------------------------------------------

    without_generated_tags = re.sub(
        r"</?p>|<br\s*/?>",
        "",
        body,
        flags=re.IGNORECASE,
    )


    if "<" in without_generated_tags:

        raw_angle_bracket_in_storage_text.append(
            (
                article_id,
                without_generated_tags[
                    max(
                        0,
                        without_generated_tags.find("<") - 100
                    ):
                    without_generated_tags.find("<") + 200
                ],
            )
        )


    # Un & correctement échappé doit démarrer une entité.
    bad_ampersands = re.findall(
        r"&(?!(?:amp|lt|gt|quot|#x27|#39);)",
        without_generated_tags,
    )

    if bad_ampersands:

        raw_ampersand_problem.append(
            article_id
        )


# =============================================================================
# VALIDITE XML
# =============================================================================

print()
print("=" * 120)
print("VALIDITE STORAGE XML")
print("=" * 120)

print(
    "Bodies invalides XML :",
    len(
        invalid_xml
    ),
)


for item in invalid_xml[:30]:

    print()
    print(item)


print()
print(
    "Bodies avec '<' non expliqué "
    "par les balises générées :",
    len(
        raw_angle_bracket_in_storage_text
    ),
)

print(
    "Bodies avec '&' potentiellement non échappé :",
    len(
        raw_ampersand_problem
    ),
)


# =============================================================================
# MARKDOWN LITTERAL
# =============================================================================

print()
print("=" * 120)
print("MARKDOWN ARTICLE DANS LE BODY")
print("=" * 120)

print(
    "Bodies commençant par un heading Markdown :",
    len(
        bodies_starting_markdown_heading
    ),
)

print(
    "Articles dont Article_Title "
    "est aussi présent dans le body :",
    len(
        page_title_repeated_in_body
    ),
)


print()
print(
    "Premiers headings :"
)


for item in (
    bodies_starting_markdown_heading[:40]
):

    print(item)


# =============================================================================
# DUPLICATION — PREUVE DIRECTE DANS BODY
# =============================================================================

print()
print("=" * 120)
print("DUPLICATION DIRECTEMENT DANS LE BODY")
print("=" * 120)


signatures = {

    "2": (
        "3. For the purpose of ensuring compliance "
        "with the requirements concerning own funds "
        "and eligible liabilities"
    ),

    "4": (
        "(6) ‘reinsurance undertaking’ means "
        "reinsurance undertaking"
    ),

    "92A": (
        "Article 45d(4) or 45h(2)"
    ),

    "510": (
        "By 28 June 2025"
    ),
}


for article_id, signature in (
    signatures.items()
):

    body = bodies.get(
        article_id,
        ""
    )

    plain = strip_storage(
        body
    )

    print()
    print(
        "Article :",
        article_id,
    )

    print(
        "Signature :",
        repr(signature),
    )

    print(
        "Occurrences dans body :",
        plain.count(
            signature
        ),
    )


# =============================================================================
# TRI — TEST SUR ENTREE INVERSEE
# =============================================================================

print()
print("=" * 120)
print("ROBUSTESSE DU TRI chunk_index")
print("=" * 120)


article_4_doc = next(
    doc
    for article_id, doc
    in articles
    if article_id == "4"
)


article_4_chunks = (
    chunking.chunk_document(
        article_4_doc
    )
)


normal_body = (
    confluencer._build_article_body(
        article_4_chunks
    )
)


reversed_body = (
    confluencer._build_article_body(
        list(
            reversed(
                article_4_chunks
            )
        )
    )
)


print(
    "Body identique après inversion "
    "de l'entrée :",
    normal_body == reversed_body,
)


# =============================================================================
# EXEMPLES BODY
# =============================================================================

print()
print("=" * 120)
print("EXEMPLES BODY")
print("=" * 120)


for article_id in [
    "1",
    "2",
    "4",
    "92A",
    "269A",
    "325W",
    "510",
]:

    body = bodies.get(
        article_id
    )

    if body is None:
        continue

    print()
    print("-" * 120)

    print(
        "ARTICLE",
        article_id,
    )

    print()

    print(
        body[:2500]
    )


# =============================================================================
# HIERARCHIE UTILISEE PAR publish_regulation
# =============================================================================

print()
print("=" * 120)
print("NIVEAUX HIERARCHIQUES DISPONIBLES DANS METADATA")
print("=" * 120)


level_presence = {
    f"level {i}": 0
    for i in range(
        1,
        6,
    )
}


level_unique = {
    f"level {i}": set()
    for i in range(
        1,
        6,
    )
}


for _, doc in articles:

    metadata = doc.get(
        "metadata",
        {}
    )

    for key in level_presence:

        value = metadata.get(
            key
        )

        if value:

            level_presence[
                key
            ] += 1

            level_unique[
                key
            ].add(
                str(value)
            )


for key in level_presence:

    print(
        key,
        "présent sur",
        level_presence[key],
        "articles ; valeurs uniques =",
        len(
            level_unique[key]
        ),
    )


print()
print(
    "NOTE : publish_regulation() utilise uniquement "
    "metadata['level 1'] pour créer les pages intermédiaires."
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
    "Bodies XML invalides :",
    len(
        invalid_xml
    ),
)

print(
    "Bodies heading Markdown :",
    len(
        bodies_starting_markdown_heading
    ),
)

print(
    "Article_Title répété dans body :",
    len(
        page_title_repeated_in_body
    ),
)

print(
    "Tri robuste entrée inversée :",
    (
        normal_body
        == reversed_body
    ),
)

print()
print("=" * 120)
print("FIN")
print("=" * 120)