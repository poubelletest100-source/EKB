# EKB RPC — ordre de test manuel

Projet :
`C:\Users\amine\Documents\EURLEX-1008\ekb rpc`

## Pré-requis

```cmd
cd /d "C:\Users\amine\Documents\EURLEX-1008\ekb rpc"
.venv\Scripts\activate
```

Le fichier source doit être :

```text
C:\Users\amine\Documents\EURLEX-1008\ekb rpc\TEXTS_EURLEX.xlsx
```

## Test 0 — configuration seulement

```cmd
python tests_manual\test_00_config.py
```

Aucune requête HTTP.

## Test 1 — lecture et normalisation Excel

```cmd
python tests_manual\test_01_excel.py
```

Aucune requête HTTP.

## Test 2 — connectivité HTTP EUR-Lex

```cmd
python tests_manual\test_02_http.py
```

Une seule requête vers la page d'accueil EUR-Lex.

## Test 3 — téléchargement d'un seul PDF

```cmd
python tests_manual\test_03_one_pdf.py
```

Télécharge uniquement la première ligne du fichier Excel.

## Test 4 — extraction des liens du PDF local

```cmd
python tests_manual\test_04_extract_links.py
```

Aucune requête HTTP : le PDF du test 3 est lu localement.

## Test 5 — résolution ELI d'un seul texte

```cmd
python tests_manual\test_05_eli_resolution.py
```

Ne télécharge pas encore les manifestations XML/PDF/HTML.

## Paramètres réseau optionnels

Proxy explicite :

```cmd
set EKB_PROXY_URL=http://proxy:8080
```

ou avec identifiants :

```cmd
set EKB_PROXY_URL=http://<username>:<password>@proxy:8080
```

Certificat CA d'entreprise :

```cmd
set EKB_CA_BUNDLE=C:\chemin\certificat_entreprise.pem
```

Désactiver temporairement la vérification SSL uniquement pour diagnostiquer :

```cmd
set EKB_VERIFY_SSL=0
```

Ne pas conserver ce réglage en utilisation normale.

## Confluence

Confluence est volontairement désactivé.

Il ne sera activé que plus tard avec :

```cmd
set EKB_CONFLUENCE_ENABLED=1
set EKB_CONFLUENCE_URL=...
set EKB_CONFLUENCE_SPACE_KEY=...
set EKB_CONFLUENCE_USER=...
set EKB_CONFLUENCE_PASSWORD=...
```
