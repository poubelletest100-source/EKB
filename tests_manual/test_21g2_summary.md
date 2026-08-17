# Test 21g2 — Corrections méthodologiques du ledger

## Warnings XML

- Warnings réels : **31**
- `eli_scraper.py` : **15**
- `xml_parser.py` : **16**

Le chiffre 93 du Test21g correspondait aux occurrences textuelles de la chaîne `XMLParsedAsHTMLWarning`, pas au nombre d'émissions de warning.

## Diagnostic ELI post-run corrigé

- Substitutions d'identité : **8**
- Anomalies de format id_local : **1**
- Échecs de résolution : **9**

## Stage1 vers Stage2

- Depth2 : **240**
- Depth2 CELEX supportés : **235**
- Depth2 externes/non-CELEX : **5**
- Depth3 : **5**
- Depth3 CELEX supportés : **0**
- Depth3 externes/non-CELEX : **5**
- Tâches Stage2 sans nœud manifest : **5**

Les cinq tâches Stage2 sans nœud manifest correspondent à des CELEX dont le PDF Stage1 a échoué, mais qui restent présents dans RTS_links et sont donc envoyés à Stage2.

## Assertions

- `actual_xml_warnings_31` : **PASS**
- `eli_scraper_warnings_15` : **PASS**
- `xml_parser_warnings_16` : **PASS**
- `post_run_substitutions_8` : **PASS**
- `post_run_format_anomalies_1` : **PASS**
- `post_run_resolution_failures_9` : **PASS**
- `depth2_supported_celex_235` : **PASS**
- `depth2_external_5` : **PASS**
- `depth3_supported_celex_0` : **PASS**
- `depth3_external_5` : **PASS**
- `stage2_without_manifest_5` : **PASS**