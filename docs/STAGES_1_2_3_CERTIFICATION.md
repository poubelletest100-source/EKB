# Certification canonique — Stages 1, 2 et 3

Date : **2026-08-18**

Baseline avant ce commit :

```text
HEAD/tag : c9daed8f2d8d1e6e2a6852437b7e3729f611c419
tag      : pre-e2e-p2-00
```

Ce README documente les décisions de conception et les preuves qui ferment
les Stages 1, 2 et 3 du pipeline EUR-Lex. Les gros corpus d'exécution ne sont
pas destinés à Git ; le commit conserve le code, les preuves finales et les
checksums.

## Vue d'ensemble

```text
TEXTS_EURLEX.xlsx
        |
        v
Stage 1 — modules/rts_download.py
        | 349 lignes RTS / scope 256 actes
        v
Stage 2 — modules/eli_scraper.py
        | 256/256 SUCCESS
        v
Stage 3 — modules/xml_parser.py
        | 256 JSON / 5 173 objets
        v
Stage 4 autorisé
```

# Stage 1 — découverte RTS

Statut final :

```text
P2_05S1H_V3_FINAL_STAGE1_STRICT_HTTPS_POSTRUN_SEAL_GREEN
```

Evidence :

```text
tests_manual/test_p2_05s1h_v3_offline_postrun_stage1_seal/
p2_05s1h_v3_offline_postrun_stage1_seal.json

SHA256
cba25c0f8f216ef908618ae1bc0447458c46b52cfa6b962ec37d8ab2502e99cb
```

Code certifié :

```text
modules/rts_download.py
a1a6d8b7e231fa9badb4869035d8c493069524081f6559858805acbdeba9a727
```

## Décision 1 — profondeur RTS = 1

Stage 1 construit le périmètre initial et ne lance pas de récursion
documentaire non bornée.

```text
19 racines
349 lignes RTS
recursive_attempted = 0
recursive_downloaded = 0
scope Stage 2 = 256
```

La séparation est volontaire :

```text
Stage 1 = découverte du périmètre
Stage 2 = acquisition des documents
Stage 4+ = traitements aval
```

## Décision 2 — URL_RTS strictement HTTPS

Une URL RTS n'est éligible au réseau que si :

```python
strip(URL_RTS).lower().startswith("https://")
```

Résultat :

```text
19 racines
13 URL_RTS HTTPS éligibles
6 URL absentes/non éligibles
13 téléchargements racine
6 missing_url
```

Exemples des six racines concernées pendant la correction :

```text
32014R0468
32002L0087
32014L0049
32010R1093
32017R1129
32016R1011
```

Une URL manquante ne supprime pas l'acte : les 19 racines restent dans le
périmètre.

# Stage 2 — acquisition canonique

Statut final :

```text
P2_05S2U_FINAL_CANONICAL_STAGE2_RECERTIFIED_GREEN
```

Evidence :

```text
tests_manual/test_p2_05s2u_final_canonical_stage2_recertification/
p2_05s2u_final_canonical_stage2_recertification.json

SHA256
07bd2305c791d90ac88b9105c0980a676d9cc5bbd563b55118d6c84395d6a518
```

Code certifié :

```text
modules/eli_scraper.py
b8f47b83d56436caf82ea08bb95ae8d4b7754be0eaa961791da7aab0d8a38c06
```

Résultat final :

```text
256 documents
256 SUCCESS
0 TERMINAL_UNAVAILABLE
0 FAILED
```

## Décision 3 — formats anglais requis

```text
XML / FORMEX : requis
PDF          : requis
HTML / XHTML : requis
RDF          : optionnel
```

RDF reste optionnel car son absence ne doit pas rendre inutilisable un acte
dont le contenu juridique anglais complet est disponible en FORMEX, PDF et
HTML.

## Décision 4 — version ladder

Le moteur teste les versions du même acte dans cet ordre :

```text
consolidation la plus récente
        |
        | format requis indisponible
        v
consolidation précédente
        |
        v
...
        |
        v
acte original / OJ
```

Règles :

1. seulement les consolidations `same-base` ;
2. newest -> oldest ;
3. XML + PDF + HTML anglais requis ;
4. premier candidat complet = SUCCESS ;
5. si toutes les consolidations sont épuisées, tester l'original ;
6. ne jamais changer de base CELEX.

### Exemple A — latest directement disponible

```text
32014R0650
  -> 02014R0650-20240328
  -> SUCCESS
fallback_depth = 0
```

### Exemple B — fallback vers une consolidation plus ancienne

```text
32016R0522

02016R0522-20260805
  -> PDF anglais indisponible
  -> REJECT

02016R0522-20210101
  -> XML/PDF/HTML EN disponibles
  -> SUCCESS
fallback_depth = 1
```

### Exemple C — fallback vers l'original

```text
32016R0908

02016R0908-20160610
  -> formats anglais requis indisponibles
  -> REJECT

32016R0908
  -> SUCCESS
original_fallback_used = True
```

Six anciens cas terminaux sont désormais correctement récupérés par fallback
vers l'original :

```text
32013R1024
32014R0342
32014R0468
32017R0180
32020R0866
32022R2554
```

## Décision 5 — une panne technique ne déclenche jamais un downgrade

```text
timeout / 5xx transitoire / connexion interrompue
        ->
FAILED retryable
```

et jamais :

```text
erreur technique
        ->
fallback silencieux vers une version juridique plus ancienne
```

Cette règle évite de publier une ancienne version uniquement parce que le
réseau a momentanément échoué.

## Décision 6 — audit du ladder

Le resume/audit conserve notamment :

```text
candidate_ladder
fallback_used
fallback_depth
selected_candidate_rank
selected_candidate_celex
original_fallback_used
candidate_rank
candidate_celex
candidate_kind
```

On peut donc reconstruire la décision :

```text
candidate 0 -> rejet PDF EN
candidate 1 -> ready
selected_celex -> candidate 1
```

## Décision 7 — rebase canonique des chemins

Après matérialisation, le contenu était correct mais certains chemins
sérialisés pointaient encore vers un shadow worktree.

Correction ciblée :

```text
resume : 18 substitutions exactes
audit  : 2693 substitutions exactes
shadow refs finales : 0
```

Aucune réacquisition n'a été nécessaire.

Hashes canoniques :

```text
resume
e8074de3dcd915ec89d0f3447af4ca36cc7297d65b130b36cea7239ca29d0359

audit
4031e31674f2e6083c3d7179476e03f86064158ec2d5f589f380e6d4da819212
```

# Stage 3 — FORMEX vers objets juridiques

Statut final :

```text
P2_05S3D_FINAL_CANONICAL_STAGE3_RECERTIFIED_GREEN
```

Evidence :

```text
tests_manual/test_p2_05s3d_final_stage3_semantic_seal/
p2_05s3d_final_stage3_semantic_seal.json

SHA256
7ffd37a8642e1fb155213efd54f1886f8e1f1bb4637e33a6fc1dbf2fea6523d7
```

Parser :

```text
modules/xml_parser.py
b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f
```

Aucun patch Stage 3 P2-05 n'a été nécessaire.

## Décision 8 — identité du dossier = selected_celex

Stage 3 conserve l'identité de la version réellement sélectionnée par
Stage 2.

Exemple CRR :

```text
base     = 32013R0575
selected = 02013R0575-20260626
```

Le dossier et le JSON Stage 3 utilisent donc :

```text
02013R0575-20260626
```

## Corpus final Stage 3

```text
256 documents
256 JSON
899 XML sources

5173 objets
  4579 Article
   338 Annex
   256 Preamble

61 objets vides
  = 61 Preamble uniquement

5173 metadata.id uniques
0 duplicate metadata.id
```

Manifest des 256 JSON :

```text
STAGE3_JSON_SHA256SUMS.txt
ad96c04a3e3e239e46c1a4933f962dc634b5ff7e8ab75759c9c1368ebc97c03c
```

# Différentiel Stage 3 expliqué

Ancien corpus :

```text
5174 objets
4580 Articles
338 Annexes
256 Preambles
56 preambles vides
```

Nouveau corpus :

```text
5173 objets
4579 Articles
338 Annexes
256 Preambles
61 preambles vides
```

Delta :

```text
-1 Article
+5 preambles vides
```

Avant d'autoriser Stage 4, les deux écarts ont été expliqués sur le FORMEX
brut.

## Exemple critique — Article 16 de 32022R2059

La consolidation sélectionnée est :

```text
02022R2059-20250528
```

Le FORMEX contient physiquement l'Article 16, mais il est englobé par :

```text
CLG.MDFO
  ID="O001001M005000"
  IDREF="C001001M005000"
  ACTION="DELETED"
  LEVEL="STRUCTURE"
  COMMAND="EXPLICIT"
  ACTIVE.DOC="32025R0878"
  ACTIVE.LOC="AR:1;PT:4"

    ARTICLE 016

CLG.MDFC
  ID="C001001M005000"
  IDREF="O001001M005000"

    ARTICLE 017
```

Oracle indépendant :

```text
raw Article states = ACTIVE 16 / DELETED 1

Article 16:
  state = DELETED
  included_by_current_Division = False

Article 17:
  state = ACTIVE
  included_by_current_Division = True

ACTIVE missing from parser = []
parser extra vs robust ACTIVE = []
```

Conclusion :

```text
le -1 Article est juridiquement expliqué par la consolidation ;
ce n'est pas une perte de xml_parser.
```

Evidence S3C-v2 :

```text
P2_05S3C_V2_FORMEX_STACK_RECONCILED_GREEN
6fe2fc27b5a7d22bb5bc368f81225dd5c71e3ca84735973fcd89405e100db7ea
```

## Exemple — cinq préambules devenus vides

```text
32016R0100 -> 02016R0100-20251211
32021R0931 -> 02021R0931-20250525
32022R2059 -> 02022R2059-20250528
32022R2060 -> 02022R2060-20250528
32023R0206 -> 02023R0206-20260727
```

Pour les cinq :

```text
ancien original:
  ancien preamble présent dans le FORMEX brut

nouvelle consolidation:
  objet Preamble structurel conservé
  ancien texte absent du FORMEX brut
```

Contrôle par trois ancres indépendantes :

```text
all anchors in old raw = True
any anchor in new raw  = False
```

Conclusion : les cinq préambules vides sont une propriété des sources
consolidées, pas une perte du parser.

# Chaîne de preuve Stage 3

```text
S3A — exécution réelle canonique
2918683860a748e40c7fa8f754fdeb81be5f9c5eeb6f2a16ed1f30188fe8dc47
        |
        v
S3B — différentiel localisé
8d7cb697a5ce2fd27cf33ff0359e367008bc40affb14b1be94200ebd7cab6228
        |
        v
S3C-v1 — cinq omissions de préambule prouvées source-level
c1729711b2522033504ab0f052d67603d4f2059db24a429631b8b7fab9ec2e86
        |
        v
S3C-v2 — Article 16 réconcilié via pile FORMEX
6fe2fc27b5a7d22bb5bc368f81225dd5c71e3ca84735973fcd89405e100db7ea
        |
        v
S3D — seal final byte-exact
7ffd37a8642e1fb155213efd54f1886f8e1f1bb4637e33a6fc1dbf2fea6523d7
```

# Ce qui n'est volontairement pas committé

Les corpus/worktrees de plusieurs Go restent des artefacts d'exécution :

```text
e2e_runs/**
tests_manual/**/worktree_documents/**
tests_manual/**/stage4_worktree/**
PDF / HTML / XML / ZIP / TIF acquis en masse
logs volumineux
```

Le commit conserve :

```text
code production
README décisionnel
evidence JSON finales
checksums Stage 3
petites tables diagnostiques
```

# État à la sortie

```text
Stage 1 : CLOSED GREEN
Stage 2 : CLOSED GREEN
Stage 3 : CLOSED GREEN
Stage 4 : AUTHORIZED
```

Stage 4 doit repartir du corpus Stage 3 scellé, sans relancer les Stages 1,
2 ou 3.

Le point d'entrée isolé certifié est :

```python
chunking.chunk_all_json_files(isolated_stage4_worktree)
```

et non `chunking.run()`, qui ajoute la logique de références récursives.

# Hashes production au seal

```text
config.py
2af955f5283008f7388cc86aa78ff89c5b17a3abd63610cd696453ec27173636

modules/rts_download.py
a1a6d8b7e231fa9badb4869035d8c493069524081f6559858805acbdeba9a727

modules/eli_scraper.py
b8f47b83d56436caf82ea08bb95ae8d4b7754be0eaa961791da7aab0d8a38c06

modules/xml_parser.py
b518da829419b4588ff24e96efe993e9f3473a965654062163c46847beb1ca6f
```

# Discipline pour la suite

Toute évolution repart de ce commit avec :

```text
FACT
 -> RED reproductible
 -> patch ciblé
 -> GREEN indépendant
 -> seal byte-exact
 -> autorisation explicite du stage suivant
```
