# Test 21g — Ledger global du run 2026-08-14

## Contrat de preuve

- `RUN_20260814` : données issues du manifest, de RTS_links.xlsx, du log original et du filesystem final.
- `DIAGNOSTIC_POST_RUN_21e4` : résolution ELI refaite après le run. Elle ne doit jamais être interprétée comme l'état exact du réseau pendant le run du 14/08.

## Stage 1

- Nœuds manifest : **264**
- Profondeurs : **{1: 19, 2: 240, 3: 5}**
- Nœuds profondeur >=3 non propagés à Stage2 : **5**
- Erreurs `IndirectObject` : **114**

## Stage 2 — run original

- Worklist : **259**
- Roots : **19**
- Direct related : **240**
- `ELI introuvable` : **198**
- Échecs extraction CELEX : **6**
- Messages `Contenu enregistré` : **55**
- Targets physiques distinctes annoncées : **53**
- Targets annoncées plusieurs fois : **{'32025R2338': 2, '32024R3117': 2}**

## Filesystem final

- Dossiers : **53**
- Complets présence : **52**
- Sans manifestations : **1**
- Objets Stage3 : **1771**
- Chunks Stage4 : **7440**

## Roots

| CELEX | Stage2 original | Dossier final même identité | Objets | Chunks | Flags |
|---|---|---|---:|---:|---|
| 32002L0087 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02002L0087-20240109 | 41.0 | 137.0 |  |
| 32009L0065 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02009L0065-20260416 | 138.0 | 478.0 |  |
| 32010R1093 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02010R1093-20251231 | 97.0 | 304.0 |  |
| 32011L0061 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02011L0061-20260416 | 77.0 | 462.0 |  |
| 32012R0648 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02012R0648-20250117 | 138.0 | 708.0 |  |
| 32013L0036 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02013L0036-20260711 | 196.0 | 803.0 |  |
| 32013R0345 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02013R0345-20240109 | 35.0 | 99.0 |  |
| 32013R0346 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02013R0346-20240109 | 36.0 | 108.0 |  |
| 32013R0575 | FAIL_CELEX_EXTRACTION | NONE | nan | nan | ROOT_NO_FINAL_FOLDER | RUN_CELEX_EXTRACTION_FAILED |
| 32013R1024 | SUCCESS_BY_GLOBAL_COMPLEMENT | 32013R1024 | 35.0 | 219.0 |  |
| 32014L0049 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02014L0049-20140702 | 24.0 | 124.0 |  |
| 32014L0059 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02014L0059-20260511 | 149.0 | 826.0 |  |
| 32014R0468 | SUCCESS_BY_GLOBAL_COMPLEMENT | 32014R0468 | 154.0 | 263.0 |  |
| 32014R0596 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02014R0596-20260605 | 42.0 | 229.0 |  |
| 32014R0909 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02014R0909-20260117 | 83.0 | 343.0 |  |
| 32016R1011 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02016R1011-20260101 | 84.0 | 361.0 |  |
| 32017R1129 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02017R1129-20260605 | 53.0 | 303.0 |  |
| 32022R2554 | SUCCESS_BY_GLOBAL_COMPLEMENT | 32022R2554 | 65.0 | 459.0 |  |
| 32023R2631 | SUCCESS_BY_GLOBAL_COMPLEMENT | 02023R2631-20240109 | 74.0 | 214.0 |  |

## Diagnostics post-run

Les résultats 21e4 sont conservés dans des colonnes séparées. Ils servent à démontrer des défauts de résolution et de collision, mais ne réécrivent pas l'état historique du run.

## Invariants

- `manifest_nodes_264` : **PASS**
- `depth1_19` : **PASS**
- `depth2_240` : **PASS**
- `depth3_5` : **PASS**
- `stage2_tasks_259` : **PASS**
- `roots_19` : **PASS**
- `eli_not_found_198` : **PASS**
- `celex_extract_fail_6` : **PASS**
- `success_messages_55` : **PASS**
- `final_folders_53` : **PASS**
- `complete_folders_52` : **PASS**
- `no_manifestations_1` : **PASS**
- `objects_1771` : **PASS**
- `chunks_7440` : **PASS**
- `indirectobject_114` : **PASS**
- `winerror32_1` : **PASS**
- `pipeline_finished` : **PASS**