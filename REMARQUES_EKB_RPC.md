# EKB RPC — Registre détaillé des remarques et points à arbitrer

**Date : 13 août 2026**

**Principe : aucune modification fonctionnelle avant validation du demandeur.**

## 1. Objectif

Préserver la baseline EKB_rpc, consigner les constats, impacts, questions et options, puis décider avec le demandeur avant toute modification.

## 2. Tests réalisés

- **T0 — Configuration locale — OK** : PROJECT_ROOT et TEXTS_EURLEX.xlsx correctement résolus ; aucun problème de configuration détecté dans le harnais local de test.
- **T1 — Lecture / normalisation Excel — OK** : 19 lignes ; 13 Regulation et 6 Directive ; colonnes métier conservées ; CELEX, Type, Year, Number, URL_RTS et filename disponibles.
- **T2 — HTTP EUR-Lex — OK** : https://eur-lex.europa.eu/ répond HTTP 200 ; Content-Type text/html ; 12 431 octets reçus.
- **T2b — HTTP finance.ec.europa.eu — OK** : Le PDF CRR Level-2 répond HTTP 200 ; Content-Type application/pdf ; premiers octets %PDF-1.4.
- **T3 — Téléchargement d'un PDF source — OK** : 32013R0575.pdf téléchargé dans data\in_RTS ; taille 242 721 octets.
- **T4 — Extraction des CELEX — OK** : 103 références CELEX structurées extraites du PDF source CRR.
- **T4b — Audit exhaustif des URI — OK avec réserves** : 106 URI uniques dans le PDF : 103 liens EUR-Lex avec CELEX, 3 liens externes sans CELEX ; 0 CELEX manquant et 0 CELEX supplémentaire.

### Liens externes observés dans le PDF CRR

- http://ec.europa.eu/finance/docs/level-2-measures/crr-its-2021-1595-annexes_en.zip
- http://ec.europa.eu/finance/docs/level-2-measures/crr-its-2021-1595_en.pdf
- https://webgate.ec.europa.eu/regdel/#/delegatedActs/3001

## 3. Registre détaillé

### R-001 — Geler la logique EKB_rpc avant arbitrage fonctionnel

- **Module :** Gouvernance / baseline
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le code fourni constitue la baseline à analyser. Les adaptations locales créées pour tester le poste Windows (chemins, session HTTP, tests manuels) ne doivent pas être confondues avec une validation de changement fonctionnel du produit.
- **Éléments observés / preuve :** Le besoin exprimé est de conserver la logique EKB_rpc et de discuter les écarts avec le demandeur avant toute modification.
- **Impact / risque :** Risque de modifier silencieusement le périmètre fonctionnel ou la stratégie de récursion alors que ces choix relèvent du demandeur.
- **Question au demandeur :** Le demandeur confirme-t-il que toute modification fonctionnelle doit être soumise à décision formelle avant intégration ?
- **Option après validation :** Conserver une branche/baseline EKB_rpc inchangée ; utiliser les scripts tests_manual uniquement comme harnais de diagnostic ; consigner chaque proposition dans ce registre.
- **Décision :** À compléter

### R-002 — Chemins et fichier source codés pour un autre environnement

- **Module :** config.py
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** La configuration d'origine contient DATA_PATH = "FILE_PATH............" et REF_FILE_PATH = DATA_PATH/Texts_EU_26_01.xlsx. Elle n'est pas directement exécutable sur le poste local avec TEXTS_EURLEX.xlsx.
- **Éléments observés / preuve :** Le test local a nécessité une configuration adaptée au répertoire C:\Users\amine\Documents\EURLEX-1008\ekb rpc et au fichier TEXTS_EURLEX.xlsx.
- **Impact / risque :** Blocage immédiat du démarrage ; risque d'écrire les données au mauvais emplacement si le chemin est modifié manuellement de manière incohérente.
- **Question au demandeur :** Le chemin projet doit-il être auto-détecté, fourni par variable d'environnement, argument CLI, fichier .env, ou rester configuré manuellement ?
- **Option après validation :** Après validation, centraliser les chemins dans config.py avec PROJECT_ROOT calculé à partir de __file__ et variables d'environnement facultatives.
- **Décision :** À compléter

### R-003 — Secrets Confluence présents en clair

- **Module :** config.py
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le fichier de configuration d'origine prévoit CONFLUENCE_USER, CONFLUENCE_PASSWORD et autres paramètres d'accès directement dans le code.
- **Éléments observés / preuve :** La configuration fournie comporte des placeholders de credentials et un commentaire indiquant que les identifiants sont en clair pour simplifier le démarrage.
- **Impact / risque :** Risque de fuite via Git, sauvegardes, captures d'écran ou logs ; rotation complexe des secrets.
- **Question au demandeur :** Quel mécanisme de secrets est autorisé par l'entreprise : variables d'environnement, coffre-fort, keyring, fichier local exclu de Git ?
- **Option après validation :** Ne jamais versionner les secrets ; charger les valeurs sensibles depuis l'environnement ou un secret manager approuvé.
- **Décision :** À compléter

### R-004 — Proxy explicite par défaut

- **Module :** config.py / réseau
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** La configuration d'origine construit systématiquement PROXY_URL à partir de PROXY_HOST="proxy" et PROXY_PORT=8080, puis fournit PROXIES aux modules.
- **Éléments observés / preuve :** Sur le poste testé, aucune configuration proxy explicite n'est nécessaire ; les requêtes directes vers EUR-Lex et finance.ec.europa.eu fonctionnent en HTTP 200.
- **Impact / risque :** Sur un poste sans ce proxy, le code d'origine peut échouer alors que l'accès direct fonctionne. À l'inverse, supprimer le proxy sans arbitrage pourrait casser l'environnement d'entreprise d'origine.
- **Question au demandeur :** Le proxy est-il obligatoire dans l'environnement cible de production ? Doit-on utiliser HTTP_PROXY/HTTPS_PROXY système plutôt qu'une valeur codée ?
- **Option après validation :** Rendre le proxy optionnel et externalisé ; conserver le comportement d'entreprise si requis.
- **Décision :** À compléter

### R-005 — Vérification SSL Confluence désactivée

- **Module :** config.py / sécurité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** CONFLUENCE_VERIFY_SSL=False dans la configuration fournie.
- **Éléments observés / preuve :** Valeur explicite dans config.py d'origine.
- **Impact / risque :** La désactivation SSL réduit la protection contre les attaques de type interception et masque les problèmes de chaîne de certificats.
- **Question au demandeur :** Existe-t-il un certificat CA interne à utiliser ? Le serveur Confluence nécessite-t-il réellement verify=False ?
- **Option après validation :** Préférer verify=True ou un bundle CA d'entreprise ; ne désactiver que comme diagnostic temporaire et documenté.
- **Décision :** À compléter

### R-006 — URL ELI de base en HTTP

- **Module :** config.py / ELI
- **Priorité :** P2
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** URL_CORE_SCRAPPING est configurée en http://eur-lex.europa.eu/eli.
- **Éléments observés / preuve :** Valeur présente dans config.py d'origine.
- **Impact / risque :** Redirection possible vers HTTPS, dépendance à un comportement serveur, exposition inutile d'une première requête non chiffrée.
- **Question au demandeur :** Le demandeur accepte-t-il de standardiser sur HTTPS pour tous les endpoints EUR-Lex/ELI ?
- **Option après validation :** Utiliser https://eur-lex.europa.eu/eli après validation et test de non-régression.
- **Décision :** À compléter

### R-007 — Reprise --from-step 2 ne recharge pas RTS_links.xlsx

- **Module :** main.py
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Quand l'étape 1 est ignorée, main.py recharge rts_download.load_reference_excel(). Cette fonction reconstruit le fichier source mais ne recharge pas les colonnes Related_to_* produites par l'étape 1.
- **Éléments observés / preuve :** Dans main.py, le bloc else de l'étape 1 appelle load_reference_excel(), puis eli_scraper.run(df_links=df_links).
- **Impact / risque :** Une reprise à l'étape 2 peut traiter uniquement les textes sources de l'Excel et perdre les références CELEX découvertes lors d'une exécution antérieure de l'étape 1.
- **Question au demandeur :** La commande --from-step doit-elle être une vraie reprise idempotente à partir des artefacts sauvegardés ?
- **Option après validation :** Si oui, recharger RTS_links.xlsx lorsque from_step=2 ; valider l'existence et le schéma de l'artefact avant de reprendre.
- **Décision :** À compléter

### R-008 — --depth ne surcharge que MAX_DEPTH

- **Module :** main.py / profondeur
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** L'argument --depth modifie config.MAX_DEPTH, utilisé pour la récursion de chunking, mais ne modifie pas RTS_DOWNLOAD_DEPTH, utilisé pour la récursion PDF de l'étape 1.
- **Éléments observés / preuve :** run_pipeline assigne uniquement config.MAX_DEPTH = depth_override.
- **Impact / risque :** L'utilisateur peut penser contrôler toute la profondeur de la pipeline alors que la récursion PDF reste à sa valeur de configuration.
- **Question au demandeur :** Souhaite-t-on une profondeur unique ou deux paramètres séparés : --rts-depth et --reference-depth ?
- **Option après validation :** Clarifier explicitement les deux notions de profondeur dans la CLI et la documentation.
- **Décision :** À compléter

### R-009 — Absence de run_id et de checkpoint structuré

- **Module :** main.py / observabilité
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Les étapes impriment des messages et durées, mais il n'existe pas d'identifiant d'exécution, de journal structuré, ni de fichier d'état global permettant de reprendre exactement un run.
- **Éléments observés / preuve :** main.py mesure les durées et capture les exceptions, sans persister un état de workflow.
- **Impact / risque :** Diagnostic, audit, reprise et comparaison de runs difficiles sur des traitements longs.
- **Question au demandeur :** Le demandeur a-t-il besoin d'une traçabilité d'exécution auditable ?
- **Option après validation :** Ajouter ultérieurement run_id, timestamps, versions de code/config, compteurs par étape et statut par ressource.
- **Décision :** À compléter

### R-010 — construct_celex limité à Regulation / Directive

- **Module :** rts_download.py
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** construct_celex utilise {'Regulation': 'R', 'Directive': 'L'}.
- **Éléments observés / preuve :** Le PDF CRR testé contient aussi la Decision CELEX 32021D1753.
- **Impact / risque :** Un document source de type Decision dans l'Excel ou une relation nécessitant une reconstruction CELEX hors R/L ne serait pas supporté.
- **Question au demandeur :** Le périmètre métier doit-il couvrir les Decisions et, plus largement, quels types CELEX ?
- **Option après validation :** Élargir uniquement après définition explicite de la taxonomie de documents attendue.
- **Décision :** À compléter

### R-011 — Fallback URL inaccessible si aucune colonne URL n'existe

- **Module :** regulatory_note_downloader.py
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** load_source_excel appelle _resolve_url_column(df), qui lève une erreur si aucune colonne URL candidate n'existe. Le code de fallback _generate_eurlex_url n'est utilisé qu'après cette résolution.
- **Éléments observés / preuve :** Logique du module regulatory_note_downloader.py fourni.
- **Impact / risque :** Un Excel contenant uniquement Type/Year/Number échoue, alors que le module contient déjà la logique nécessaire pour générer une URL EUR-Lex.
- **Question au demandeur :** L'URL source doit-elle être obligatoire ou facultative ?
- **Option après validation :** Si facultative, autoriser l'absence totale de colonne URL et générer URL_RTS pour les lignes concernées.
- **Décision :** À compléter

### R-012 — Regex d'origine limitée aux CELEX R/L

- **Module :** rts_download.py / extraction CELEX
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _parse_celex_links utilise CELEX:3(\d+)(R|L)(\d+).
- **Éléments observés / preuve :** Audit réel du PDF CRR : 103 CELEX, dont une Decision 32021D1753. Le harnais local élargi à D l'a détectée ; le code d'origine ne l'aurait pas structurée dans RTS_links.xlsx.
- **Impact / risque :** Perte silencieuse de certains actes juridiques dans l'inventaire de relations et donc potentiellement dans les étapes ELI suivantes.
- **Question au demandeur :** La Decision doit-elle faire partie du périmètre fonctionnel ? Quels autres codes CELEX doivent être reconnus ?
- **Option après validation :** Ne pas élargir arbitrairement ; obtenir la liste officielle des familles à supporter puis couvrir chacune par tests.
- **Décision :** À compléter

### R-013 — extract_links ne conserve que les liens avec CELEX reconnu

- **Module :** rts_download.py / exhaustivité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le PDF peut contenir des URI utiles sans CELEX dans l'URL. extract_links retourne une ligne structurée uniquement lorsque _parse_celex_links trouve un CELEX correspondant.
- **Éléments observés / preuve :** Audit CRR : 106 URI uniques ; 103 CELEX ; 3 liens externes sans CELEX. Les 103/103 CELEX sont bien extraits, mais les 3 autres URI ne figurent pas comme relations structurées.
- **Impact / risque :** Les pièces jointes, pages Commission et sources de résolution indirecte peuvent disparaître de l'inventaire même si elles sont juridiquement/techniquement utiles.
- **Question au demandeur :** Le périmètre attendu est-il « tous les CELEX explicites » ou « toutes les références du Level-2 note » ?
- **Option après validation :** Conserver une table brute de toutes les URI et une table de résolution/classification séparée ; décision à valider.
- **Décision :** À compléter

### R-014 — Trois références non-CELEX observées dans le CRR

- **Module :** rts_download.py / cas réel
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Trois URI sont hors EUR-Lex et n'ont pas de CELEX explicite.
- **Éléments observés / preuve :** 1) ZIP d'annexes crr-its-2021-1595-annexes_en.zip ; 2) PDF Commission crr-its-2021-1595_en.pdf ; 3) page REGDEL delegatedActs/3001.
- **Impact / risque :** Ces objets peuvent contenir une annexe normative, un texte intermédiaire ou une information nécessaire pour résoudre l'acte final.
- **Question au demandeur :** Faut-il télécharger, conserver et résoudre ces trois catégories ? Quel niveau de preuve/provenance attend le demandeur ?
- **Option après validation :** Définir des link_type explicites (EURLEX_CELEX, COMMISSION_PDF, ZIP_ATTACHMENT, REGDEL, OTHER) et des règles par type.
- **Décision :** À compléter

### R-015 — Un lien EUR-Lex CELEX est transformé en PDF et devient candidat à la récursion

- **Module :** rts_download.py / récursion
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _is_probable_rts_link appelle _transform_eurlex_txt_to_pdf_url. Un lien /TXT/?uri=CELEX:... devient /TXT/PDF/?uri=CELEX:..., puis est considéré comme lien PDF plausible.
- **Éléments observés / preuve :** Sur le PDF CRR, 103 CELEX seraient donc potentiellement transformés en 103 téléchargements PDF de niveau suivant.
- **Impact / risque :** La récursion PDF peut devenir très volumineuse et mélanger « PDF index/Level-2 measures » et « document juridique cible EUR-Lex ».
- **Question au demandeur :** Le demandeur confirme-t-il que tous les actes CELEX découverts doivent être rescannés comme des PDF de récursion, ou doivent-ils passer directement à ELI ?
- **Option après validation :** Ne pas changer avant arbitrage. Documenter les deux modèles possibles : récursion PDF conservée vs séparation note documentaire / graphe juridique.
- **Décision :** À compléter

### R-016 — Risque d'explosion combinatoire du crawl PDF

- **Module :** rts_download.py / volume
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** RTS_DOWNLOAD_DEPTH=4 par défaut. Chaque PDF peut produire de nouveaux PDF candidats.
- **Éléments observés / preuve :** Le premier PDF CRR produit déjà 103 CELEX au niveau direct.
- **Impact / risque :** Temps d'exécution élevé, charge réseau, risque de rate limiting et espace disque important ; difficile à estimer sans métriques par profondeur.
- **Question au demandeur :** Quelle limite métier et technique est acceptable : profondeur, nombre de documents, domaines autorisés, taille cumulée ?
- **Option après validation :** Ajouter après validation des garde-fous : max_nodes, max_bytes, max_per_domain, délai entre requêtes, métriques par profondeur.
- **Décision :** À compléter

### R-017 — Les CELEX découverts dans les PDF enfants ne sont pas fusionnés dans RTS_links.xlsx

- **Module :** rts_download.py / traçabilité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** process_rts_documents appelle extract_links uniquement sur le PDF seed et ajoute ce DataFrame à extracted_links. download_related_rts_recursive lit les liens des enfants pour poursuivre le crawl, mais ne renvoie pas un DataFrame de relations à concaténer au fichier RTS_links.xlsx.
- **Éléments observés / preuve :** Lecture du flux de process_rts_documents et download_related_rts_recursive.
- **Impact / risque :** Le système peut télécharger un document parce qu'il a été découvert dans un PDF enfant sans enregistrer proprement la relation source->cible dans l'artefact principal de relations.
- **Question au demandeur :** RTS_links.xlsx doit-il représenter uniquement les relations directes depuis les documents Excel ou toutes les relations découvertes à toutes les profondeurs ?
- **Option après validation :** Si toutes les profondeurs sont attendues, persister source_file, source_depth, target_url, target_celex, relation_origin pour chaque arête.
- **Décision :** À compléter

### R-018 — visited_urls est partagé entre les seeds

- **Module :** rts_download.py / déduplication
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** process_rts_documents crée shared_related_urls une seule fois pour l'ensemble des lignes Excel et le passe à chaque récursion.
- **Éléments observés / preuve :** Variable partagée avant la boucle sur df.iterrows().
- **Impact / risque :** Un même lien découvert depuis un second document source peut être ignoré comme déjà visité ; cela évite un téléchargement mais peut aussi masquer une deuxième relation de provenance dans le manifest.
- **Question au demandeur :** La déduplication doit-elle porter sur le téléchargement physique seulement, tout en conservant toutes les arêtes source->cible ?
- **Option après validation :** Séparer « asset déjà téléchargé » de « relation déjà enregistrée ».
- **Décision :** À compléter

### R-019 — Le manifest ne constitue pas un inventaire exhaustif des URI

- **Module :** rts_download.py / manifest
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** download_manifest.json conserve l'arbre des documents téléchargés et leurs enfants. Les URI non retenues comme PDF ne sont pas représentées comme relations de premier ordre.
- **Éléments observés / preuve :** Les 3 liens non-CELEX du CRR ne sont pas couverts de manière structurée par extract_links ; ZIP/REGDEL ne sont pas des candidats PDF.
- **Impact / risque :** Audit incomplet de ce qui a été vu vs téléchargé vs ignoré vs non résolu.
- **Question au demandeur :** Le demandeur veut-il pouvoir expliquer pour chaque URI pourquoi elle a été suivie, ignorée ou non résolue ?
- **Option après validation :** Ajouter un registre de liens avec status, reason, resolver, parent, depth et timestamp.
- **Décision :** À compléter

### R-020 — Les ZIP liés ne sont pas suivis dans la récursion RTS

- **Module :** rts_download.py / ZIP
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _is_probable_rts_link considère .pdf, /TXT/PDF ou format=pdf ; un .zip n'est pas retenu.
- **Éléments observés / preuve :** Le PDF CRR contient crr-its-2021-1595-annexes_en.zip.
- **Impact / risque :** Une annexe distribuée en ZIP peut ne jamais être téléchargée ni rattachée à son document parent.
- **Question au demandeur :** Les annexes ZIP font-elles partie du corpus attendu ? Faut-il seulement les archiver ou analyser leur contenu ?
- **Option après validation :** Définir une politique ZIP dédiée après validation métier et sécurité (types de fichiers, extraction contrôlée, taille maximale).
- **Décision :** À compléter

### R-021 — Les références REGDEL ne sont pas résolues

- **Module :** rts_download.py / REGDEL
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Une URL webgate.ec.europa.eu/regdel/#/delegatedActs/3001 n'est ni un CELEX explicite ni un PDF probable ; elle est donc ignorée par les mécanismes actuels.
- **Éléments observés / preuve :** Cas réel dans le PDF CRR.
- **Impact / risque :** Risque de perdre une piste vers un acte délégué non encore résolu en CELEX ou vers son historique Commission.
- **Question au demandeur :** Le demandeur veut-il suivre les actes préparatoires / REGDEL, ou uniquement les actes publiés sur EUR-Lex ?
- **Option après validation :** Créer un resolver REGDEL uniquement si ce périmètre est confirmé.
- **Décision :** À compléter

### R-022 — Ordre des liens potentiellement non déterministe

- **Module :** rts_download.py / ordre
- **Priorité :** P2
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Les URI sont d'abord stockées dans un set. candidate_links est construit depuis cet ensemble puis énuméré pour générer des noms incluant un index.
- **Éléments observés / preuve :** _extract_pdf_links retourne un set ; la récursion utilise enumerate(candidate_links).
- **Impact / risque :** Deux exécutions peuvent produire un ordre différent et donc des indices différents dans certains noms/manifest, malgré le hash d'URL.
- **Question au demandeur :** La reproductibilité exacte des noms et manifests est-elle une exigence ?
- **Option après validation :** Trier les URI avant énumération si une sortie déterministe est attendue.
- **Décision :** À compléter

### R-023 — Validation du PDF limitée dans le code d'origine

- **Module :** rts_download.py / validation fichier
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** download_rts_pdf vérifie l'HTTP status, écrit le flux et supprime un fichier vide, mais ne vérifie pas explicitement le Content-Type ni la signature %PDF-.
- **Éléments observés / preuve :** Le harnais local a ajouté cette vérification et le PDF CRR a bien répondu application/pdf / %PDF-1.4.
- **Impact / risque :** Une page HTML d'erreur renvoyée avec HTTP 200 pourrait être sauvegardée sous extension .pdf.
- **Question au demandeur :** Souhaite-t-on une validation stricte du contenu avant d'accepter un fichier ?
- **Option après validation :** Après accord, contrôler magic bytes, Content-Type, taille minimale et éventuellement parse PyPDF2.
- **Décision :** À compléter

### R-024 — Retry réseau limité au cas 429

- **Module :** rts_download.py / retry
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** download_rts_pdf réessaie sur HTTP 429 avec backoff. Les erreurs 500/502/503/504, coupures de connexion ou timeouts ne bénéficient pas d'une politique de retry uniforme.
- **Éléments observés / preuve :** Boucle de retry conditionnée à response.status_code == 429.
- **Impact / risque :** Fragilité sur une longue collecte ; faux échecs sur incidents transitoires.
- **Question au demandeur :** Quelle politique de retry est acceptable vis-à-vis d'EUR-Lex et de la Commission ?
- **Option après validation :** Session HTTP centralisée avec retry contrôlé, respect de Retry-After et limites par domaine.
- **Décision :** À compléter

### R-025 — Les erreurs sont peu structurées dans les sorties

- **Module :** rts_download.py / statut
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Les fonctions renvoient principalement 'Not Found', 'NA' ou impriment l'exception.
- **Éléments observés / preuve :** download_rts_pdf et process_rts_documents.
- **Impact / risque :** Impossible de distinguer facilement 404, 403, timeout, SSL, non-PDF, écriture disque, etc. dans un rapport de couverture.
- **Question au demandeur :** Le demandeur veut-il un registre d'erreurs exploitable et rejouable ?
- **Option après validation :** Persister error_type, http_status, exception_class, url, attempts, last_error et retryable.
- **Décision :** À compléter

### R-026 — Normalisation du type ELI par troncature à 3 caractères

- **Module :** eli_scraper.py
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** find_eli applique doc_type.lower()[:3]. Regulation devient reg, Directive devient dir. Cette logique ne distingue pas explicitement delegated/implementing à partir du libellé source.
- **Éléments observés / preuve :** Code de find_eli.
- **Impact / risque :** La stratégie peut fonctionner pour les actes principaux, mais la sémantique de type peut être insuffisante si le corpus doit distinguer reg_del, reg_impl, etc.
- **Question au demandeur :** Le demandeur attend-il la distinction juridique des sous-types ELI ou uniquement une résolution vers la ressource correcte ?
- **Option après validation :** Définir une table de mapping explicite des types supportés avant extension.
- **Décision :** À compléter

### R-027 — Une unique LegalResource est retournée sans vérification in_force

- **Module :** eli_scraper.py / statut
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Si find_eli trouve exactement une balise eli:LegalResource, il retourne directement son attribut about. La vérification is_in_force_eli n'intervient que lorsqu'il existe plusieurs resources.
- **Éléments observés / preuve :** Branche if len(legal_resources) == 1: return ...
- **Impact / risque :** Une ressource unique peut être considérée comme cible sans contrôle de statut explicite.
- **Question au demandeur :** La règle métier doit-elle être « dernière version disponible » ou « version en vigueur à la date de référence » ?
- **Option après validation :** Uniformiser la vérification de statut si le demandeur exige strictement la version en vigueur.
- **Décision :** À compléter

### R-028 — Absence de eli:in_force interprétée comme True

- **Module :** eli_scraper.py / statut inconnu
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** is_in_force_eli retourne True si la meta eli:in_force est absente.
- **Éléments observés / preuve :** if in_force_meta is None: return True.
- **Impact / risque :** Un statut inconnu est assimilé à « en vigueur », ce qui est une hypothèse fonctionnelle forte.
- **Question au demandeur :** Le demandeur accepte-t-il cette convention ou faut-il distinguer IN_FORCE / NOT_IN_FORCE / UNKNOWN ?
- **Option après validation :** Préférer un statut tri-valué et ne pas masquer l'incertitude si l'exactitude réglementaire est prioritaire.
- **Décision :** À compléter

### R-029 — Hypothèses sur la structure des URL ELI et profondeur fixe

- **Module :** eli_scraper.py / récursion ELI
- **Priorité :** P2
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Lors d'une récursion, le code découpe eli_url par '/' et suppose type/year/number aux positions 4/5/6. ELI_MAX_RECURSION=2.
- **Éléments observés / preuve :** Bloc eli_parts = eli_url.split('/') et contrôles de longueur.
- **Impact / risque :** Une variation de format d'URL ou une chaîne de remplacement plus longue peut interrompre la résolution ou produire un fallback sur la dernière ressource.
- **Question au demandeur :** Faut-il garantir la résolution historique/remplacement sur plus de deux sauts ?
- **Option après validation :** Décorréler le parsing d'URL de l'identité juridique et enregistrer chaque saut de résolution.
- **Décision :** À compléter

### R-030 — Liste de manifestations limitée à FMX4, PDF/A et XHTML

- **Module :** eli_scraper.py / formats
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _parse_manifestations reconnaît fmx4 -> xml, pdfa1a/pdfa2a -> pdf, xhtml -> html.
- **Éléments observés / preuve :** manifestation_types codé en dur.
- **Impact / risque :** Tout autre format de manifestation n'est pas téléchargé. Ce comportement peut être correct si le besoin est strictement XML/PDF/HTML, mais pas si « tous les formats » sont requis.
- **Question au demandeur :** Quels formats exacts sont contractuellement requis par le demandeur ? FORMEX complet seulement, ou toutes les manifestations disponibles ?
- **Option après validation :** Établir une matrice format/type MIME/manifestation avant extension.
- **Décision :** À compléter

### R-031 — Dépendance forte à la structure HTML/meta de la page ELI

- **Module :** eli_scraper.py / robustesse
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** scrape_eli_content recherche une meta typeof=eli:LegalResource puis une meta about=eli_ref property=eli:id_local.
- **Éléments observés / preuve :** Sélecteurs BeautifulSoup du module.
- **Impact / risque :** Un changement de markup peut casser l'extraction du CELEX même si la page reste accessible.
- **Question au demandeur :** Le projet doit-il privilégier des endpoints structurés/ELI/RDF plutôt que le scraping HTML lorsque possible ?
- **Option après validation :** Ajouter des tests contractuels et une stratégie de fallback après accord.
- **Décision :** À compléter

### R-032 — N_JOBS=-1 peut générer une charge réseau élevée

- **Module :** eli_scraper.py / parallélisme
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** scrape_documents_parallel utilise joblib avec N_JOBS=-1 par défaut, soit tous les cœurs.
- **Éléments observés / preuve :** config.N_JOBS=-1 et Parallel(n_jobs=n_jobs).
- **Impact / risque :** Le nombre de requêtes concurrentes peut être trop élevé pour EUR-Lex/Commission ou pour le proxy d'entreprise, surtout après récursion.
- **Question au demandeur :** Existe-t-il une limite de concurrence recommandée par l'environnement cible ?
- **Option après validation :** Découpler parallélisme CPU et concurrence HTTP ; rendre la concurrence réseau explicite et bornée.
- **Décision :** À compléter

### R-033 — Étape 2 alimentée par df_main + df_related direct seulement

- **Module :** eli_scraper.py / périmètre étape 2
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** eli_scraper.run concatène les colonnes Type/Year/Number des sources et Related_to_* présentes dans df_links.
- **Éléments observés / preuve :** La récursion PDF d'étape 1 ne renvoie pas toutes les relations enfant dans df_links ; de plus une reprise --from-step 2 recharge le fichier source et perd les Related_to_*.
- **Impact / risque :** Des documents téléchargés pendant la récursion PDF peuvent ne jamais être envoyés à ELI, selon leur mode de découverte et la manière de reprendre la pipeline.
- **Question au demandeur :** Quelle doit être l'unique source de vérité pour la file de documents à enrichir via ELI ?
- **Option après validation :** Définir un registre canonique de ressources découvertes avec statut DISCOVERED / DOWNLOADED / ELI_RESOLVED / PARSED.
- **Décision :** À compléter

### R-034 — Le module de production se concentre sur enacting.terms

- **Module :** xml_parser.py / couverture
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** RegDocument recherche enacting.terms puis ajoute uniquement les divisions et articles qu'il contient. Le module principal fourni ne contient pas de classe Annex ni de bloc Preamble.
- **Éléments observés / preuve :** xml_parser.py du code EKB_rpc ; à l'inverse, le notebook xml_parser_for_Regulation_2013_575... contient des expérimentations pour annexes et préambule.
- **Impact / risque :** Le JSON/TXT produit par le module peut être incomplet pour les actes dont des éléments importants se trouvent dans le préambule, les considérants ou les annexes.
- **Question au demandeur :** Le corpus cible doit-il préserver uniquement les articles normatifs ou l'intégralité FORMEX ?
- **Option après validation :** Ne pas fusionner le notebook dans le module avant validation du périmètre ; utiliser le notebook comme preuve de concept à discuter.
- **Décision :** À compléter

### R-035 — Hypothèses structurelles strictes sur les balises

- **Module :** xml_parser.py / structure FORMEX
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Article lit soup.attrs['identifier']; Division suppose tag.ti.p et éventuellement tag.sti.p.
- **Éléments observés / preuve :** Accès directs aux attributs et sous-balises dans les constructeurs.
- **Impact / risque :** Une variante FORMEX, une annexe ou une structure atypique peut lever une exception et faire ignorer un fichier complet.
- **Question au demandeur :** Quel niveau de tolérance aux variantes FORMEX est requis ?
- **Option après validation :** Ajouter des parseurs tolérants + tests sur plusieurs familles d'actes après définition du corpus de référence.
- **Décision :** À compléter

### R-036 — Tables, formules, images et structure riche sont aplaties en texte

- **Module :** xml_parser.py / fidélité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** GenericTag parcourt récursivement les balises et produit essentiellement une représentation textuelle. Le modèle de sortie est article -> text + metadata.
- **Éléments observés / preuve :** Aucune structure dédiée aux tableaux, cellules fusionnées, images, formules, notes ou pièces jointes dans le module principal.
- **Impact / risque :** Si le besoin final exige une restitution FORMEX exhaustive ou une publication fidèle, l'information de structure peut être perdue avant Confluence.
- **Question au demandeur :** Le demandeur attend-il une base de recherche textuelle ou une reproduction structurée/exhaustive du document ?
- **Option après validation :** Décider d'abord le niveau de fidélité cible ; si exhaustif, conserver un AST/DOM réglementaire structuré en plus du texte de recherche.
- **Décision :** À compléter

### R-037 — Tous les XML du dossier sont concaténés sans rôle explicite

- **Module :** xml_parser.py / fichiers multiples
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** from_xml_to_json traite chaque fichier *.xml du dossier et concatène doc.dump() dans une seule liste.
- **Éléments observés / preuve :** Boucle sur xml_files puis list_dict.extend(doc.dump()).
- **Impact / risque :** Selon le contenu du ZIP FMX4, on peut avoir plusieurs composants (document, annexes, métadonnées) sans savoir lesquels sont complémentaires, redondants ou non normatifs.
- **Question au demandeur :** Faut-il reconstruire un document FORMEX multi-fichiers avec ordre et rôle explicites ?
- **Option après validation :** Introduire un manifest de composants et une classification des fichiers avant agrégation.
- **Décision :** À compléter

### R-038 — create_id dépend de l'ordre d'insertion des métadonnées

- **Module :** xml_parser.py / identifiants
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** create_id parcourt metadata.items(), inverse la liste puis retourne id_components[:-1].
- **Éléments observés / preuve :** Implémentation de create_id.
- **Impact / risque :** Ajouter/reordonner une métadonnée peut modifier les IDs, donc casser la stabilité des chunks/pages/références entre versions.
- **Question au demandeur :** Les IDs doivent-ils être stables et indépendants de l'ordre des champs ?
- **Option après validation :** Définir un schéma canonique d'identité (CELEX + hiérarchie + article + source + chunk) après validation.
- **Décision :** À compléter

### R-039 — Import LangChain historique

- **Module :** chunking.py / dépendance
- **Priorité :** P2
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le module fourni importe RecursiveCharacterTextSplitter depuis langchain.text_splitter.
- **Éléments observés / preuve :** Le package actuel installé pour les tests expose langchain_text_splitters. Le harnais local a dû adapter l'import.
- **Impact / risque :** Échec d'import avec des versions récentes si le package monolithique langchain n'est pas installé ou si l'API a changé.
- **Question au demandeur :** Le projet souhaite-t-il figer les versions historiques ou migrer vers le package dédié ?
- **Option après validation :** Décision technique à prendre avec un requirements verrouillé et tests de non-régression du découpage.
- **Décision :** À compléter

### R-040 — Regex de références récursives limitée aux Regulations/Directives

- **Module :** chunking.py / CELEX
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _CELEX_REGEX accepte 3YYYY(R|L)NNNN et _REGULATION_TYPE_MAP ne connaît que R/L.
- **Éléments observés / preuve :** Le corpus réel testé contient au moins une Decision CELEX 32021D1753.
- **Impact / risque :** Les Decisions et autres types explicites présents dans le texte JSON ne déclenchent pas la récursion de niveau suivant.
- **Question au demandeur :** Même question de périmètre que R-012 : quels types CELEX doivent alimenter le graphe récursif ?
- **Option après validation :** Définir une taxonomie commune utilisée par extraction PDF, ELI, parsing et chunking.
- **Décision :** À compléter

### R-041 — Toute référence CELEX textuelle devient candidate au téléchargement

- **Module :** chunking.py / sémantique
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** collect_all_references extrait les CELEX présents dans le texte, puis run_recursive_references télécharge toute référence dont le dossier n'existe pas encore.
- **Éléments observés / preuve :** Aucune classification de relation (amendment, citation, définition, historique, simple mention) avant téléchargement.
- **Impact / risque :** Le graphe peut s'étendre à des actes seulement cités, hors périmètre métier, et générer une explosion du corpus.
- **Question au demandeur :** La règle métier est-elle « suivre toutes les citations » ou seulement certaines relations juridiques / catégories ?
- **Option après validation :** Conserver la logique actuelle jusqu'à décision ; proposer ensuite un filtre par relation/scope si demandé.
- **Décision :** À compléter

### R-042 — La provenance détaillée des références n'est pas persistée comme graphe global

- **Module :** chunking.py / provenance
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** extract_external_references renvoie un Set de tuples type/year/number. L'article/chunk exact ayant produit la référence n'est pas transporté dans cette structure de récursion.
- **Éléments observés / preuve :** La collecte agrège dans un set global avant téléchargement.
- **Impact / risque :** Après enrichissement, on sait qu'un CELEX a été découvert quelque part mais pas nécessairement depuis quel article/chunk dans l'artefact de récursion.
- **Question au demandeur :** Le demandeur a-t-il besoin d'un graphe explicable article -> référence -> document cible ?
- **Option après validation :** Persister chaque arête avec source_celex, source_article, chunk_id, target_celex, pattern et profondeur.
- **Décision :** À compléter

### R-043 — Sémantique de MAX_DEPTH à clarifier

- **Module :** chunking.py / profondeur
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** run_recursive_references boucle for depth in range(1, max_depth) et affiche niveau depth+1. Le niveau initial est traité séparément avant cette boucle.
- **Éléments observés / preuve :** Structure run() : chunking initial puis run_recursive_references.
- **Impact / risque :** Risque de confusion sur ce que signifie MAX_DEPTH=4 (nombre total de niveaux vs nombre de sauts supplémentaires).
- **Question au demandeur :** Comment le demandeur définit-il le niveau 1 et la profondeur maximale ?
- **Option après validation :** Formaliser la convention avec un exemple A->B->C->D et tests de profondeur.
- **Décision :** À compléter

### R-044 — Cache de pages indexé uniquement par titre

- **Module :** confluencer.py / cache
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** self._page_cache est Dict[str, str] avec title -> page_id. get_page_id retourne le cache avant de tenir compte de ancestor_id.
- **Éléments observés / preuve :** Implémentation ConfluenceClient.get_page_id.
- **Impact / risque :** Deux pages portant le même titre sous des parents différents peuvent être confondues ; risque de mise à jour au mauvais endroit.
- **Question au demandeur :** Les titres peuvent-ils se répéter entre règlements/divisions/articles ? Très probable pour des titres génériques.
- **Option après validation :** Indexer le cache par (space, parent_id, title) et tester les collisions avant publication réelle.
- **Décision :** À compléter

### R-045 — Compteurs created/updated inexacts

- **Module :** confluencer.py / statistiques
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** publish_regulation appelle create_or_update_page puis incrémente stats['created'] sans savoir si la fonction a créé ou mis à jour la page.
- **Éléments observés / preuve :** create_or_update_page retourne seulement l'id de page ; le caller fait stats['created'] += 1.
- **Impact / risque :** Le bilan de publication peut annoncer des créations alors qu'il s'agit de mises à jour.
- **Question au demandeur :** Les métriques de publication doivent-elles être auditables ?
- **Option après validation :** Faire retourner l'action (created/updated) et stocker les IDs/versions par page.
- **Décision :** À compléter

### R-046 — Publication limitée au niveau 1 des divisions

- **Module :** confluencer.py / hiérarchie
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** publish_regulation groupe les chunks par metadata['level 1'], crée cette page, puis place directement les articles dessous. Les métadonnées level 2, level 3, etc. ne reconstruisent pas l'arborescence complète.
- **Éléments observés / preuve :** level1_groups uniquement dans publish_regulation.
- **Impact / risque :** Perte de la structure juridique fine (Titre > Chapitre > Section > Sous-section...) dans Confluence.
- **Question au demandeur :** La hiérarchie Confluence doit-elle reproduire exactement le document ou rester volontairement simplifiée ?
- **Option après validation :** Définir le modèle de navigation cible avant de développer une création récursive de pages.
- **Décision :** À compléter

### R-047 — Texte injecté dans le storage HTML sans échappement complet

- **Module :** confluencer.py / HTML
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** _build_article_body applique clean_html_entities puis remplace les retours ligne par <br/>, et insère le texte dans <p>...</p>. Il n'effectue pas un escape HTML/XML général.
- **Éléments observés / preuve :** Construction directe parts.append(f'<p>{text_html}</p>').
- **Impact / risque :** Des caractères <, >, &, ou fragments ressemblant à du markup peuvent casser le storage format ou être interprétés comme balises.
- **Question au demandeur :** Le contenu doit-il être publié comme texte littéral sécurisé ou comme storage markup contrôlé ?
- **Option après validation :** Échapper le texte par défaut et n'autoriser que du markup généré par un renderer maîtrisé.
- **Décision :** À compléter

### R-048 — Le modèle Confluence actuel ne publie ni tables structurées, ni images, ni pièces jointes

- **Module :** confluencer.py / fidélité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le corps d'article est une suite de paragraphes texte. Aucune gestion d'attachments, tableaux, images ou objets FORMEX n'est présente.
- **Éléments observés / preuve :** _build_article_body travaille uniquement sur chunk['text'].
- **Impact / risque :** Si le besoin est une restitution réglementaire fidèle, la publication est nécessairement dégradée. Si le besoin est seulement recherche/lecture textuelle, cela peut être acceptable.
- **Question au demandeur :** Quel niveau de fidélité est requis dans Confluence : index textuel, lecture juridique complète, ou reproduction quasi-identique ?
- **Option après validation :** Décider la cible éditoriale avant de modifier xml_parser et confluencer en profondeur.
- **Décision :** À compléter

### R-049 — Mise à jour destructive potentielle du body

- **Module :** confluencer.py / mise à jour
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** update_page remplace le body.storage complet avec le contenu généré et incrémente la version.
- **Éléments observés / preuve :** Payload PUT contient uniquement le nouveau body calculé.
- **Impact / risque :** Des modifications manuelles ajoutées par des utilisateurs dans une page générée peuvent être écrasées au prochain run.
- **Question au demandeur :** Les pages générées sont-elles entièrement gérées par la pipeline ou coéditées manuellement ?
- **Option après validation :** Choisir une politique : pages 100% managed, zones générées identifiées, ou merge contrôlé.
- **Décision :** À compléter

### R-050 — Absence d'un registre canonique de ressources et relations

- **Module :** Architecture / identité
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Les informations sont réparties entre l'Excel source, RTS_links.xlsx, download_manifest.json, dossiers locaux, JSON parsés et chunks.
- **Éléments observés / preuve :** Chaque étape possède son propre artefact, mais il n'existe pas de modèle canonique unique liant source -> lien -> CELEX -> ELI -> fichier -> parse -> chunk -> page Confluence.
- **Impact / risque :** Déduplication, reprise, audit de provenance et calcul de couverture deviennent complexes.
- **Question au demandeur :** Le demandeur attend-il une knowledge base auditable avec identité unique et graphe de provenance ?
- **Option après validation :** Après validation, définir Resource, Relation, Manifestation, Artifact, ProcessingEvent et Publication comme entités de premier ordre.
- **Décision :** À compléter

### R-051 — La notion de version consolidée / date de validité n'est pas persistée comme donnée métier explicite

- **Module :** Architecture / versions
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** find_eli cherche une ressource à une reference_date et scrape_eli_content télécharge le contenu, mais le pipeline ne construit pas un registre détaillé des versions avec date, statut, provenance et relation à l'acte de base.
- **Éléments observés / preuve :** Les sorties principales sont dossiers de contenu et JSON d'articles ; aucune table de version consolidée dédiée n'est générée par ce code.
- **Impact / risque :** Difficile de répondre ensuite à « quelle version a été utilisée et valable à quelle date ? » ou de rejouer historiquement de façon auditable.
- **Question au demandeur :** Le demandeur exige-t-il seulement la dernière version courante ou un historique de toutes les versions consolidées ?
- **Option après validation :** Formaliser l'identité versionnée avant d'étendre la collecte.
- **Décision :** À compléter

### R-052 — Usage d'URL EN sans validation explicite de la langue réelle du contenu

- **Module :** Architecture / langue
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Les URLs de notice et de téléchargement ciblent /EN/, mais aucun contrôle post-téléchargement ne certifie que chaque composant FORMEX/PDF/HTML est effectivement anglais.
- **Éléments observés / preuve :** Aucun champ language validation ou content-language check dans les modules fournis.
- **Impact / risque :** Un fallback, un fichier multi-langue ou une anomalie de manifestation peut introduire du contenu non anglais sans être signalé.
- **Question au demandeur :** Une garantie 100% anglais est-elle contractuelle ?
- **Option après validation :** Ajouter metadata language + validation automatique si exigé.
- **Décision :** À compléter

### R-053 — Pas de rapport de couverture et d'éléments non résolus consolidé

- **Module :** Architecture / couverture
- **Priorité :** P1
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Chaque module imprime des succès/échecs, mais il n'existe pas un rapport global indiquant, par source, combien de liens ont été vus, résolus, téléchargés, parsés et publiés.
- **Éléments observés / preuve :** Les sorties sont fragmentées ; les erreurs sont surtout des prints.
- **Impact / risque :** Impossible de prouver facilement l'exhaustivité ou de concentrer les reprises sur les lacunes.
- **Question au demandeur :** Le demandeur souhaite-t-il un KPI de couverture par étape et par type de référence ?
- **Option après validation :** Créer un coverage report après décision sur le modèle canonique.
- **Décision :** À compléter

### R-054 — Absence de suite de tests automatisés de non-régression dans le code fourni

- **Module :** Architecture / tests
- **Priorité :** P0
- **Statut :** À discuter — aucun changement
- **Comportement actuel :** Le code fourni comprend des notebooks ciblés et des scripts de pipeline, mais pas une suite pytest couvrant les contrats critiques des modules.
- **Éléments observés / preuve :** Les validations actuelles ont été réalisées avec tests_manual sur le poste local.
- **Impact / risque :** Toute correction de regex, récursion, parser FORMEX ou Confluence peut casser un cas existant sans détection immédiate.
- **Question au demandeur :** Peut-on constituer un jeu de fixtures représentatif approuvé par le demandeur ?
- **Option après validation :** Après arbitrage fonctionnel, convertir les observations validées en tests de non-régression avant changement de code.
- **Décision :** À compléter

## 4. Questions structurantes

1. Périmètre documentaire : uniquement Regulation/Directive, ou aussi Decision et autres familles CELEX ?
2. Les 3 catégories non-CELEX observées (PDF Commission, ZIP annexe, REGDEL) font-elles partie du corpus à conserver/résoudre ?
3. La récursion PDF actuelle doit-elle rester strictement telle quelle, ou les CELEX découverts doivent-ils basculer directement vers ELI ?
4. RTS_links.xlsx doit-il contenir uniquement les relations directes des PDF sources, ou toutes les relations découvertes à toutes les profondeurs ?
5. Le besoin porte-t-il sur la dernière version en vigueur, une version à date, ou l'historique complet des consolidations ?
6. Quels formats sont obligatoires : FORMEX/XML, PDF, HTML uniquement, ou toutes les manifestations disponibles ?
7. Le parsing doit-il conserver l'intégralité structurée (préambule, considérants, annexes, tableaux, images, formules) ou seulement le texte des articles ?
8. La récursion sur références textuelles doit-elle suivre toutes les citations ou seulement certains types de relations juridiques ?
9. Quel niveau de profondeur et quelles limites de volume sont acceptables ?
10. La publication Confluence doit-elle reproduire toute la hiérarchie juridique ou une structure simplifiée ?
11. Les pages Confluence sont-elles entièrement gérées par la pipeline ou peuvent-elles être éditées manuellement ?
12. Quels niveaux de traçabilité, de couverture, d'audit et de rejouabilité sont attendus ?

## 5. Démarche après arbitrage

1. Conserver la baseline EKB_rpc telle quelle jusqu'à la réunion de décision.
2. Classer chaque remarque en ACCEPTÉE / REJETÉE / REPORTÉE / À INVESTIGUER.
3. Transformer chaque décision acceptée en exigence vérifiable et en test de non-régression avant changement du code.
4. Faire les modifications par lots cohérents : identité & types CELEX ; inventaire/récursion RTS ; ELI & versions ; FORMEX ; chunking ; Confluence ; observabilité.
5. Rejouer les tests manuels et automatisés sur le cas CRR 32013R0575, puis sur plusieurs familles de textes avant exécution des 19 lignes.
6. Documenter les écarts de couverture restants et obtenir une nouvelle validation avant lancement à grande échelle.