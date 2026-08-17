STEPS



cd /d "C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc"



py -3.12 -m venv .venv



.venv\\Scripts\\activate



python -m pip install --upgrade pip



python -m pip install -r requirements.txt









pandas

openpyxl

requests

beautifulsoup4

lxml

joblib

PyPDF2

langchain-text-splitters





\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*



(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python -c "import pandas; import openpyxl; import requests; import bs4; import lxml; import joblib; import PyPDF2; import langchain\_text\_splitters; print('OK - toutes les dependances sont importables')"

OK - toutes les dependances sont importables



\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*

(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_00\_config.py

PROJECT\_ROOT        = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc

REF\_FILE\_PATH       = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\TEXTS\_EURLEX.xlsx

Excel existe        = True

DATA\_PATH           = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data

PROXY explicite     = None

VERIFY SSL          = True

CA bundle           = None

Confluence activé   = False

Problèmes config    = \[]



\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*

(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_00\_config.py

PROJECT\_ROOT        = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc

REF\_FILE\_PATH       = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\TEXTS\_EURLEX.xlsx

Excel existe        = True

DATA\_PATH           = C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data

PROXY explicite     = None

VERIFY SSL          = True

CA bundle           = None

Confluence activé   = False

Problèmes config    = \[]



(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_01\_excel.py

Nombre de lignes : 19

Colonnes : \['CELEX', 'Type', 'Year', 'Number', 'URL\_RTS', 'filename', 'Order', 'Category', 'Name', 'Code', 'Id']



&#x20;    CELEX       Type  Year  Number                                                                                                                                      URL\_RTS       filename  Order                 Category  Name  Code        Id

32013R0575 Regulation  2013     575             https://finance.ec.europa.eu/document/download/106e090a-1ce3-4e48-8a7c-bf7cbea839a9\_en?filename=crr-level-2-measures-full\_en.pdf 32013R0575.pdf      1      Banking supervision   CRR   CRR  2013\_575

32013L0036  Directive  2013      36            https://finance.ec.europa.eu/document/download/a409de8b-4c2d-40b7-8407-f7430b73bc52\_en?filename=crd4-level-2-measures-full\_en.pdf 32013L0036.pdf      2      Banking supervision   CRD   CRD   2013\_36

32013R1024 Regulation  2013    1024  https://finance.ec.europa.eu/document/download/2c50ca59-498b-4148-96a6-c136e4d479b4\_en?filename=ssm-regulation-level-2-measures-full\_en.pdf 32013R1024.pdf      3      Banking supervision   SSM   NaN 2013\_1024

32014R0468 Regulation  2014     468                                                                     https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32014R0468 32014R0468.pdf      4      Banking supervision   NaN   NaN  2014\_468

32002L0087  Directive  2002      87                                                                     https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32002L0087 32002L0087.pdf      5      Banking supervision FICOD FICOD   2002\_87

32014L0049  Directive  2014      49                                                                     https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32014L0049 32014L0049.pdf      6      Banking supervision  DGSD  DGSD   2014\_49

32022R2554 Regulation  2022    2554            https://finance.ec.europa.eu/document/download/7a2d42d8-4b48-4e2e-9b4c-c4e9107686d1\_en?filename=dora-level-2-measures-full\_en.pdf 32022R2554.pdf      7      Banking supervision  DORA  DORA 2022\_2554

32010R1093 Regulation  2010    1093                                                                     https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32010R1093 32010R1093.pdf      8      Banking supervision   NaN   NaN 2010\_1093

32009L0065  Directive  2009      65 https://finance.ec.europa.eu/document/download/ba660735-1cbd-4bf6-b611-b92f2fb080e9\_en?filename=ucits-directive-level-2-measures-full\_en.pdf 32009L0065.pdf      9 Funds \& Asset management UCITS UCITS   2009\_65

32011L0061  Directive  2011      61           https://finance.ec.europa.eu/document/download/312d4f0b-eeaf-4913-b696-21d1164f3eaf\_en?filename=aifmd-level-2-measures-full\_en.pdf 32011L0061.pdf     10 Funds \& Asset management AIFMD AIFMD   2011\_61



Types de documents :

Type

Regulation    13

Directive      6







=====>

Ce test va appeler load\_reference\_excel() de modules.rts\_download et vérifier notamment :



CELEX

Type

Year

Number

URL\_RTS

filename



La nouvelle version accepte soit une colonne CELEX, soit le triplet Type / Year / Number, et génère une URL EUR-Lex si nécessaire. C’est l’adaptation que nous avons faite par rapport au code initial.



La sortie devrait ressembler à :



Nombre de lignes : ...



Colonnes : \['CELEX', 'Type', 'Year', 'Number', 'URL\_RTS', 'filename', ...]



32013R0575 Regulation 2013 575 https://eur-lex... 32013R0575.pdf

...



Puis :



Types de documents :

Regulation    ...

Directive     ...

…





======================================>

Le Test 1 est validé.



Ton fichier TEXTS\_EURLEX.xlsx est correctement chargé et normalisé :



19 lignes détectées ;

13 Regulation ;

6 Directive ;

tous les CELEX sont correctement reconstruits, par exemple 32013R0575, 32013L0036, 32013R1024 ;

les noms de fichiers sont cohérents (32013R0575.pdf, etc.) ;

les colonnes métier originales (Order, Category, Name, Code, Id) sont bien conservées ;

aucune famille de document non supportée n’apparaît pour l’instant.



Un point intéressant ressort aussi de ton fichier : il contient deux types d’URL source. Certaines lignes, comme CRR/CRD/DORA/UCITS/AIFMD, pointent vers des PDF finance.ec.europa.eu de level-2 measures ; d’autres lignes sans URL spécifique ont reçu automatiquement une URL PDF directe EUR-Lex. C’est exactement le comportement voulu pour cette première étape.



On passe donc au Test 2 : vérifier uniquement la connexion HTTP vers EUR-Lex, sans téléchargement de

\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*

On passe donc au Test 2 : vérifier uniquement la connexion HTTP vers EUR-Lex, sans téléchargement de document.



Exécute :



python tests\_manual\\test\_02\_http.py



Résultat attendu, approximativement :



URL              : https://eur-lex.europa.eu/

HTTP status      : 200

Content-Type     : text/html...

Taille réponse   : ...

TEST HTTP EUR-LEX: OK



Ce test est important parce qu’il isole complètement la couche réseau : si ça échoue, on saura que le problème est proxy/SSL/certificat/HTTP, et non l’Excel, le parsing ou les téléchargements.



Après celui-ci, je te propose d’ajouter un petit Test 2b pour finance.ec.europa.eu, car la première ligne de ton Excel (32013R0575) pointe vers ce domaine. Ainsi, avant même de télécharger le premier PDF, on aura validé séparément les deux hôtes réellement utilisés par URL\_RTS.



==============>

**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_02\_http.py**

**URL              : https://eur-lex.europa.eu/**

**HTTP status      : 200**

**Content-Type     : text/html; charset=UTF-8**

**Taille réponse   : 12431**

**TEST HTTP EUR-LEX: OK**



=========>

Parfait, le Test 2 est validé : la couche HTTP vers EUR-Lex fonctionne correctement depuis ton environnement.



On sait maintenant que :



DNS/Internet fonctionne ;

HTTPS vers eur-lex.europa.eu fonctionne ;

la vérification SSL ne bloque pas ;

la session requests configurée dans http\_client.py fonctionne ;

EUR-Lex répond bien en 200.



La prochaine étape logique est effectivement de tester le second domaine réellement présent dans ton Excel : finance.ec.europa.eu, avant de lancer le premier téléchargement PDF.



\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*



**Crée ce fichier :**



**tests\_manual\\test\_02b\_finance\_http.py**





Puis exécute :



**python tests\_manual\\test\_02b\_finance\_http.py**



Ce test ne sauvegarde rien sur disque. Il vérifie seulement que l’URL finance.ec.europa.eu renvoie réellement un PDF, notamment grâce au marqueur :



%PDF-



Si ce test passe, on enchaînera avec le Test 3 : téléchargement réel d’un seul PDF, donc uniquement le premier document de ton Excel.





==================>

**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_02b\_finance\_http.py**

**CELEX            : 32013R0575**

**URL testée       : https://finance.ec.europa.eu/document/download/106e090a-1ce3-4e48-8a7c-bf7cbea839a9\_en?filename=crr-level-2-measures-full\_en.pdf**

**HTTP status      : 200**

**URL finale       : https://finance.ec.europa.eu/document/download/106e090a-1ce3-4e48-8a7c-bf7cbea839a9\_en?filename=crr-level-2-measures-full\_en.pdf**

**Content-Type     : application/pdf**

**Content-Length   : None**

**Premiers octets  : b'%PDF-1.4'**

**TEST FINANCE PDF : OK**





**============>**

**Parfait. Test 2b validé : l’accès HTTP aux deux sources réellement utilisées par ton Excel fonctionne.**



**Pour finance.ec.europa.eu, on a confirmé :**



**HTTP status      : 200**

**Content-Type     : application/pdf**

**Premiers octets  : b'%PDF-1.4'**



Donc ce n’est pas une page HTML déguisée en PDF : le serveur renvoie bien un vrai fichier PDF.



À ce stade :



Test 0   Configuration locale             OK

Test 1   Lecture TEXTS\_EURLEX.xlsx        OK

Test 2   HTTP eur-lex.europa.eu           OK

Test 2b  HTTP finance.ec.europa.eu        OK

Test 3   Téléchargement d'un PDF          À TESTER

\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*





Test 3 — télécharger réellement un seul PDF



Nous allons maintenant tester download\_rts\_pdf() de modules.rts\_download, qui correspond à la première grande fonction de téléchargement de ta pipeline. Dans le code initial, cette fonction télécharge les PDF RTS avant l’extraction de leurs liens.



Exécute simplement :



python tests\_manual\\test\_03\_one\_pdf.py



Le script prend volontairement la première ligne de ton Excel :



CELEX : 32013R0575



donc le PDF CRR Level 2 measures.



Il devrait produire quelque chose comme :



CELEX : 32013R0575

URL   : https://finance.ec.europa.eu/document/download/...



Résultat : 32013R0575.pdf



Fichier :

C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\in\_RTS\\32013R0575.pdf



Taille : .... octets



Et physiquement tu devrais avoir :



C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc

└── data

&#x20;   └── in\_RTS

&#x20;       └── 32013R0575.pdf



Notre nouvelle download\_rts\_pdf() effectue en plus une vérification importante : après téléchargement, elle contrôle les cinq premiers octets :



%PDF-



Le fichier n'est donc conservé que s'il s'agit réellement d'un PDF.



Ce que nous ne faisons toujours pas



Ce test ne fait pas encore :



extraction des liens du PDF

→ téléchargement des textes liés

→ récursion

→ recherche ELI

→ FORMEX/XML

→ parsing XML

→ chunking

→ Confluence



On teste réellement une fonction à la fois.



Exécute donc maintenant :



python tests\_manual\\test\_03\_one\_pdf.py



et donne-moi toute la sortie. Ensuite, sans refaire de téléchargement, le Test 4 ouvrira ce même PDF localement et nous regarderons précisément quels liens EUR-Lex/CELEX la fonction d'extraction arrive à récupérer.





**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_03\_one\_pdf.py**

**CELEX : 32013R0575**

**URL   : https://finance.ec.europa.eu/document/download/106e090a-1ce3-4e48-8a7c-bf7cbea839a9\_en?filename=crr-level-2-measures-full\_en.pdf**

**Résultat : 32013R0575.pdf**

**Fichier : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\in\_RTS\\32013R0575.pdf**

**Taille  : 242721 octets**



========================================>

***Parfait. Test 3 validé : download\_rts\_pdf() fonctionne correctement sur un vrai PDF finance.ec.europa.eu.***



***On a maintenant :***



***Test 0   Configuration locale                 OK***

***Test 1   Lecture / normalisation Excel        OK***

***Test 2   HTTP EUR-Lex                         OK***

***Test 2b  HTTP finance.ec.europa.eu            OK***

***Test 3   Téléchargement d'un PDF              OK***

***Test 4   Extraction des liens du PDF          À TESTER***



***Le fichier de 242 721 octets est bien enregistré ici :***



***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\in\_RTS\\32013R0575.pdf***



\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*

Test 4 — extraction des liens du PDF local



Maintenant, aucun appel Internet. On teste uniquement la capacité de rts\_download.py à ouvrir ce PDF et à récupérer ses annotations /URI, puis à reconnaître les liens contenant des CELEX.



Exécute :



python tests\_manual\\test\_04\_extract\_links.py



Le test utilise :



extract\_links(filename, pdf\_dir)



sur :



32013R0575.pdf



et devrait produire des colonnes telles que :



filename

Related\_to\_URL

Related\_to\_Type

Related\_to\_Year

Related\_to\_Number

Related\_to\_CELEX

Point important à observer



Ce test est particulièrement intéressant parce que le PDF CRR Level 2 measures peut contenir plusieurs sortes de liens :



EUR-Lex avec CELEX

finance.ec.europa.eu

autres pages web

PDF directs

éventuellement des liens sans CELEX explicite



Notre fonction actuelle extract\_links() ne conserve dans son DataFrame final que les liens dont elle arrive à déduire un CELEX.



C'est exactement quelque chose que nous devons auditer avant d'aller plus loin : je veux vérifier si elle récupère réellement tous les textes réglementaires référencés ou si notre regex CELEX est trop restrictive.



Exécute donc :



python tests\_manual\\test\_04\_extract\_links.py



et colle-moi toute la sortie. Selon le résultat, on décidera si extract\_links() peut être validée telle quelle ou si elle doit être renforcée avant de tester la récursion.







=========================================>



**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_04\_extract\_links.py**

&#x20;     **filename                                                       Related\_to\_URL Related\_to\_Type  Related\_to\_Year  Related\_to\_Number Related\_to\_CELEX**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32017R0208      Regulation             2017                208       32017R0208**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R2058      Regulation             2022               2058       32022R2058**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32025R0789      Regulation             2025                789       32025R0789**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R0954      Regulation             2022                954       32022R0954**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32022R1622      Regulation             2022               1622       32022R1622**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32014R1317      Regulation             2014               1317       32014R1317**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32018R0728      Regulation             2018                728       32018R0728**

**32013R0575.pdf https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32023R0206      Regulation             2023                206       32023R0206**

**.**

**.**

**.**

**Nombre de lignes : 103**



**=========================================================================================================================================================================>**



***Le Test 4 est validé, et le résultat est très intéressant : le PDF CRR contient 103 liens CELEX exploitables, dont 102 Regulations et 1 Decision (32021D1753). Il n’y a aucune Directive dans ce PDF précis.***



***Donc notre chaîne actuelle sait correctement faire :***



***PDF CRR Level-2***

&#x20;     ***│***

&#x20;     ***├── annotation URI***

&#x20;     ***│***

&#x20;     ***├── détection CELEX***

&#x20;     ***│***

&#x20;     ***├── décodage du type R / L / D***

&#x20;     ***│***

&#x20;     ***└── 103 textes juridiques identifiés***



***Mais je ne veux pas encore tester la récursion PDF telle qu’elle est codée, car ce résultat met en évidence un problème d’architecture important.***



***Le problème potentiel***



***Actuellement, download\_related\_rts\_recursive() considère qu’un lien comme :***



***https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32017R0208***



***peut être transformé en :***



***https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32017R0208***



***puis téléchargé comme un nouveau PDF à explorer récursivement.***



***Avec ton CRR, cela signifie potentiellement :***



***1 PDF source***

&#x20; ***↓***

***103 PDF EUR-Lex***

&#x20; ***↓***

***liens contenus dans ces 103 PDF***

&#x20; ***↓***

***encore d'autres PDF***

&#x20; ***↓***

***...***



***Ça peut exploser très rapidement.***



***Or conceptuellement, les 103 CELEX que nous venons de trouver sont déjà notre résultat de niveau 1 : ce sont les actes réglementaires que nous voulons ensuite transmettre à ELI pour trouver leur bonne version et télécharger FORMEX/XML + PDF + HTML.***



***Autrement dit, pour un lien EUR-Lex CELEX :***



***PDF regulatory note***

&#x20;       ***↓***

&#x20;   ***extraction CELEX***

&#x20;       ***↓***

&#x20;  ***32017R0208***

&#x20;       ***↓***

&#x20;     ***ELI***

&#x20;       ***↓***

***version pertinente / en vigueur***

&#x20;       ***↓***

***XML + PDF + HTML***



***et pas nécessairement :***



***32017R0208***

&#x20;  ***↓***

***PDF EUR-Lex***

&#x20;  ***↓***

***scanner tous ses liens PDF***

&#x20;  ***↓***

***...***



***C’est une distinction fondamentale.***



***Avant de modifier cela : Test 4b, exhaustivité des annotations***



**=========================================================================================================================================================================>**

Avant de modifier cela : Test 4b, exhaustivité des annotations



Je veux maintenant vérifier que les 103 CELEX représentent bien tous les liens juridiques utiles du PDF, et voir ce que extract\_links() a volontairement écarté.



Ce test est 100 % local, aucune requête Internet.



Crée :



**tests\_manual\\test\_04b\_audit\_raw\_links.py**



*Puis :*



*python tests\_manual\\test\_04b\_audit\_raw\_links.py*



*Le résultat idéal serait par exemple :*



*Annotations URI uniques        : 103*

*Liens contenant un CELEX       : 103*

*CELEX uniques détectés         : 103*

*Lignes retournées extract\_links: 103*



*EUR-Lex + CELEX                : 103*

*EUR-Lex sans CELEX             : 0*

*Liens hors EUR-Lex             : 0*



*CELEX bruts non retournés      : 0*

*CELEX retournés non détectés   : 0*



*Mais si nous trouvons, par exemple :*



*Annotations URI uniques : 125*

*CELEX uniques            : 103*

*Liens hors EUR-Lex       : 22*



*alors nous regarderons ces 22 liens avant de décider ce qu’est réellement une « référence réglementaire ».*



*Où nous en sommes*

*0    Configuration                         ✅*

*1    Excel                                 ✅*

*2    HTTP EUR-Lex                          ✅*

*2b   HTTP Commission                       ✅*

*3    Téléchargement PDF source             ✅*

*4    Extraction CELEX                      ✅ 103 CELEX*

*4b   Audit exhaustivité annotations        ← maintenant*

*5    Classification des liens / récursion*

*6    Résolution ELI d'un seul CELEX*

*7    Téléchargement FORMEX/XML/PDF/HTML*

*8    Parsing FORMEX*

*9    Chunking / références*

*10   Confluence*



*Je veux vraiment faire 4b avant 5, parce qu’ensuite nous pourrons corriger la récursion avec une règle propre : un PDF de catalogue/Level-2 peut conduire à d’autres catalogues PDF, tandis qu’un lien CELEX EUR-Lex devient un document juridique cible et part vers ELI. C’est beaucoup plus solide que de crawler récursivement les 103 PDF juridiques.*





=============================================================================================================================================>

**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_04b\_audit\_raw\_links.py**

**======================================================================**

**AUDIT DES LIENS PDF**

**======================================================================**

**PDF : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\in\_RTS\\32013R0575.pdf**



**Annotations URI uniques       : 106**

**Liens contenant un CELEX      : 103**

**CELEX uniques détectés        : 103**

**Lignes retournées extract\_links: 103**



**EUR-Lex + CELEX               : 103**

**EUR-Lex sans CELEX            : 0**

**Liens hors EUR-Lex            : 3**



**CELEX bruts non retournés     : 0**

**CELEX retournés non détectés  : 0**



**======================================================================**

**LIENS HORS EUR-LEX**

**======================================================================**

**http://ec.europa.eu/finance/docs/level-2-measures/crr-its-2021-1595-annexes\_en.zip**

**http://ec.europa.eu/finance/docs/level-2-measures/crr-its-2021-1595\_en.pdf**

**https://webgate.ec.europa.eu/regdel/#/delegatedActs/3001**





***==========================================================================================================================================================================================================================================================>***

***Cela signifie que notre extracteur fonctionne correctement sur ce PDF, mais qu’il faut distinguer deux notions : « extraire les CELEX » et « extraire toutes les références utiles ».***



***Sur les 106 liens uniques présents physiquement dans le PDF :***



***106 annotations URI***

***├── 103 liens EUR-Lex contenant directement un CELEX***

***│   └── 103 CELEX correctement extraits***

***│***

***└── 3 liens externes sans CELEX visible dans l'URL***



***Le point le plus important est celui-ci :***



***CELEX bruts non retournés     : 0***

***CELEX retournés non détectés  : 0***



***Donc, pour les liens contenant un CELEX, nous n’avons perdu aucun texte. extract\_links() a trouvé exactement les 103 CELEX présents dans les annotations du PDF.***



***Que représentent les 3 autres liens ?***



***Le premier :***



***http://ec.europa.eu/finance/docs/level-2-measures/***

***crr-its-2021-1595-annexes\_en.zip***



***est un fichier ZIP d’annexes. Il ne contient pas de CELEX dans son URL. Ce n’est donc pas forcément un nouvel acte juridique indépendant : c’est vraisemblablement un fichier complémentaire associé à une mesure.***



***Le deuxième :***



***http://ec.europa.eu/finance/docs/level-2-measures/***

***crr-its-2021-1595\_en.pdf***



***est un PDF Commission. Là encore, aucun CELEX: n’apparaît dans l’URL. Pourtant son nom laisse clairement entendre qu’il est associé à une mesure 2021/1595.***



***Le troisième :***



***https://webgate.ec.europa.eu/regdel/#/delegatedActs/3001***



***est différent : c’est une page du système Commission concernant un delegated act, mais l’identifiant dans l’URL est 3001, pas un CELEX. Notre regex CELEX ne peut donc rien en déduire directement.***



***Donc notre fonction actuelle fait quoi exactement ?***



***Elle fait très bien ceci :***



***PDF***

&#x20;***↓***

***annotations URI***

&#x20;***↓***

***liens contenant CELEX***

&#x20;***↓***

***CELEX***

&#x20;***↓***

***Type / Year / Number***



***Mais elle ignore actuellement ceci :***



***PDF***

&#x20;***↓***

***liens sans CELEX***

&#x20;***↓***

***ZIP / PDF Commission / REGDEL / autres sources***

&#x20;***↓***

***???***



***Ce n’est pas un bug de regex. C’est une limite fonctionnelle volontaire de extract\_links() telle qu’elle est écrite.***



***Pour ton objectif, il ne faut surtout pas supprimer les 3 liens***



***Si ton objectif était uniquement :***



***« donne-moi tous les CELEX explicitement présents dans le PDF »***



***le Test 4 serait terminé et parfait.***



***Mais ton objectif est plus large : construire une base réglementaire complète à partir des Level 2 measures. Dans ce cas, je recommande que nous conservions les 106 références, puis que nous les classions.***



***La logique cible devrait être :***



***106 liens***

***│***

***├── EURLEX\_CELEX = 103***

***│      ↓***

***│   CELEX connu***

***│      ↓***

***│   ELI***

***│      ↓***

***│   version pertinente***

***│      ↓***

***│   FORMEX + PDF + HTML***

***│***

***├── COMMISSION\_PDF = 1***

***│      ↓***

***│   conserver***

***│   analyser***

***│   essayer d'identifier le CELEX correspondant***

***│***

***├── ZIP\_ATTACHMENT = 1***

***│      ↓***

***│   télécharger***

***│   rattacher à son document parent***

***│   extraire son contenu***

***│***

***└── REGDEL = 1***

&#x20;      ***↓***

&#x20;   ***résoudre l'acte***

&#x20;      ***↓***

&#x20;   ***CELEX si adopté/publicé***

&#x20;      ***ou***

&#x20;   ***référence externe non résolue***



***C'est beaucoup plus robuste.***



***Il y a également une conséquence importante pour la récursion***



***Nous avions dans l'ancien code une fonction :***



***download\_related\_rts\_recursive()***



***qui risquait de prendre chacun des 103 CELEX, télécharger son PDF EUR-Lex, puis scanner ce PDF pour chercher encore d'autres PDF, etc.***



***Je pense maintenant qu'il faut séparer deux graphes.***



***Le premier est le graphe des regulatory notes / Level-2 measures :***



***CRR level-2 measures PDF***

&#x20;       ***│***

&#x20;       ***├── CELEX A***

&#x20;       ***├── CELEX B***

&#x20;       ***├── CELEX C***

&#x20;       ***├── PDF Commission***

&#x20;       ***├── ZIP***

&#x20;       ***└── REGDEL***



***Le deuxième est le graphe juridique :***



***CELEX A***

&#x20; ***│***

&#x20; ***├── amends***

&#x20; ***├── repeals***

&#x20; ***├── implements***

&#x20; ***├── delegated act***

&#x20; ***├── references***

&#x20; ***└── ...***



***Il ne faut pas mélanger les deux.***



***Autrement dit, les 103 CELEX sont des cibles juridiques, pas 103 nouveaux « RTS index PDFs » à crawler aveuglément.***



***Ce que le Test 4b valide précisément***



***Nous pouvons désormais inscrire :***



***Test 0   Configuration                       ✅***

***Test 1   Excel                               ✅***

***Test 2   HTTP EUR-Lex                        ✅***

***Test 2b  HTTP Commission                     ✅***

***Test 3   Téléchargement PDF source           ✅***

***Test 4   Extraction CELEX                    ✅***

***Test 4b  Exhaustivité CELEX                  ✅***



&#x20;      ***106 URI***

&#x20;      ***103 CELEX***

&#x20;      ***103/103 extraits***

&#x20;      ***0 CELEX perdu***

&#x20;      ***3 références externes à traiter séparément***



***La prochaine grande fonction que je modifierais donc avant de poursuivre est rts\_download.py afin qu'il produise un véritable inventaire des 106 liens avec par exemple :***



***source\_celex***

***source\_file***

***link\_url***

***link\_domain***

***link\_type***

***target\_celex***

***target\_type***

***resolution\_status***

***download\_candidate***



***Les trois exemples donneraient approximativement :***



***32013R0575 | ...CELEX:32017R0208       | EURLEX\_CELEX    | 32017R0208 | RESOLVED***

***32013R0575 | ...1595-annexes\_en.zip    | ZIP\_ATTACHMENT  |            | TO\_RESOLVE***

***32013R0575 | ...1595\_en.pdf            | COMMISSION\_PDF  |            | TO\_RESOLVE***

***32013R0575 | ...delegatedActs/3001     | REGDEL          |            | TO\_RESOLVE***



***C'est à mon avis la bonne prochaine correction avant de tester ELI, car sinon nous validerions une pipeline qui perd silencieusement les 3 références non-CELEX.***



***dans le code EKB\_rpc on a quoi?***

***Worked for 33s***



***Dans le code EKB\_rpc d’origine, on a déjà deux mécanismes de récursion, mais avec des limites importantes.***



***1. Dans rts\_download.py***



***Le code extrait d’abord toutes les URI des annotations du PDF avec \_extract\_pdf\_links(). Ensuite, extract\_links() ne conserve comme références structurées que les CELEX correspondant à cette regex :***



***celex\_pattern = r"CELEX:3(\\d+)(R|L)(\\d+)"***



***Donc seulement :***



***R = Regulation***

***L = Directive***



***La Decision que nous avons trouvée, 32021D1753, aurait été perdue dans le RTS\_links.xlsx du code EKB\_rpc original, car D n’est pas accepté par \_parse\_celex\_links().***



***2. Mais EKB\_rpc télécharge aussi récursivement les PDF***



***C’est là que c’est subtil.***



***Après avoir extrait les liens du PDF source, process\_rts\_documents() appelle :***



***download\_related\_rts\_recursive(...)***



***Cette fonction relit toutes les URI du PDF et sélectionne celles considérées comme des liens PDF plausibles. Pour les liens EUR-Lex comme :***



***https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32017R0208***



***elle les transforme automatiquement en :***



***https://eur-lex.europa.eu/legal-content/EN/TXT/PDF/?uri=CELEX:32017R0208***



***puis télécharge le PDF, l’ouvre, extrait ses liens, télécharge les PDF suivants, etc., jusqu’à RTS\_DOWNLOAD\_DEPTH.***



***Donc, avec ton PDF CRR actuel, EKB\_rpc original aurait effectivement essayé de télécharger les PDF des 103 CELEX, puis de scanner leurs liens récursivement.***



***3. Pour tes 106 liens, voici ce qu’aurait fait EKB\_rpc original***

***106 URI trouvées dans CRR***

***│***

***├── 103 EUR-Lex CELEX***

***│     │***

***│     ├── 102 Regulation***

***│     │      → reconnues dans RTS\_links.xlsx***

***│     │      → PDF également téléchargé récursivement***

***│     │***

***│     └── 1 Decision = 32021D1753***

***│            → NON reconnue dans RTS\_links.xlsx***

***│            → mais son PDF peut quand même être téléchargé***

***│              par la récursion PDF***

***│***

***├── 1 Commission PDF***

***│     crr-its-2021-1595\_en.pdf***

***│     → considéré comme PDF***

***│     → téléchargé récursivement***

***│***

***├── 1 ZIP***

***│     crr-its-2021-1595-annexes\_en.zip***

***│     → ignoré par cette récursion***

***│***

***└── 1 REGDEL***

&#x20;     ***.../delegatedActs/3001***

&#x20;     ***→ ignoré***



***Pourquoi le PDF Commission passe ? Parce que \_is\_probable\_rts\_link() accepte notamment une URL contenant .pdf. En revanche le ZIP et la page REGDEL ne satisfont pas cette heuristique.***



***4. Il y a surtout un défaut plus important***



***process\_rts\_documents() fait :***



***df\_links = extract\_links(filename, ...)***

***extracted\_links.append(df\_links)***



***uniquement pour le PDF source de l’Excel.***



***Ensuite download\_related\_rts\_recursive() télécharge les enfants et lit leurs liens pour poursuivre la récursion, mais il n’ajoute pas les CELEX trouvés dans ces enfants à df\_links. Le résultat final RTS\_links.xlsx est construit à partir des extracted\_links des PDF sources seulement.***



***Donc tu peux avoir :***



***CRR level-2 PDF***

&#x20;  ***↓***

***103 CELEX enregistrés***



***32017R0208.pdf téléchargé***

&#x20;  ***↓***

***10 autres CELEX trouvés***

&#x20;  ***↓***

***PDF téléchargés éventuellement***



***mais ces 10 nouvelles relations ne sont pas forcément enregistrées dans RTS\_links.xlsx.***



***C’est assez problématique pour une knowledge base : le crawler télécharge des objets sans forcément conserver proprement le graphe expliquant pourquoi ils ont été trouvés.***



***5. Ensuite eli\_scraper.py prend le relais***



***L’étape 2 ne prend pas tous les PDF téléchargés. Elle construit :***



***df\_main***

***+***

***df\_related***



***où df\_related provient de :***



***Related\_to\_Type***

***Related\_to\_Year***

***Related\_to\_Number***



***du résultat de l’étape 1, puis envoie ces documents dans ELI.***



***Donc dans le code original :***



***102 Regulations du CRR***

&#x20;     ***↓***

***ELI***

&#x20;     ***↓***

***version en vigueur***

&#x20;     ***↓***

***XML / PDF / HTML***



***mais :***



***32021D1753***



***n’arriverait pas jusque-là parce que la Decision a été rejetée par \_parse\_celex\_links().***



***6. Et il existe encore une deuxième récursion dans chunking.py***



***Plus tard, après parsing XML → JSON, EKB\_rpc recherche de nouveau des CELEX dans le texte juridique lui-même.***



***Puis :***



***CELEX trouvé dans JSON***

&#x20;      ***↓***

***pas encore connu ?***

&#x20;      ***↓***

***eli\_scraper***

&#x20;      ***↓***

***XML/PDF/HTML***

&#x20;      ***↓***

***xml\_parser***

&#x20;      ***↓***

***chunking***

&#x20;      ***↓***

***nouvelle recherche***



***jusqu’à MAX\_DEPTH.***



***Donc l’architecture EKB\_rpc originale est plutôt :***



***TEXTS\_EURLEX.xlsx***

&#x20;      ***↓***

***PDF Level-2 / RTS***

&#x20;      ***↓***

***┌───────────────────────────────┐***

***│ récursion n°1 : PDF → PDF     │***

***└───────────────────────────────┘***

&#x20;      ***↓***

***CELEX directs du PDF source***

&#x20;      ***↓***

***ELI***

&#x20;      ***↓***

***XML + PDF + HTML***

&#x20;      ***↓***

***XML parser***

&#x20;      ***↓***

***JSON***

&#x20;      ***↓***

***┌───────────────────────────────┐***

***│ récursion n°2 : CELEX du texte│***

***│ → ELI → XML → JSON → CELEX    │***

***└───────────────────────────────┘***



***Donc oui : EKB\_rpc avait déjà prévu la récursion. Le problème n’est pas qu’elle manque ; c’est qu’elle mélange un peu récursion documentaire PDF et récursion juridique, qu’elle ne trace pas toutes les relations des PDF enfants, et qu’elle ignore certains types comme Decision, ZIP et REGDEL.***



***C’est précisément ce que nos tests sont en train de révéler.***



***je propose de garder la logique de EKB\_rpc et de créer un document de remarques pour mettre toutes les remarques.  je dois discuter avec le demandeur avant de faire le changement.***

***donne le détail le max de détails dans le documents remarques.***



***Oui, je suis d’accord avec cette approche : on garde la logique EKB\_rpc intacte pour l’instant, et on documente précisément chaque point observé, son impact, les risques, et les questions à poser au demandeur avant toute modification. Je vais préparer un document de remarques très détaillé, structuré pour servir directement de support de discussion/revue.***



***C’est fait. J’ai créé un document de remarques très détaillé, en conservant comme principe directeur : ne pas modifier la logique EKB\_rpc avant discussion et validation du demandeur. L’analyse est basée sur le code EKB\_rpc fourni.***



***Document principal***



***Télécharger REMARQUES\_EKB\_RPC.docx***



***J’ai également généré une version Markdown, pratique pour la mettre dans Git :***



***Télécharger REMARQUES\_EKB\_RPC.md***



***Le document Word fait 21 pages et contient 54 remarques détaillées. J’ai vérifié visuellement le rendu complet.***



***Il contient notamment : la baseline fonctionnelle des 5 étapes EKB\_rpc, les résultats de tous nos tests jusqu’à présent, l’audit CRR avec 106 URI / 103 CELEX / 3 liens externes / 0 CELEX perdu, les différences entre récursion PDF et récursion CELEX, les limites actuelles sur Regulation / Directive / Decision, les remarques sur ZIP et REGDEL, les problèmes potentiels de reprise --from-step, les hypothèses d’ELI, les limites du parser FORMEX, les questions sur annexes/tables/images/formules, les risques de récursion volumineuse, les remarques sur le chunking, les problèmes potentiels de cache et de hiérarchie Confluence, ainsi que les sujets de sécurité, traçabilité, couverture et versionnement.***



***Pour chaque remarque, j’ai mis :***



***Comportement actuel → preuve/observation → impact/risque → question à poser au demandeur → option envisageable après validation → espace “Décision”***



***J’ai également ajouté une section « Questions structurantes à poser au demandeur », puis un registre de décisions avec les points les plus importants (R-012, R-013, R-015, R-017, R-020, R-021, R-030, R-034, R-036, R-041, R-046, R-048, R-051).***



***La bonne approche maintenant est effectivement de continuer les tests de la logique EKB\_rpc telle qu’elle est, et d’ajouter progressivement nos nouveaux constats dans ce document, sans changer le comportement tant que le demandeur n’a pas arbitré.***









***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****

*On continue avec la prochaine grande fonction : résolution ELI d’un seul CELEX, sans encore télécharger XML/PDF/HTML.*



*Exécute :*



*python tests\_manual\\test\_05\_eli\_resolution.py*



*Ce test prend la première ligne de TEXTS\_EURLEX.xlsx, donc normalement :*



*CELEX : 32013R0575*

*Type  : Regulation*



*et appelle uniquement :*



*find\_eli(...)*



*L’objectif est de vérifier trois choses :*



*32013R0575*

&#x20;  *↓*

*Type / Year / Number*

&#x20;  *↓*

*construction de l’URL ELI*

&#x20;  *↓*

*résolution vers une ressource ELI valide*



*On s’attend à une sortie de ce genre :*



*CELEX : 32013R0575*

*Type  : Regulation*

*ELI   : https://eur-lex.europa.eu/eli/reg/2013/575/...*



*À ce stade, aucune manifestation FORMEX/XML/PDF/HTML ne doit encore être téléchargée.*



*Ensuite, selon le résultat, on fera exactement comme convenu :*



*résultat du test → analyse → mise à jour éventuelle de REMARQUES\_EKB\_RPC.docx et .md → test suivant.*



*Colle-moi toute la sortie de :*



*python tests\_manual\\test\_05\_eli\_resolution.py*



**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_05\_eli\_resolution.py**

**CELEX : 32013R0575**

**Type  : Regulation**

**ELI   : http://data.europa.eu/eli/reg/2013/575/2026-06-26**



**Le Test 5 est validé : pour 32013R0575, la fonction find\_eli() a bien résolu une version ELI datée du 26 juin 2026. Comme convenu, je vais d’abord intégrer cette découverte dans le registre vivant avant de passer au test de téléchargement des manifestations.**



Le Test 5 ELI est validé.



Je garde désormais les remarques en mémoire sans modifier les documents immédiatement. Quand tu me diras par exemple « ajoute les remarques au document », je les regrouperai en bloc et mettrai à jour les versions Word et Markdown.



Pour ce test, je retiens notamment : résolution correcte de 32013R0575 vers l’ELI daté du 26/06/2026, et le fait que l’URI canonique retournée soit en http://data.europa.eu/... ne doit pas être traitée automatiquement comme une anomalie.



On peut continuer avec le test suivant



**\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\***

***On passe au Test 6 : téléchargement des manifestations ELI pour un seul texte, toujours uniquement sur 32013R0575.***



***L’objectif est de tester cette chaîne, sans parsing ni chunking :***



***32013R0575***

&#x20;  ***↓***

***ELI résolu***

&#x20;  ***↓***

***scrape\_eli\_content()***

&#x20;  ***↓***

***XML / FORMEX***

***PDF***

***HTML***



***Crée le fichier :***



***tests\_manual\\test\_06\_eli\_download.py***





***On passe au Test 6 : téléchargement réel des manifestations d’un seul CELEX via ELI.***



***Objectif : partir de 32013R0575, utiliser l’ELI résolu, puis vérifier si on récupère bien les formats attendus :***



***XML / FORMEX***

***PDF***

***HTML***



***sans encore lancer le parsing XML ni le chunking.***



***Crée :***



***tests\_manual\\test\_06\_eli\_download.py***





***Le résultat attendu est une arborescence du type :***



***data***

***└── input***

&#x20;   ***└── 32013R0575***

&#x20;       ***├── eli\_url.txt***

&#x20;       ***├── xml***

&#x20;       ***│   └── ...***

&#x20;       ***├── pdf***

&#x20;       ***│   └── ...***

&#x20;       ***└── html***

&#x20;           ***└── ...***



***Ce test est particulièrement important, parce qu’il va nous dire si \_parse\_manifestations() retrouve effectivement les manifestations EUR-Lex ou si le code bascule sur le fallback direct.***



***===================================================================>***

**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_06\_eli\_download.py**

CELEX : 32013R0575

Type  : Regulation

Year  : 2013

Number: 575



ELI   : http://data.europa.eu/eli/reg/2013/575/2026-06-26

\[eli\_scraper] Contenu enregistré dans : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626



Résultat : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626



======================================================================

CONTENU TÉLÉCHARGÉ

======================================================================



XML :

&#x20; 02013R0575-20260626.xml - 180825 octets



PDF :

&#x20; 02013R0575-20260626.pdf - 8195736 octets



HTML :

&#x20; 02013R0575-20260626.html - 13209461 octets



**Oui, le Test 6 est techniquement réussi : ELI a résolu le texte, puis les trois formats ont été téléchargés.**



**Le point important est toutefois celui-ci :**



**Source Excel :        32013R0575**

**ELI résolu :          .../2013/575/2026-06-26**

**Dossier créé :        02013R0575-20260626**



**Donc la pipeline bascule bien du CELEX de l’acte de base 3... vers le CELEX consolidé 0...-date. C’est cohérent avec l’objectif de récupérer la version consolidée, mais il faudra conserver explicitement le lien entre les deux identifiants dans la traçabilité.**



**Autre point à vérifier : tu as obtenu seulement :**



**XML  : 02013R0575-20260626.xml**

**PDF  : 02013R0575-20260626.pdf**

**HTML : 02013R0575-20260626.html**



**Je ne considérerais pas encore le FORMEX comme validé. Dans notre code adapté, si \_parse\_manifestations() ne trouve rien, scrape\_eli\_content() utilise un fallback direct sur :**



**/legal-content/EN/TXT/XML/?uri=CELEX:...**



**Le fichier .xml peut donc être un XML EUR-Lex sans être nécessairement le package FORMEX/fmx4 complet attendu par ton parser.**



**La prochaine étape doit donc être un Test 6b — identifier précisément le XML téléchargé, sans rien télécharger de nouveau.**



**Crée tests\_manual\\test\_06b\_inspect\_xml.py :**



*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\**

***python tests\_manual\\test\_06b\_inspect\_xml.py***



***Ce test va nous dire si le fichier est plutôt :***



***NOTICE / métadonnées EUR-Lex***



***ou :***



***FORMEX juridique***

&#x20; ***├── enacting.terms***

&#x20; ***├── article***

&#x20; ***├── annex***

&#x20; ***└── ...***



***ou encore un autre XML.***



***Je garde déjà en mémoire les remarques du Test 6 pour les ajouter en bloc au document quand tu me le demanderas.***







**(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_06b\_inspect\_xml.py**

**======================================================================**

**INSPECTION XML**

**======================================================================**



**Fichier : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\02013R0575-20260626.xml**

**Taille  : 180825 octets**

**Début brut :**

**<?xml version="1.0" encoding="UTF-8"?>**

**<NOTICE decoding="eng" type="branch">**

&#x20;  **<WORK>**

&#x20;     **<URI>**

&#x20;        **<VALUE>http://publications.europa.eu/resource/cellar/5e2e0133-2d76-11f1-906d-01aa75ed71a1</VALUE>**

&#x20;        **<IDENTIFIER>5e2e0133-2d76-11f1-906d-01aa75ed71a1</IDENTIFIER>**

&#x20;        **<TYPE>cellar</TYPE>**

&#x20;     **</URI>**

&#x20;     **<SAMEAS>**

&#x20;        **<URI>**

&#x20;           **<VALUE>http://publications.europa.eu/resource/consolidation/2013R0575%2F20260626</VALUE>**

&#x20;           **<IDENTIFIER>2013R0575/20260626</IDENTI**



**Analyse XML :**

**Root tag : NOTICE**

**Enfants directs : 5**

&#x20;**- WORK**

&#x20;**- EXPRESSION**

&#x20;**- MANIFESTATION**

&#x20;**- MANIFESTATION**

&#x20;**- MANIFESTATION**



**Marqueurs :**

&#x20;**<notice              : True**

&#x20;**<article             : False**

&#x20;**<enacting.terms      : False**

&#x20;**<formex              : False**

&#x20;**manifestation-type   : True**

&#x20;**fmx4                 : True**

&#x20;**<annex               : False**



***===========================================================================================================================================================================================================================================>***

***Oui, là on a identifié exactement le problème.***



***Le fichier :***



***02013R0575-20260626.xml***



***n’est pas le FORMEX. C’est une NOTICE EUR-Lex type="branch" qui décrit les différentes manifestations disponibles :***



***NOTICE***

***├── WORK***

***├── EXPRESSION***

***├── MANIFESTATION***

***├── MANIFESTATION***

***└── MANIFESTATION***



***Le fait que tu voies :***



***manifestation-type : True***

***fmx4               : True***



***est au contraire une bonne nouvelle : la NOTICE contient bien une manifestation FORMEX/fmx4. Notre code adapté ne l’a simplement pas extraite.***



***Cause exacte***



***Dans le code EKB\_rpc d’origine, on avait :***



***notice\_soup = BeautifulSoup(notice\_response.text, "lxml")***



***puis :***



***notice\_soup.find("notice")***

***notice\_tag.find\_all("manifestation")***



***Le parser lxml utilisé de cette manière normalise les noms de balises, donc cette logique fonctionnait.***



***Dans la version que je t’ai adaptée, j’ai mis :***



***notice\_soup = BeautifulSoup(notice\_response.content, "xml")***



***Or le parser XML conserve :***



***NOTICE***

***MANIFESTATION***



***en majuscules.***



***Alors que \_parse\_manifestations() recherche :***



***notice***

***manifestation***



***en minuscules.***



***Résultat :***



***NOTICE bien reçue***

&#x20;     ***↓***

***\_parse\_manifestations()***

&#x20;     ***↓***

***aucun <notice> trouvé***

&#x20;     ***↓***

***manifestations = {}***

&#x20;     ***↓***

***fallback***

&#x20;     ***↓***

***XML direct EUR-Lex = NOTICE***



***Donc ce n’est pas un défaut de la logique EKB\_rpc d’origine. C’est une régression introduite dans notre adaptation et il faut la corriger immédiatement.***



***Correction***



***Dans :***



***modules\\eli\_scraper.py***



***cherche :***



***notice\_soup = BeautifulSoup(notice\_response.content, "xml")***



***et remplace uniquement par :***



***notice\_soup = BeautifulSoup(notice\_response.text, "lxml")***



***Ainsi on revient exactement au comportement attendu par le code original.***



***Puis nettoyer seulement ce test***



***Dans CMD :***



***rmdir /s /q "data\\input\\02013R0575-20260626"***



***Puis relance :***



***python tests\_manual\\test\_06\_eli\_download.py***



***Cette fois, je m’attends à voir dans xml les véritables fichiers de manifestation fmx4, potentiellement plusieurs fichiers/XML après extraction d’un ZIP, et non simplement la NOTICE.***



***Je garde évidemment ce constat dans les remarques en mémoire, avec la distinction essentielle : anomalie de notre adaptation, pas anomalie EKB\_rpc.***





***============================================CELA donne====================================================================================================================================================================***

***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_06\_eli\_download.py***

***CELEX : 32013R0575***

***Type  : Regulation***

***Year  : 2013***

***Number: 575***



***ELI   : http://data.europa.eu/eli/reg/2013/575/2026-06-26***

***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\modules\\eli\_scraper.py:362: XMLParsedAsHTMLWarning: It looks like you're using an HTML parser to parse an XML document.***



***Assuming this really is an XML document, what you're doing might work, but you should know that using an XML parser will be more reliable. To parse this document as XML, make sure you have the Python package 'lxml' installed, and pass the keyword argument `features="xml"` into the BeautifulSoup constructor.***



***If you want or need to use an HTML parser on this document, you can make this warning go away by filtering it. To do that, run this code before calling the BeautifulSoup constructor:***



&#x20;   ***from bs4 import XMLParsedAsHTMLWarning***

&#x20;   ***import warnings***



&#x20;   ***warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)***



&#x20; ***notice\_soup = BeautifulSoup(notice\_response.content, "lxml")***

***\[eli\_scraper] Contenu enregistré dans : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626***



***Résultat : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626***



***======================================================================***

***CONTENU TÉLÉCHARGÉ***

***======================================================================***



***XML :***

&#x20; ***CL2013R0575EN0210010.0001.doc.xml - 1284 octets***

&#x20; ***CL2013R0575EN0210010.0001.xml - 3318545 octets***

&#x20; ***L\_2020204EN.01001001.tif - 3134 octets***

&#x20; ***L\_2020204EN.01001002.tif - 2240 octets***

&#x20; ***L\_2020204EN.01001003.tif - 854 octets***

&#x20; ***L\_2020204EN.01001101.tif - 854 octets***

&#x20; ***L\_2020204EN.01001102.tif - 734 octets***

&#x20; ***L\_2020204EN.01001103.tif - 3340 octets***

&#x20; ***L\_2020204EN.01001104.tif - 2334 octets***

&#x20; ***L\_2020204EN.01001105.tif - 892 octets***

&#x20; ***L\_2020204EN.01001106.tif - 892 octets***

&#x20; ***L\_2020204EN.01001107.tif - 890 octets***

&#x20; ***L\_2020204EN.01001108.tif - 890 octets***

&#x20; ***L\_2020204EN.01001201.tif - 776 octets***

&#x20; ***L\_2020204EN.01001401.tif - 734 octets***

&#x20; ***L\_2020204EN.01001402.tif - 776 octets***

&#x20; ***L\_2021084EN.01000301.tif - 972 octets***

&#x20; ***L\_2021084EN.01000302.tif - 922 octets***

&#x20; ***L\_2021084EN.01000303.tif - 2696 octets***

&#x20; ***L\_2021084EN.01000304.tif - 2620 octets***

&#x20; ***L\_2021084EN.01000305.tif - 5658 octets***

&#x20; ***L\_2021084EN.01000306.tif - 5618 octets***

&#x20; ***L\_2021084EN.01000401.tif - 2654 octets***

&#x20; ***L\_2021084EN.01000402.tif - 2614 octets***

&#x20; ***L\_2021084EN.01000403.tif - 1568 octets***

&#x20; ***L\_2021084EN.01000404.tif - 10764 octets***

&#x20; ***L\_2021084EN.01000405.tif - 5002 octets***

&#x20; ***L\_2021084EN.01000406.tif - 4956 octets***

&#x20; ***L\_2021084EN.01000407.tif - 4732 octets***

&#x20; ***L\_2021084EN.01000408.tif - 972 octets***

&#x20; ***L\_2021084EN.01000409.tif - 922 octets***

&#x20; ***L\_2021084EN.01000501.tif - 6782 octets***

&#x20; ***L\_2021084EN.01000502.tif - 8458 octets***

&#x20; ***L\_2021084EN.01000503.tif - 4806 octets***

&#x20; ***L\_2021084EN.01000504.tif - 4716 octets***

&#x20; ***L\_2021084EN.01000505.tif - 3694 octets***

&#x20; ***L\_2021084EN.01000506.tif - 3668 octets***

&#x20; ***L\_2021084EN.01000801.tif - 960 octets***

&#x20; ***L\_2021084EN.01000802.tif - 1010 octets***

&#x20; ***L\_2021084EN.01000803.tif - 922 octets***

&#x20; ***L\_2021084EN.01000804.tif - 972 octets***

&#x20; ***L\_2021116EN.01002901.tif - 6554 octets***

&#x20; ***L\_2021116EN.01002902.tif - 10426 octets***

&#x20; ***L\_2021398EN.01003701.tif - 5548 octets***

&#x20; ***L\_2021398EN.01003703.tif - 5168 octets***

&#x20; ***L\_2021398EN.01003705.tif - 7336 octets***

&#x20; ***L\_2021398EN.01003802.tif - 7430 octets***

&#x20; ***L\_2021398EN.01003804.tif - 2722 octets***

&#x20; ***L\_2021398EN.01003806.tif - 2290 octets***

&#x20; ***L\_2021398EN.01003902.tif - 6842 octets***

&#x20; ***L\_2021398EN.01003906.tif - 722 octets***

&#x20; ***L\_2021398EN.01003907.tif - 1072 octets***

&#x20; ***L\_2021398EN.01003908.tif - 1078 octets***

&#x20; ***L\_2021398EN.01004002.tif - 2354 octets***

&#x20; ***L\_2021398EN.01004302.tif - 4360 octets***

&#x20; ***L\_2021398EN.01004402.tif - 5396 octets***

&#x20; ***L\_202401623EN.006901.fmx.tif - 13740 octets***

&#x20; ***L\_202401623EN.006902.fmx.tif - 5494 octets***

&#x20; ***L\_202401623EN.006903.fmx.tif - 10504 octets***

&#x20; ***L\_202401623EN.007001.fmx.tif - 5494 octets***

&#x20; ***L\_202401623EN.007301.fmx.tif - 6206 octets***

&#x20; ***L\_202401623EN.009201.fmx.tif - 8832 octets***

&#x20; ***L\_202401623EN.009301.fmx.tif - 696 octets***

&#x20; ***L\_202401623EN.009302.fmx.tif - 742 octets***

&#x20; ***L\_202401623EN.009303.fmx.tif - 3772 octets***

&#x20; ***L\_202401623EN.009304.fmx.tif - 746 octets***

&#x20; ***L\_202401623EN.009305.fmx.tif - 768 octets***

&#x20; ***L\_202401623EN.009306.fmx.tif - 768 octets***

&#x20; ***L\_202401623EN.009307.fmx.tif - 746 octets***

&#x20; ***L\_202401623EN.009308.fmx.tif - 966 octets***

&#x20; ***L\_202401623EN.009309.fmx.tif - 2372 octets***

&#x20; ***L\_202401623EN.009310.fmx.tif - 3448 octets***

&#x20; ***L\_202401623EN.009601.fmx.tif - 3854 octets***

&#x20; ***L\_202401623EN.009801.fmx.tif - 5266 octets***

&#x20; ***L\_202401623EN.009901.fmx.tif - 5996 octets***

&#x20; ***L\_202401623EN.010401.fmx.tif - 2280 octets***

&#x20; ***L\_202401623EN.010501.fmx.tif - 9722 octets***

&#x20; ***L\_202401623EN.010601.fmx.tif - 3276 octets***

&#x20; ***L\_202401623EN.012001.fmx.tif - 4462 octets***

&#x20; ***L\_202401623EN.012101.fmx.tif - 8092 octets***

&#x20; ***L\_202401623EN.012102.fmx.tif - 630 octets***

&#x20; ***L\_202401623EN.012103.fmx.tif - 630 octets***

&#x20; ***L\_202401623EN.012501.fmx.tif - 9224 octets***

&#x20; ***L\_202401623EN.013701.fmx.tif - 2384 octets***

&#x20; ***L\_202401623EN.013702.fmx.tif - 2806 octets***

&#x20; ***L\_202401623EN.013703.fmx.tif - 1098 octets***

&#x20; ***L\_202401623EN.013704.fmx.tif - 842 octets***

&#x20; ***L\_202401623EN.013705.fmx.tif - 1338 octets***

&#x20; ***L\_202401623EN.013706.fmx.tif - 1080 octets***

&#x20; ***L\_202401623EN.013707.fmx.tif - 2840 octets***

&#x20; ***L\_202401623EN.013708.fmx.tif - 9266 octets***

&#x20; ***L\_202401623EN.013801.fmx.tif - 11298 octets***

&#x20; ***L\_202401623EN.013802.fmx.tif - 5664 octets***

&#x20; ***L\_202401623EN.013803.fmx.tif - 5558 octets***

&#x20; ***L\_202401623EN.014001.fmx.tif - 5772 octets***

&#x20; ***L\_202401623EN.014002.fmx.tif - 5826 octets***

&#x20; ***L\_202401623EN.014003.fmx.tif - 904 octets***

&#x20; ***L\_202401623EN.014004.fmx.tif - 1160 octets***

&#x20; ***L\_202401623EN.014005.fmx.tif - 6906 octets***

&#x20; ***L\_202401623EN.014006.fmx.tif - 6696 octets***

&#x20; ***L\_202401623EN.014007.fmx.tif - 1094 octets***

&#x20; ***L\_202401623EN.014008.fmx.tif - 1330 octets***

&#x20; ***L\_202401623EN.014101.fmx.tif - 5686 octets***

&#x20; ***L\_202401623EN.014102.fmx.tif - 5474 octets***

&#x20; ***L\_202401623EN.014103.fmx.tif - 958 octets***

&#x20; ***L\_202401623EN.014104.fmx.tif - 1234 octets***

&#x20; ***L\_202401623EN.014105.fmx.tif - 6466 octets***

&#x20; ***L\_202401623EN.014106.fmx.tif - 6234 octets***

&#x20; ***L\_202401623EN.014107.fmx.tif - 1022 octets***

&#x20; ***L\_202401623EN.014108.fmx.tif - 1254 octets***

&#x20; ***L\_202401623EN.014201.fmx.tif - 6488 octets***

&#x20; ***L\_202401623EN.014202.fmx.tif - 6276 octets***

&#x20; ***L\_202401623EN.014203.fmx.tif - 1004 octets***

&#x20; ***L\_202401623EN.014204.fmx.tif - 1238 octets***

&#x20; ***L\_202401623EN.014205.fmx.tif - 5504 octets***

&#x20; ***L\_202401623EN.014206.fmx.tif - 5158 octets***

&#x20; ***L\_202401623EN.014207.fmx.tif - 916 octets***

&#x20; ***L\_202401623EN.014208.fmx.tif - 1156 octets***

&#x20; ***L\_202401623EN.014209.fmx.tif - 5644 octets***

&#x20; ***L\_202401623EN.014210.fmx.tif - 5464 octets***

&#x20; ***L\_202401623EN.014211.fmx.tif - 932 octets***

&#x20; ***L\_202401623EN.014301.fmx.tif - 1178 octets***

&#x20; ***L\_202401623EN.014302.fmx.tif - 5534 octets***

&#x20; ***L\_202401623EN.014303.fmx.tif - 5564 octets***

&#x20; ***L\_202401623EN.014304.fmx.tif - 980 octets***

&#x20; ***L\_202401623EN.014305.fmx.tif - 1254 octets***

&#x20; ***L\_202401623EN.014701.fmx.tif - 3502 octets***

&#x20; ***L\_202401623EN.014702.fmx.tif - 1172 octets***

&#x20; ***L\_202401623EN.014703.fmx.tif - 1200 octets***

&#x20; ***L\_202401623EN.014704.fmx.tif - 1322 octets***

&#x20; ***L\_202401623EN.014705.fmx.tif - 3502 octets***

&#x20; ***L\_202401623EN.014706.fmx.tif - 1172 octets***

&#x20; ***L\_202401623EN.014707.fmx.tif - 1200 octets***

&#x20; ***L\_202401623EN.014801.fmx.tif - 1322 octets***

&#x20; ***L\_202401623EN.015001.fmx.tif - 3502 octets***

&#x20; ***L\_202401623EN.015002.fmx.tif - 1172 octets***

&#x20; ***L\_202401623EN.015003.fmx.tif - 1200 octets***

&#x20; ***L\_202401623EN.015004.fmx.tif - 1322 octets***

&#x20; ***L\_202401623EN.015101.fmx.tif - 3502 octets***

&#x20; ***L\_202401623EN.015102.fmx.tif - 1172 octets***

&#x20; ***L\_202401623EN.015103.fmx.tif - 1200 octets***

&#x20; ***L\_202401623EN.015104.fmx.tif - 1322 octets***

&#x20; ***L\_202401623EN.015501.fmx.tif - 12484 octets***

&#x20; ***L\_202401623EN.015502.fmx.tif - 4848 octets***

&#x20; ***L\_202401623EN.015503.fmx.tif - 4762 octets***

&#x20; ***L\_202401623EN.015504.fmx.tif - 4032 octets***

&#x20; ***L\_202401623EN.015505.fmx.tif - 5536 octets***

&#x20; ***L\_202401623EN.015601.fmx.tif - 838 octets***

&#x20; ***L\_202401623EN.015602.fmx.tif - 838 octets***

&#x20; ***L\_202401623EN.015603.fmx.tif - 838 octets***

&#x20; ***L\_202401623EN.015604.fmx.tif - 1058 octets***

&#x20; ***L\_202401623EN.015605.fmx.tif - 896 octets***

&#x20; ***L\_202401623EN.015606.fmx.tif - 2868 octets***

&#x20; ***L\_202401623EN.015607.fmx.tif - 880 octets***

&#x20; ***L\_202401623EN.015608.fmx.tif - 788 octets***

&#x20; ***L\_202401623EN.015609.fmx.tif - 946 octets***

&#x20; ***L\_202401623EN.015610.fmx.tif - 2860 octets***

&#x20; ***L\_202401623EN.015611.fmx.tif - 1062 octets***

&#x20; ***L\_202401623EN.015612.fmx.tif - 892 octets***

&#x20; ***L\_202401623EN.015613.fmx.tif - 892 octets***

&#x20; ***L\_202401623EN.015701.fmx.tif - 828 octets***

&#x20; ***L\_202401623EN.015702.fmx.tif - 958 octets***

&#x20; ***L\_202401623EN.015703.fmx.tif - 2966 octets***

&#x20; ***L\_202401623EN.015704.fmx.tif - 1072 octets***

&#x20; ***L\_202401623EN.015705.fmx.tif - 1072 octets***

&#x20; ***L\_202401623EN.015706.fmx.tif - 1072 octets***

&#x20; ***L\_202401623EN.015707.fmx.tif - 1072 octets***

&#x20; ***L\_202401623EN.015801.fmx.tif - 9070 octets***

&#x20; ***L\_202401623EN.017201.fmx.tif - 5370 octets***



***PDF :***

&#x20; ***CL2013R0575EN0210010.0001.pdf - 8195736 octets***



***HTML :***

&#x20; ***CL2013R0575EN0210010.0001.html - 13202626 octets***







*Oui, cette fois le Test 6 est réellement validé.*



*On a maintenant la preuve que la manifestation fmx4 est correctement récupérée et extraite. Pour 32013R0575, la version consolidée résolue est :*



*02013R0575-20260626*



*et le package téléchargé contient bien :*



*XML :*

*- CL2013R0575EN0210010.0001.doc.xml*

*- CL2013R0575EN0210010.0001.xml*

*- de nombreux .tif / .fmx.tif*





*PDF :*

*- CL2013R0575EN0210010.0001.pdf*





*HTML :*

*- CL2013R0575EN0210010.0001.html*



*Le point important est que FORMEX n’est pas seulement un XML : le package contient aussi de nombreuses ressources images .tif. Cela sera crucial plus tard pour ton objectif d’extraction exhaustive avec tableaux, images, annexes, etc.*



*Le warning :*



*XMLParsedAsHTMLWarning*



*vient du fait qu’on a restauré le comportement original avec :*



*BeautifulSoup(..., "lxml")*



*sur une NOTICE XML. Ce n’est pas bloquant ; le téléchargement fonctionne. Je garde la remarque pour le document, sans changer la logique maintenant.*



*Prochaine étape : Test 6c — inspecter les deux XML FORMEX*



*Avant de lancer xml\_parser.py, je veux comprendre exactement le rôle de :*



*CL2013R0575EN0210010.0001.doc.xml*

*CL2013R0575EN0210010.0001.xml*



*Crée :*



*tests\_manual\\test\_06c\_inspect\_formex.py*



*Puis exécute :*



*python tests\_manual\\test\_06c\_inspect\_formex.py*



*Ce test est encore 100 % local.*



*Ce qu’on veut déterminer avant le parser :*



*.doc.xml*

&#x20;  *↓*

*wrapper / description / orchestration ?*





*.xml principal*

&#x20;  *↓*

*corps normatif*

*articles*

*divisions*

*annexes*

*tables*

*images*

*considérants*



*Ensuite seulement, nous lancerons le xml\_parser.py actuel et nous comparerons ce qu’il extrait réellement avec tout ce que contient le FORMEX. C’est là qu’on pourra mesurer précisément les pertes éventuelles.*

*=========================================================================*









***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_06c\_inspect\_formex.py***

***================================================================================***

***INSPECTION FORMEX***

***================================================================================***



***--------------------------------------------------------------------------------***

***Fichier : CL2013R0575EN0210010.0001.doc.xml***

***Taille  : 1284 octets***



***Début du fichier :***

***<?xml version="1.0" encoding="utf-8"?><DOC xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://formex.publications.europa.eu/schema/formex-06.02.1-20231031.xd"><PUBLICATION.REF FILE="NA"><COLL>L</COLL><NO.OJ>176</NO.OJ><DATE ISO="20130627">20130627</DATE><LG.OJ>EN</LG.OJ></PUBLICATION.REF><FMX><DOC.MAIN.PUB NO.SEQ="0001" SYNOPTISM="D0001"><LG.DOC>EN</LG.DOC><LEGAL.VALUE>REG</LEGAL.VALUE><NO.CELEX>32013R0575</NO.CELEX><DATE ISO="20130626">20130626</DATE><PAGE.FIRST>1</PAGE.FIRST><PAGE.LAST>895</PAGE.LAST><PAGE.TOTAL>895</PAGE.TOTAL><PAGE.SEQ>1</PAGE.SEQ><REF.PHYS FILE="CL2013R0575EN0210010.0001.xml" TYPE="DOC.XML"/></DOC.MAIN.PUB></FMX><PAPER><VOLUME.PAPER><ITEM.VOLUME REF.NO.SEQ="0001"><TITLE ID.TITLE="T0001"><TI><P>Regulation (EU) No 575/2013 of the***



***Marqueurs principaux :***

***<DOC                 2***

***<DOCUMENT            0***

***<ARTICLE             0***

***<ENACTING.TERMS      0***

***<DIVISION            0***

***<ANNEX               0***

***<TABLE               0***

***<TBL                 0***

***<IMG                 0***

***<INCL.ELEMENT        0***

***<GR.CONSID           0***

***<PREAMBLE            0***

***<NO.CELEX            1***

***<TITLE               2***



***Références .tif : 0***



***Root tag : DOC***

***Enfants directs : 4***

&#x20;***- PUBLICATION.REF***

&#x20;***- FMX***

&#x20;***- PAPER***

&#x20;***- PDF***



***--------------------------------------------------------------------------------***

***Fichier : CL2013R0575EN0210010.0001.xml***

***Taille  : 3318545 octets***



***Début du fichier :***

***<?xml version="1.0" encoding="utf-8"?><CONS.ACT xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance" xsi:noNamespaceSchemaLocation="http://formex.publications.europa.eu/schema/formex-06.02.1-20231031.xd"><INFO.CONSLEG CONSLEG.DATE="20260306" CONSLEG.REF="2013R0575" DATE.LAST.MOD="20250919" END="NONE" END.DATE="99999999" LEG.VAL="REG" PROD.SEQ="021.001.0" START.DATE="20260626"/><INFO.PROD PROD.DATE="20260306" PROD.SYSTEM="CONSLEG.NEW" PRODUCER="ES"/><CONS.DOC><BIB.INSTANCE><DOCUMENT.REF FILE="CL2013R0575EN0210010.0001.doc.xml"><LG.OJ>EN</LG.OJ><PAGE.FIRST>1</PAGE.FIRST></DOCUMENT.REF><DATE ISO="20260626">20260626</DATE><LG.DOC>EN</LG.DOC><PAGE.FIRST>1</PAGE.FIRST><PAGE.SEQ>1</PAGE.SEQ><PAGE.LAST>895</PAGE.LAST><PAGE.TOTAL>895</PAGE.TOTAL><INCLUSIONS><INCL.ELEMENT CONTENT="FORMULA" FILEREF=***



***Marqueurs principaux :***

***<DOC                 31***

***<DOCUMENT            31***

***<ARTICLE             790***

***<ENACTING.TERMS      1***

***<DIVISION            203***

***<ANNEX               0***

***<TABLE               0***

***<TBL                 79***

***<IMG                 0***

***<INCL.ELEMENT        334***

***<GR.CONSID           0***

***<PREAMBLE            3***

***<NO.CELEX            30***

***<TITLE               309***



***Références .tif : 334***



***Root tag : CONS.ACT***

***Enfants directs : 3***

&#x20;***- INFO.CONSLEG***

&#x20;***- INFO.PROD***

&#x20;***- CONS.DOC***









***==============================>***





*Très bon résultat. Le Test 6c clarifie enfin la structure réelle du package FORMEX.*



*Le petit fichier :*



*CL2013R0575EN0210010.0001.doc.xml*



*est clairement un descripteur/wrapper FORMEX, pas le texte juridique. Il contient notamment :*



*<NO.CELEX>32013R0575</NO.CELEX>*

*<REF.PHYS*

&#x20;   *FILE="CL2013R0575EN0210010.0001.xml"*

&#x20;   *TYPE="DOC.XML"*

*/>*



*Donc son rôle est essentiellement de décrire la publication et de pointer vers le vrai fichier XML.*



*Le fichier important est :*



*CL2013R0575EN0210010.0001.xml*



*avec :*



*Root : CONS.ACT*





*INFO.CONSLEG*

*INFO.PROD*

*CONS.DOC*



*et surtout un contenu substantiel :*



*ARTICLE          : 790*

*DIVISION         : 203*

*ENACTING.TERMS   : 1*

*TBL              : 79*

*INCL.ELEMENT     : 334*

*références .tif  : 334*

*PREAMBLE         : 3*

*NO.CELEX         : 30*

*TITLE            : 309*



*Il y a donc déjà un point majeur à surveiller pour le parser actuel : 79 tableaux et 334 inclusions externes/images/formules sont présents dans le FORMEX.*



*Et ceci :*



*<ANNEX : 0*



*ne permet pas encore de dire qu’il n’y a pas d’annexes. Elles peuvent être encodées sous une autre structure FORMEX, par exemple via des divisions ou d’autres balises. On ne conclut donc rien pour l’instant.*



*Je garde toutes ces remarques en mémoire pour le bloc de mise à jour ultérieur.*



*Prochaine étape — Test 7 : lancer le xml\_parser.py actuel sans le modifier*



*C’est exactement le bon moment pour mesurer ce qu’il sait réellement extraire.*



*On va lui donner :*



*data\\input\\02013R0575-20260626\\xml*



*et regarder :*



*combien d’éléments sont produits ;*

*si le .doc.xml perturbe le traitement ;*

*combien d’articles sont récupérés ;*

*si les préambules sont présents ;*

*ce qu’il reste des tableaux ;*

*ce qu’il reste des INCL.ELEMENT / .tif ;*

*quelles métadonnées sont produites.*



*Exécute simplement :*



*python -c "from modules.xml\_parser import from\_xml\_to\_json; import config; x=from\_xml\_to\_json(config.DATA\_PATH / config.INPUTS\_FOLDER, '02013R0575-20260626'); print('ELEMENTS EXTRAITS =', len(x))"*



*Puis donne-moi toute la sortie.*



*Après ça, on fera un audit du JSON généré pour comparer :*



*FORMEX réel*

*vs*

*JSON produit par xml\_parser*



*C’est là qu’on pourra mesurer précisément les pertes du parser actuel.*







***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python -c "from modules.xml\_parser import from\_xml\_to\_json; import config; x=from\_xml\_to\_json(config.DATA\_PATH / config.INPUTS\_FOLDER, '02013R0575-20260626'); print('ELEMENTS EXTRAITS =', len(x))"***

***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\modules\\xml\_parser.py:358: XMLParsedAsHTMLWarning: It looks like you're using an HTML parser to parse an XML document.***



***Assuming this really is an XML document, what you're doing might work, but you should know that using an XML parser will be more reliable. To parse this document as XML, make sure you have the Python package 'lxml' installed, and pass the keyword argument `features="xml"` into the BeautifulSoup constructor.***



***If you want or need to use an HTML parser on this document, you can make this warning go away by filtering it. To do that, run this code before calling the BeautifulSoup constructor:***



&#x20;   ***from bs4 import XMLParsedAsHTMLWarning***

&#x20;   ***import warnings***



&#x20;   ***warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)***



&#x20; ***soup = BeautifulSoup(xml\_content, "lxml")***

***\[xml\_parser] 02013R0575-20260626 -> 770 élément(s)====***

***ELEMENTS EXTRAITS = 770***







***Le Test 7 est techniquement réussi : le parser actuel s’exécute sans erreur et produit :***



***770 éléments***



***Mais je ne veux pas conclure trop vite que « 20 articles sont perdus » par rapport aux 790 vus au Test 6c.***



***La raison est que notre précédent comptage utilisait :***



***upper\_text.count("<ARTICLE")***



***Cela compte toutes les chaînes commençant par <ARTICLE, pas nécessairement uniquement les vraies balises <ARTICLE>. De plus, le parser EKB\_rpc peut ignorer certaines structures supprimées ou situées hors de <ENACTING.TERMS>.***



***Le warning :***



***XMLParsedAsHTMLWarning***



***est non bloquant. Je le conserve comme remarque, mais on ne change rien pour l’instant.***



***La prochaine étape doit être un audit exact XML ↔ JSON, sans modifier le parser.***



***Crée :***



***tests\_manual\\test\_07b\_audit\_parser.py***

***=========================***

***EKB\_rpc utilise un parseur maison basé sur BeautifulSoup + lxml. Il ne transforme pas le FORMEX en JSON via une bibliothèque juridique spécialisée ; il parcourt lui-même les balises FORMEX et reconstruit une structure Document > Division > Article > texte.***



***Le cœur est dans modules/xml\_parser.py. L’étape 3 de la pipeline est explicitement décrite comme « parsing des XML FORMEX vers une structure document/division/article, puis export JSON/TXT ».***



***1. Lecture de tous les XML du dossier***



***La fonction principale est :***



***from\_xml\_to\_json(mydir, myinputs, mytype="xml")***



***Elle prend un dossier comme :***



***data\\input\\02013R0575-20260626\\xml***



***puis récupère tous les fichiers qui finissent par .xml :***



***xml\_files = \[***

&#x20;   ***f for f in os.listdir(base\_path)***

&#x20;   ***if f.lower().endswith(".xml")***

***]***



***Pour chacun :***



***with open(file\_path, encoding="utf-8") as f:***

&#x20;   ***xml\_content = f.read()***





***soup = BeautifulSoup(xml\_content, "lxml")***

***doc = RegDocument(soup)***





***list\_dict.extend(doc.dump())***



***Donc la chaîne est :***



***FORMEX XML***

&#x20;  ***↓***

***BeautifulSoup(..., "lxml")***

&#x20;  ***↓***

***RegDocument***

&#x20;  ***↓***

***Division / Article / GenericTag***

&#x20;  ***↓***

***list\[dict]***

&#x20;  ***↓***

***JSON***



***C'est précisément la raison du warning que nous voyons actuellement :***



***XMLParsedAsHTMLWarning***



***Le code utilise le parser lxml de BeautifulSoup, et non features="xml".***



***2. RegDocument cherche essentiellement <ENACTING.TERMS>***



***Après construction du DOM BeautifulSoup, RegDocument récupère d’abord quelques métadonnées :***



***self.doc\_title = str(GenericTag(soup.find("title")))***





***self.doc\_celex = str(GenericTag(soup.find("no.celex")))***





***self.doc\_oj = str(GenericTag(soup.find("no.oj")))***



***Puis il cherche :***



***legal\_soup = soup.find("enacting.terms")***



***Et dans ce bloc, il ne sélectionne explicitement que :***



***if tag.name == "division":***

&#x20;   ***self.tab\_division.append(Division(tag))***





***elif tag.name == "article":***

&#x20;   ***self.tab\_division.append(Article(tag))***



***Donc le point d'entrée juridique principal est :***



***<ENACTING.TERMS>***

&#x20;       ***│***

&#x20;       ***├── <DIVISION>***

&#x20;       ***│       ↓***

&#x20;       ***│    Division(...)***

&#x20;       ***│***

&#x20;       ***└── <ARTICLE>***

&#x20;               ***↓***

&#x20;            ***Article(...)***



***C'est important : dans le module principal EKB\_rpc, le parser ne reconstruit pas explicitement tout le document FORMEX. Il se concentre surtout sur le corps normatif sous ENACTING.TERMS.***



***3. Division reconstruit la hiérarchie***



***Une Division représente quelque chose comme :***



***PART***

***TITLE***

***CHAPTER***

***SECTION***

***SUBSECTION***

***...***



***Le parser lit son titre puis descend récursivement.***



***Conceptuellement :***



***Division***

***├── title***

***├── subtitle***

***├── Article***

***└── Division***

&#x20;   ***├── Article***

&#x20;   ***└── Division***



***Lorsqu'une division contient une autre division :***



***self.tab\_tag.append(Division(tag, level + 1))***



***Et lorsqu'elle contient un article :***



***self.tab\_tag.append(Article(tag, level + 1))***



***Au moment du dump(), la division ajoute aux métadonnées de chaque article :***



***level 1***

***level 2***

***level 3***

***...***



***C'est ainsi que le JSON obtient la hiérarchie juridique.***



***4. Article devient l'unité principale du JSON***



***Pour chaque balise :***



***<ARTICLE IDENTIFIER="...">***



***la classe Article récupère :***



***self.art\_num = soup.attrs\["identifier"]***



***Puis :***



***if tag.name == "ti.art":***

&#x20;   ***self.title = ...***





***elif tag.name == "sti.art":***

&#x20;   ***self.subtitle = ...***



***Le reste du contenu passe dans :***



***GenericTag(...)***



***L'article est finalement converti en dictionnaire :***



***{***

&#x20;   ***"text": ...,***

&#x20;   ***"text\_length": ...,***

&#x20;   ***"metadata": {***

&#x20;       ***"Article\_number": ...,***

&#x20;       ***"Article\_Title": ...***

&#x20;   ***}***

***}***



***Donc un objet JSON correspond essentiellement à un article réglementaire.***



***5. GenericTag transforme récursivement le XML en texte***



***C'est la partie la plus importante pour comprendre ce qui est conservé ou perdu.***



***GenericTag prend n'importe quelle balise enfant de l'article et descend récursivement :***



***for tag in soup.contents:***

&#x20;   ***self.tab\_tag.append(GenericTag(tag, self.level))***



***Il traite également les nœuds texte :***



***if isinstance(soup, NavigableString):***

&#x20;   ***self.tab\_tag.append(TextTag(soup))***



***Puis \_\_str\_\_() produit du texte.***



***Il possède quelques règles spécifiques :***



***quot.start  → ‘***

***quot.end    → ’***

***no.p        → indentation***

***item        → saut de ligne***

***parag       → saut de ligne***

***p           → saut de ligne***

***alinea      → saut de ligne***

***no.parag    → espace***



***Il ignore aussi explicitement :***



***note***



***et tient compte des instructions FORMEX :***



***ACTION="DELETED"***



***pour ne plus ajouter le contenu supprimé.***



***Donc par exemple un XML comme :***



***<ARTICLE IDENTIFIER="92">***

&#x20;   ***<TI.ART>Article 92</TI.ART>***





&#x20;   ***<PARAG>***

&#x20;       ***<NO.P>1.</NO.P>***

&#x20;       ***<P>Institutions shall at all times satisfy...</P>***

&#x20;   ***</PARAG>***

***</ARTICLE>***



***devient conceptuellement :***



***{***

&#x20; ***"text": "# Article 92 :\\n1. Institutions shall at all times satisfy...\\n",***

&#x20; ***"text\_length": 65,***

&#x20; ***"metadata": {***

&#x20;   ***"Article\_number": "92",***

&#x20;   ***"Article\_Title": "Article 92 : ..."***

&#x20; ***}***

***}***

***6. Les métadonnées de document sont ensuite injectées***



***Quand RegDocument.dump() récupère les articles, il complète leurs métadonnées avec :***



***sub\_dict\["metadata"]\["no.oj"] = self.doc\_oj***

***sub\_dict\["metadata"]\["celex"] = self.doc\_celex***

***sub\_dict\["metadata"]\["document"] = self.doc\_title***



***Donc un élément peut ressembler à :***



***{***

&#x20; ***"text": "...",***

&#x20; ***"text\_length": 1234,***

&#x20; ***"metadata": {***

&#x20;   ***"Article\_number": "92",***

&#x20;   ***"Article\_Title": "Article 92 : Own funds requirements",***

&#x20;   ***"level 3": "SECTION 1 : ...",***

&#x20;   ***"level 2": "CHAPTER 1 : ...",***

&#x20;   ***"level 1": "PART THREE : ...",***

&#x20;   ***"no.oj": "...",***

&#x20;   ***"celex": "...",***

&#x20;   ***"document": "Regulation (EU) No 575/2013 ..."***

&#x20; ***}***

***}***



***7. EKB\_rpc crée ensuite un id hiérarchique***



***Après le doc.dump(), from\_xml\_to\_json() appelle :***



***id\_value = create\_id(temp\["metadata"], sep=" > ")***



***Puis :***



***temp\["metadata"] = {***

&#x20;   ***"id": id\_value,***

&#x20;   ***\*\*temp\["metadata"]***

***}***



***create\_id() utilise notamment :***



***Article\_number***

***Article\_Title***

***level 1***

***level 2***

***...***

***no.oj***

***celex***

***document***



***et construit une chaîne avec :***



&#x20;***>***



***comme séparateur.***



***Cela donne conceptuellement :***



***Regulation 575/2013***

&#x20;***> CELEX***

&#x20;***> PART THREE***

&#x20;***> TITLE I***

&#x20;***> CHAPTER 1***

&#x20;***> Article 92***

***8. Puis écriture du JSON***



***Enfin :***



***json\_path = os.path.join(***

&#x20;   ***json\_dir,***

&#x20;   ***f"{myinputs}.json"***

***)***





***with open(json\_path, "w", encoding="utf-8") as fp:***

&#x20;   ***json.dump(***

&#x20;       ***processed\_list,***

&#x20;       ***fp,***

&#x20;       ***indent=2,***

&#x20;       ***ensure\_ascii=False***

&#x20;   ***)***



***Dans notre cas :***



***data***

***└── input***

&#x20;   ***└── 02013R0575-20260626***

&#x20;       ***├── xml***

&#x20;       ***│   ├── CL2013R0575EN0210010.0001.doc.xml***

&#x20;       ***│   └── CL2013R0575EN0210010.0001.xml***

&#x20;       ***│***

&#x20;       ***├── json***

&#x20;       ***│   └── 02013R0575-20260626.json***

&#x20;       ***│***

&#x20;       ***└── txt***

&#x20;           ***├── 02013R0575-20260626\_short.txt***

&#x20;           ***└── 02013R0575-20260626\_long.txt***



***Le même traitement génère donc également deux TXT.***



***Ce qu'EKB\_rpc n'utilise pas***



***Il n'utilise pas :***



***xmltodict***

***ElementTree pour construire le JSON***

***lxml.etree avec XSD FORMEX***

***un parser officiel FORMEX***

***un mapping XSD → objets Python***



***Le schéma que nous avons vu :***



***formex-06.02.1-20231031.xd***



***n'est pas utilisé pour valider ou interpréter le document.***



***En pratique, EKB\_rpc fait :***



***BeautifulSoup***

***+***

***connaissance codée en dur de quelques balises FORMEX***

***+***

***classes Python maison***

***Et c'est important par rapport à notre fichier actuel***



***Notre FORMEX principal contient :***



***790 occurrences commençant par ARTICLE***

***203 DIVISION***

***79 TBL***

***334 INCL.ELEMENT***

***334 références .tif***

***3 PREAMBLE***



***Mais le modèle JSON EKB\_rpc est essentiellement :***



***ARTICLE***

***├── text***

***└── metadata***



***GenericTag descend dans les balises mais ne construit pas de représentation JSON dédiée pour :***



***table***

***row***

***cell***

***cell fusionnée***

***formula***

***image***

***TIF***

***INCL.ELEMENT***



***Le registre de remarques avait déjà identifié cette caractéristique : les tables, formules, images et structures riches sont essentiellement aplaties dans la représentation textuelle, et tous les XML du dossier sont parcourus sans classification explicite de leur rôle.***



***En résumé***



***Le fonctionnement exact est :***



***FORMEX fmx4***

&#x20;    ***│***

&#x20;    ***▼***

***BeautifulSoup(xml, "lxml")***

&#x20;    ***│***

&#x20;    ***▼***

***RegDocument***

&#x20;    ***│***

&#x20;    ***└── recherche <enacting.terms>***

&#x20;             ***│***

&#x20;             ***▼***

&#x20;          ***Division***

&#x20;             ***│***

&#x20;             ***├── Division***

&#x20;             ***│***

&#x20;             ***└── Article***

&#x20;                    ***│***

&#x20;                    ***▼***

&#x20;                ***GenericTag***

&#x20;                    ***│***

&#x20;             ***XML récursif → texte***

&#x20;                    ***│***

&#x20;                    ***▼***

&#x20;              ***Article.dump()***

&#x20;                    ***│***

&#x20;          ***text + text\_length***

&#x20;               ***+ metadata***

&#x20;                    ***│***

&#x20;                    ***▼***

&#x20;         ***ajout hierarchy / CELEX***

&#x20;                    ***│***

&#x20;                    ***▼***

&#x20;                ***create\_id()***

&#x20;                    ***│***

&#x20;                    ***▼***

&#x20;                 ***JSON***



***Donc les 770 éléments que nous venons d'obtenir sont le résultat de ce modèle article-centrique, pas une conversion exhaustive du DOM FORMEX en JSON. La prochaine vérification XML ↔ JSON est donc particulièrement utile pour mesurer précisément ce que cette méthode conserve.***





***===========================================================================================***

***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_07b\_audit\_parser.py***

***================================================================================***

***AUDIT XML PARSER***

***================================================================================***

***XML principal : CL2013R0575EN0210010.0001.xml***

***Wrapper       : CL2013R0575EN0210010.0001.doc.xml***

***JSON          : 02013R0575-20260626.json***

***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\tests\_manual\\test\_07b\_audit\_parser.py:51: XMLParsedAsHTMLWarning: It looks like you're using an HTML parser to parse an XML document.***



***Assuming this really is an XML document, what you're doing might work, but you should know that using an XML parser will be more reliable. To parse this document as XML, make sure you have the Python package 'lxml' installed, and pass the keyword argument `features="xml"` into the BeautifulSoup constructor.***



***If you want or need to use an HTML parser on this document, you can make this warning go away by filtering it. To do that, run this code before calling the BeautifulSoup constructor:***



&#x20;   ***from bs4 import XMLParsedAsHTMLWarning***

&#x20;   ***import warnings***



&#x20;   ***warnings.filterwarnings("ignore", category=XMLParsedAsHTMLWarning)***



&#x20; ***soup = BeautifulSoup(xml\_content, "lxml")***



***--------------------------------------------------------------------------------***

***XML***

***--------------------------------------------------------------------------------***

***Vraies balises <ARTICLE>                : 790***

***ARTICLE sous <ENACTING.TERMS>           : 790***

***ARTICLE hors <ENACTING.TERMS>           : 0***

***Identifiants ARTICLE non vides           : 790***

***Identifiants ARTICLE uniques            : 790***

***Identifiants ARTICLE dupliqués          : 0***



***--------------------------------------------------------------------------------***

***JSON***

***--------------------------------------------------------------------------------***

***Éléments JSON                          : 770***

***Article\_number non vides               : 770***

***Article\_number uniques                 : 770***

***Article\_number dupliqués               : 0***



***--------------------------------------------------------------------------------***

***COMPARAISON***

***--------------------------------------------------------------------------------***

***ARTICLE XML absents du JSON            : 21***

***Article\_number JSON absents du XML     : 1***



***ARTICLE XML ABSENTS DU JSON :***

&#x20;***- 012***

&#x20;***- 015***

&#x20;***- 016***

&#x20;***- 017***

&#x20;***- 050A***

&#x20;***- 050B***

&#x20;***- 050C***

&#x20;***- 050D***

&#x20;***- 095***

&#x20;***- 096***

&#x20;***- 097***

&#x20;***- 098***

&#x20;***- 155***

&#x20;***- 167***

&#x20;***- 202***

&#x20;***- 217***

&#x20;***- 225***

&#x20;***- 388***

&#x20;***- 430B***

&#x20;***- 467***

&#x20;***- 496***



***ARTICLE\_NUMBER JSON ABSENTS DU XML :***

&#x20;***- PREAMBLE:CL2013R0575EN0210010.0001.xml***



***--------------------------------------------------------------------------------***

***ORIGINE DES ÉLÉMENTS JSON***

***--------------------------------------------------------------------------------***

***CL2013R0575EN0210010.0001.xml                         770***



***--------------------------------------------------------------------------------***

***TYPES DE CONTENU JSON***

***--------------------------------------------------------------------------------***

***article                           769***

***preamble                            1***



***========================================================================================================================================>***





***Oui, ce résultat est très utile : les chiffres se réconcilient exactement.***



***790 articles réels dans le FORMEX***

***- 21 articles absents du JSON***

***= 769 articles JSON***





***769 articles***

***+ 1 bloc PREAMBLE ajouté par notre parser adapté***

***= 770 éléments JSON***



***Donc le 770 obtenu au Test 7 n’était pas mystérieux.***



***Ce qu’on peut déjà valider***



***Le wrapper :***



***CL2013R0575EN0210010.0001.doc.xml***



***ne crée aucun bruit dans le JSON pour ce document. Les 770 éléments proviennent tous de :***



***CL2013R0575EN0210010.0001.xml***



***C’est une bonne nouvelle.***



***Le parser produit :***



***769 articles***

***1 preamble***

***0 doublon***



***et tous les Article\_number produits sont uniques.***



***Le vrai sujet : les 21 articles absents***



***Ils sont :***



***012***

***015***

***016***

***017***

***050A***

***050B***

***050C***

***050D***

***095***

***096***

***097***

***098***

***155***

***167***

***202***

***217***

***225***

***388***

***430B***

***467***

***496***



***Ce n’est manifestement pas simplement un problème d’identifiants alphanumériques, puisque des articles numériques ordinaires comme 012, 095, 155, 202, etc. sont aussi concernés.***



***Et le parser sait stocker Article\_number comme chaîne ; il n’y a donc aucune raison intrinsèque pour qu’un 050A soit refusé.***



***Mon hypothèse principale***



***Le code EKB\_rpc possède une logique spéciale autour des Processing Instructions FORMEX :***



***if isinstance(tag, ProcessingInstruction):***

&#x20;   ***is\_to\_delete = 'ACTION="DELETED"' in str(tag)***



***puis :***



***elif not is\_to\_delete:***

&#x20;   ***...***



***Il est donc très possible que ces 21 articles correspondent à des dispositions présentes structurellement dans le FORMEX consolidé mais signalées comme :***



***ACTION="DELETED"***



***ou situées entre des instructions de traitement qui indiquent qu’elles ne doivent plus appartenir au texte consolidé actif.***



***Mais il faut le prouver avant de dire que les 21 articles sont volontairement éliminés.***



***Test 07c — pourquoi ces 21 articles disparaissent ?***



***Crée :***



***tests\_manual\\test\_07c\_missing\_articles.py***





***==========================>***

***Puis :***



***python tests\_manual\\test\_07c\_missing\_articles.py***

***Pourquoi ce test est important***



***Si on obtient :***



***21 articles avec ACTION=DELETED***

***0 sans ACTION=DELETED***



***alors le comportement du parser sera probablement fonctionnellement intentionnel :***



***FORMEX consolidé***

&#x20;   ***contient encore la structure historique***

&#x20;             ***↓***

***ACTION="DELETED"***

&#x20;             ***↓***

***EKB\_rpc l'exclut du texte actif***



***Dans ce cas, les 21 articles ne seraient pas vraiment une « perte ».***



***En revanche, si on obtient par exemple :***



***15 avec ACTION=DELETED***

***6 sans ACTION=DELETED***



***alors les 6 autres deviendraient de vraies anomalies à investiguer.***



***Je garde aussi en mémoire le résultat du Test 07b pour l’intégrer plus tard au bloc de remarques.***



***=================================================================RESULTAT===================================================================================================================================================================***

***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_07c\_missing\_articles.py***

***====================================================================================================***

***AUDIT DES 21 ARTICLES ABSENTS DU JSON***

***====================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***





***====================================================================================================***

***ARTICLE 012***

***====================================================================================================***

***Titre : Article 12***

***Longueur texte : 477***

***Début texte : Article 12Financial holding company or mixed financial holding company with both a subsidiary credit institution and a subsidiary investment firmWhere a financial holding company or a mixed financial holding company has at least one credit institutio***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- PI target='CLG.MDFO' text='ID="O017001M006000" IDREF="C017001M006000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:4" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='010A'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C017001M006000" IDREF="O017001M006000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='011'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O009001M004000" IDREF="C009001M004000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:7" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C009001M004000" IDREF="O009001M004000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O014001M002000" IDREF="C014001M002000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32022R2036" ACTIVE.LOC="AR:1;PT:2" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='012A'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C014001M002000" IDREF="O014001M002000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O006001M021000" IDREF="C006001M021000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:9" MOD.LEVEL="1"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 015***

***====================================================================================================***

***Titre : Article 15***

***Longueur texte : 3114***

***Début texte : Article 15Derogation from the application of own funds requirements on a consolidated basis for groups of investment firms1.The consolidating supervisor may waive, on a case-by-case basis, the application of Part Three, the associated reporting requi***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- PI target='CLG.MDFO' text='ID="O006001M021000" IDREF="C006001M021000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:9" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='013'***

&#x20; ***- <ARTICLE> IDENTIFIER='014'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C006001M021000" IDREF="O006001M021000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='016'***

&#x20; ***- <ARTICLE> IDENTIFIER='017'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C010001M018000" IDREF="O010001M018000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 016***

***====================================================================================================***

***Titre : Article 16***

***Longueur texte : 558***

***Début texte : Article 16Derogation from the application of the leverage ratio requirements on a consolidated basis for groups of investment firmsWhere all entities in a group of investment firms, including the parent entity, are investment firms that are exempt fr***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='013'***

&#x20; ***- <ARTICLE> IDENTIFIER='014'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C006001M021000" IDREF="O006001M021000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='015'***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='017'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C010001M018000" IDREF="O010001M018000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 017***

***====================================================================================================***

***Titre : Article 17***

***Longueur texte : 1053***

***Début texte : Article 17Supervision of investment firms waived from the application of own funds requirements on a consolidated basis1.Investment firms in a group which has been granted the waiver provided for in Article 15 shall notify the competent authorities o***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='014'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C006001M021000" IDREF="O006001M021000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='015'***

&#x20; ***- <ARTICLE> IDENTIFIER='016'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C010001M018000" IDREF="O010001M018000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 050A***

***====================================================================================================***

***Titre : Article 50a***

***Longueur texte : 2036***

***Début texte : Article 50aCalculation of KCCP1.For the purposes of Article 308 of Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firmsOJ L 176, 27.6.2013, p***



***Processing Instructions dans l'article : 1***

&#x20; ***- target='PAGE' text="NO='841'"***



***5 siblings précédents :***

&#x20; ***- <TITLE>***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***ACTION="DELETED" dans le contexte : False***



***====================================================================================================***

***ARTICLE 050B***

***====================================================================================================***

***Titre : Article 50b***

***Longueur texte : 4004***

***Début texte : Article 50bGeneral rules for the calculation of KCCPFor the purposes of the calculation laid down in Article 50a(2), the following shall apply:(a)a CCP shall calculate the value of the exposures it has to its clearing members as follows:(i)for exposu***



***Processing Instructions dans l'article : 1***

&#x20; ***- target='PAGE' text="NO='842'"***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***



***5 siblings suivants :***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***ACTION="DELETED" dans le contexte : False***



***====================================================================================================***

***ARTICLE 050C***

***====================================================================================================***

***Titre : Article 50c***

***Longueur texte : 1756***

***Début texte : Article 50cReporting of information1.For the purposes of Article 308 of Regulation (EU) No 575/2013, a CCP shall report the following information to those of its clearing members which are institutions and to their competent authorities:(a)the hypoth***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***



***5 siblings suivants :***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***ACTION="DELETED" dans le contexte : False***



***====================================================================================================***

***ARTICLE 050D***

***====================================================================================================***

***Titre : Article 50d***

***Longueur texte : 1653***

***Début texte : Article 50dCalculation of specific items to be reported by the CCPFor the purposes of Article 50c, the following shall apply:(a)where the rules of a CCP provide that it use part or all of its financial resources in parallel to the pre-funded contribu***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***



***5 siblings suivants :***

&#x20; ***aucun***



***ACTION="DELETED" dans le contexte : False***



***====================================================================================================***

***ARTICLE 095***

***====================================================================================================***

***Titre : Article 95***

***Longueur texte : 1827***

***Début texte : Article 95Own funds requirements for investment firms with limited authorisation to provide investment services1.For the purposes of Article 92(3), investment firms that are not authorised to provide the investment services and activities listed in p***



***Processing Instructions dans l'article : 2***

&#x20; ***- target='CLG.MDFO' text='ID="O018001M075000" IDREF="C018001M075000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:31" MOD.LEVEL="1"'***

&#x20; ***- target='CLG.MDFC' text='ID="C018001M075000" IDREF="O018001M075000"'***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- PI target='CLG.MDFO' text='ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='096'***

&#x20; ***- <ARTICLE> IDENTIFIER='097'***

&#x20; ***- <ARTICLE> IDENTIFIER='098'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C021001M001000" IDREF="O021001M001000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 096***

***====================================================================================================***

***Titre : Article 96***

***Longueur texte : 1477***

***Début texte : Article 96Own funds requirements for investment firms which hold initial capital as laid down in Article 28(2) of Directive 2013/36/EU1.For the purposes of Article 92(3), the following categories of investment firm which hold initial capital in accor***



***Processing Instructions dans l'article : 2***

&#x20; ***- target='CLG.MDFO' text='ID="O018001M076000" IDREF="C018001M076000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:32" MOD.LEVEL="1"'***

&#x20; ***- target='CLG.MDFC' text='ID="C018001M076000" IDREF="O018001M076000"'***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- PI target='CLG.MDFO' text='ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='095'***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='097'***

&#x20; ***- <ARTICLE> IDENTIFIER='098'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C021001M001000" IDREF="O021001M001000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 097***

***====================================================================================================***

***Titre : Article 97***

***Longueur texte : 1755***

***Début texte : Article 97Own Funds based on Fixed Overheads1.In accordance with Articles 95 and 96, an investment firm and firms referred to in point (2)(c) of Article 4(1) that provide the investment services and activities listed in points (2) and (4) of Section***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- PI target='CLG.MDFO' text='ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='095'***

&#x20; ***- <ARTICLE> IDENTIFIER='096'***



***5 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='098'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C021001M001000" IDREF="O021001M001000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 098***

***====================================================================================================***

***Titre : Article 98***

***Longueur texte : 1248***

***Début texte : Article 98Own funds for investment firms on a consolidated basis1.In the case of the investment firms referred to in Article 95(1) in a group, where that group does not include credit institutions, a parent investment firm in a Member State shall app***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- PI target='CLG.MDFO' text='ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='095'***

&#x20; ***- <ARTICLE> IDENTIFIER='096'***

&#x20; ***- <ARTICLE> IDENTIFIER='097'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C021001M001000" IDREF="O021001M001000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 155***

***====================================================================================================***

***Titre : Article 155***

***Longueur texte : 3850***

***Début texte : Article 155Risk-weighted exposure amounts for equity exposures1.Institutions shall determine their risk-weighted exposure amounts for equity exposures, excluding those deducted in accordance with Part Two or subject to a 250 % risk weight in accordan***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='153'***

&#x20; ***- <ARTICLE> IDENTIFIER='154'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M173000" IDREF="C018001M173000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:80" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M173000" IDREF="O018001M173000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='156'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 167***

***====================================================================================================***

***Titre : Article 167***

***Longueur texte : 337***

***Début texte : Article 167Equity exposures1.The exposure value of equity exposures shall be the accounting value remaining after specific credit risk adjustment have been applied.2.The exposure value of off-balance sheet equity exposures shall be its nominal value***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='166'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M213000" IDREF="C018001M213000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:93" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M213000" IDREF="O018001M213000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='168'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 202***

***====================================================================================================***

***Titre : Article 202***

***Longueur texte : 1537***

***Début texte : Article 202Eligibility of protection providers under the IRB Approach which qualify for the treatment set out in Article 153(3)An institution may use institutions, investment firms, insurance and reinsurance undertakings and export credit agencies as***



***Processing Instructions dans l'article : 2***

&#x20; ***- target='CLG.MDFO' text='ID="O010001M034000" IDREF="C010001M034000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:19" MOD.LEVEL="1"'***

&#x20; ***- target='CLG.MDFC' text='ID="C010001M034000" IDREF="O010001M034000"'***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='201'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M280000" IDREF="C018001M280000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:116" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M280000" IDREF="O018001M280000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='203'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 217***

***====================================================================================================***

***Titre : Article 217***

***Longueur texte : 3451***

***Début texte : Article 217Requirements to qualify for the treatment set out in Article 153(3)1.To be eligible for the treatment set out in Article 153(3), credit protection deriving from a guarantee or credit derivative shall meet the following conditions:(a)the un***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='213'***

&#x20; ***- <ARTICLE> IDENTIFIER='214'***

&#x20; ***- <ARTICLE> IDENTIFIER='215'***

&#x20; ***- <ARTICLE> IDENTIFIER='216'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M294000" IDREF="C018001M294000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:124" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M294000" IDREF="O018001M294000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 225***

***====================================================================================================***

***Titre : Article 225***

***Longueur texte : 5487***

***Début texte : Article 225Own estimates of volatility adjustments under the Financial Collateral Comprehensive Method1.The competent authorities shall permit institutions to use their own volatility estimates for calculating the volatility adjustments to be applied***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='221'***

&#x20; ***- <ARTICLE> IDENTIFIER='222'***

&#x20; ***- <ARTICLE> IDENTIFIER='223'***

&#x20; ***- <ARTICLE> IDENTIFIER='224'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M306000" IDREF="C018001M306000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:131" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M306000" IDREF="O018001M306000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M307000" IDREF="C018001M307000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:132" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='226'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M307000" IDREF="O018001M307000"'***

&#x20; ***- PI target='PAGE' text="NO='321'"***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 388***

***====================================================================================================***

***Titre : Article 388***

***Longueur texte : 392***

***Début texte : Article 388Negative ScopeThis Part shall not apply to investment firms that fulfil the criteria set out in Article 95(1) or Article 96(1).This Part shall not apply to a group on the basis of its consolidated situation, if that group only includes inv***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='387'***

&#x20; ***- PI target='PAGE' text="NO='616'"***

&#x20; ***- PI target='CLG.MDFO' text='ID="O010001M039000" IDREF="C010001M039000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:24" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C010001M039000" IDREF="O010001M039000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='389'***

&#x20; ***- <ARTICLE> IDENTIFIER='390'***

&#x20; ***- <ARTICLE> IDENTIFIER='391'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O010001M133000" IDREF="C010001M133000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:95" MOD.LEVEL="1"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 430B***

***====================================================================================================***

***Titre : Article 430b***

***Longueur texte : 3362***

***Début texte : Article 430bSpecific reporting requirements for market risk1.From the date of application of the delegated act referred to in Article 461a, credit institutions that do not meet the conditions set out in Article 94(1) nor the conditions set out in Art***



***Processing Instructions dans l'article : 2***

&#x20; ***- target='CLG.MDFO' text='ID="O007001M001000" IDREF="C007001M001000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:30" MOD.LEVEL="1"'***

&#x20; ***- target='CLG.MDFC' text='ID="C007001M001000" IDREF="O007001M001000"'***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='430'***

&#x20; ***- PI target='PAGE' text="NO='712'"***

&#x20; ***- <ARTICLE> IDENTIFIER='430A'***

&#x20; ***- PI target='PAGE' text="NO='713'"***

&#x20; ***- PI target='CLG.MDFO' text='ID="O018001M468000" IDREF="C018001M468000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:216" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M468000" IDREF="O018001M468000"'***

&#x20; ***- <ARTICLE> IDENTIFIER='430C'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 467***

***====================================================================================================***

***Titre : Article 467***

***Longueur texte : 1590***

***Début texte : Article 467Unrealised losses measured at fair value1.By way of derogation from Article 35, during the period from 1 January 2014 to 31 December 2017 institutions shall include in the calculation of their Common Equity Tier 1 items only the applicable***



***Processing Instructions dans l'article : 0***



***5 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- PI target='CLG.MDFO' text='ID="O008001M004000" IDREF="C008001M004000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32020R0873" ACTIVE.LOC="AR:1;PT:5" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C008001M004000" IDREF="O008001M004000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O008001M005000" IDREF="C008001M005000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32020R0873" ACTIVE.LOC="AR:1;PT:6" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='468'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C008001M005000" IDREF="O008001M005000"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***ARTICLE 496***

***====================================================================================================***

***Titre : Article 496***

***Longueur texte : 1585***

***Début texte : Article 496Own funds requirements for covered bonds1.Competent authorities may waive in full or in part the 10 % limit for senior units issued by French Fonds Communs de Créances or by securitisation entities which are equivalent to French Fonds Comm***



***Processing Instructions dans l'article : 2***

&#x20; ***- target='CLG.MDFO' text='ID="O003001M001000" IDREF="C003001M001000" ACTION="REPLACED" LEVEL="TEXT" COMMAND="EXPLICIT" ACTIVE.DOC="32017R2188" ACTIVE.LOC="AR:1" MOD.LEVEL="1"'***

&#x20; ***- target='CLG.MDFC' text='ID="C003001M001000" IDREF="O003001M001000"'***



***5 siblings précédents :***

&#x20; ***- <ARTICLE> IDENTIFIER='495G'***

&#x20; ***- <ARTICLE> IDENTIFIER='495H'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C018001M990000" IDREF="O018001M990000"'***

&#x20; ***- PI target='PAGE' text="NO='806'"***

&#x20; ***- PI target='CLG.MDFO' text='ID="O013001M015000" IDREF="C013001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2160" ACTIVE.LOC="AR:1;PT:6" MOD.LEVEL="1"'***



***5 siblings suivants :***

&#x20; ***- PI target='CLG.MDFC' text='ID="C013001M015000" IDREF="O013001M015000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O006001M092000" IDREF="C006001M092000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:130" MOD.LEVEL="1"'***

&#x20; ***- <ARTICLE> IDENTIFIER='497'***

&#x20; ***- PI target='CLG.MDFC' text='ID="C006001M092000" IDREF="O006001M092000"'***

&#x20; ***- PI target='CLG.MDFO' text='ID="O009001M114000" IDREF="C009001M114000" ACTION="REPLACED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:33" MOD.LEVEL="1"'***



***ACTION="DELETED" dans le contexte : True***



***====================================================================================================***

***RESUME***

***====================================================================================================***

***Articles avec ACTION=DELETED dans le contexte : 17***

***Articles sans ACTION=DELETED dans le contexte : 4***

































***Le résultat permet déjà de séparer les 21 articles manquants en deux catégories.***



***Pour 17 articles, on voit un bloc CLG.MDFO ... ACTION="DELETED" qui les encadre, suivi du CLG.MDFC correspondant. C’est notamment très clair pour 015–017 ou 095–098. Leur absence du JSON semble donc intentionnelle : le FORMEX conserve leur structure historique, tandis que le parser EKB\_rpc élimine le bloc supprimé.***



***En revanche, les quatre articles :***



***050A***

***050B***

***050C***

***050D***



***sont différents. Ils ont du contenu substantiel, leurs titres sont présents, et notre audit local n’a trouvé aucun ACTION="DELETED" autour d’eux.***



***Je ne conclurais toutefois pas encore à une perte du parser. Il y a deux hypothèses principales :***



***Hypothèse A***

***050A–050D sont dans une structure parente entière***

***marquée DELETED à un niveau supérieur.***





***Hypothèse B***

***050A–050D sont sous une balise intermédiaire que***

***RegDocument / Division ne parcourt pas récursivement.***



***La deuxième hypothèse est particulièrement intéressante, car EKB\_rpc n’effectue pas un parcours XML générique pour créer les articles : il attend principalement des chemins constitués de DIVISION et ARTICLE.***



***Test 07d — inspecter le chemin structurel des 4 articles***



***Crée :***



***tests\_manual\\test\_07d\_article\_structure.py***

























***Puis :***



***python tests\_manual\\test\_07d\_article\_structure.py***



***Ce test doit nous donner quelque chose de particulièrement important :***



***ENACTING.TERMS***

&#x20; ***> DIVISION***

&#x20;   ***> DIVISION***

&#x20;     ***> ARTICLE 049***





***versus éventuellement***





***ENACTING.TERMS***

&#x20; ***> autre\_balise***

&#x20;   ***> ARTICLE 050A***



***Si 050A–050D passent par une balise intermédiaire que le parser ne sait pas parcourir, on aura identifié une vraie limite structurelle du parser EKB\_rpc.***



***Si leur chemin est normal mais qu’un ACTION="DELETED" apparaît au niveau de leur parent, leur exclusion sera au contraire probablement correcte.***



***Je garde également le résultat du Test 07c dans le registre des remarques à enregistrer plus tard.***





***==========================================================================================================================>***

***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_07d\_article\_structure.py***

***====================================================================================================***

***AUDIT STRUCTUREL ARTICLES FORMEX***

***====================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***



***# ARTICLES MANQUANTS***



***====================================================================================================***

***ARTICLE 050A***

***====================================================================================================***

***Titre / texte : Article 50aCalculation of KCCP1.For the purposes of Article 308 of Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requireme...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<ARTICLE> IDENTIFIER='520'***

&#x20;           ***<ALINEA>***

&#x20;             ***<LIST> TYPE='ARAB'***

&#x20;               ***<ITEM>***

&#x20;                 ***<NP>***

&#x20;                   ***<P>***

&#x20;                     ***<QUOT.S> LEVEL='1'***

&#x20;                       ***<DIVISION>***

&#x20;                         ***<ARTICLE> IDENTIFIER='050A'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***



***10 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <QUOT.S> LEVEL='1'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <P>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <NP>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 5: <ITEM>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <LIST> TYPE='ARAB'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 7: <ALINEA>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 8: <ARTICLE> IDENTIFIER='520'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 9: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 10: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 11: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 12: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 050B***

***====================================================================================================***

***Titre / texte : Article 50bGeneral rules for the calculation of KCCPFor the purposes of the calculation laid down in Article 50a(2), the following shall apply:(a)a CCP shall calculate the value of...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<ARTICLE> IDENTIFIER='520'***

&#x20;           ***<ALINEA>***

&#x20;             ***<LIST> TYPE='ARAB'***

&#x20;               ***<ITEM>***

&#x20;                 ***<NP>***

&#x20;                   ***<P>***

&#x20;                     ***<QUOT.S> LEVEL='1'***

&#x20;                       ***<DIVISION>***

&#x20;                         ***<ARTICLE> IDENTIFIER='050B'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***



***10 siblings suivants :***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <QUOT.S> LEVEL='1'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <P>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <NP>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 5: <ITEM>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <LIST> TYPE='ARAB'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 7: <ALINEA>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 8: <ARTICLE> IDENTIFIER='520'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 9: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 10: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 11: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 12: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 050C***

***====================================================================================================***

***Titre / texte : Article 50cReporting of information1.For the purposes of Article 308 of Regulation (EU) No 575/2013, a CCP shall report the following information to those of its clearing members w...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<ARTICLE> IDENTIFIER='520'***

&#x20;           ***<ALINEA>***

&#x20;             ***<LIST> TYPE='ARAB'***

&#x20;               ***<ITEM>***

&#x20;                 ***<NP>***

&#x20;                   ***<P>***

&#x20;                     ***<QUOT.S> LEVEL='1'***

&#x20;                       ***<DIVISION>***

&#x20;                         ***<ARTICLE> IDENTIFIER='050C'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***



***10 siblings suivants :***

&#x20; ***- PI target='PAGE' text="NO='844'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050D'***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <QUOT.S> LEVEL='1'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <P>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <NP>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 5: <ITEM>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <LIST> TYPE='ARAB'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 7: <ALINEA>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 8: <ARTICLE> IDENTIFIER='520'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 9: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 10: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 11: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 12: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 050D***

***====================================================================================================***

***Titre / texte : Article 50dCalculation of specific items to be reported by the CCPFor the purposes of Article 50c, the following shall apply:(a)where the rules of a CCP provide that it use part or...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<ARTICLE> IDENTIFIER='520'***

&#x20;           ***<ALINEA>***

&#x20;             ***<LIST> TYPE='ARAB'***

&#x20;               ***<ITEM>***

&#x20;                 ***<NP>***

&#x20;                   ***<P>***

&#x20;                     ***<QUOT.S> LEVEL='1'***

&#x20;                       ***<DIVISION>***

&#x20;                         ***<ARTICLE> IDENTIFIER='050D'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='050A'***

&#x20; ***- <ARTICLE> IDENTIFIER='050B'***

&#x20; ***- PI target='PAGE' text="NO='843'"***

&#x20; ***- <ARTICLE> IDENTIFIER='050C'***

&#x20; ***- PI target='PAGE' text="NO='844'"***



***10 siblings suivants :***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <QUOT.S> LEVEL='1'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <P>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <NP>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 5: <ITEM>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <LIST> TYPE='ARAB'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 7: <ALINEA>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 8: <ARTICLE> IDENTIFIER='520'***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 9: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 10: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 11: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 12: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***





***# ARTICLES TEMOINS PRESENTS DANS LE JSON***



***====================================================================================================***

***ARTICLE 049***

***====================================================================================================***

***Titre / texte : Article 49Requirement for deduction where consolidation, supplementary supervision or institutional protection schemes are applied1.For the purposes of calculating own funds on an ...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<DIVISION>***

&#x20;           ***<DIVISION>***

&#x20;             ***<DIVISION>***

&#x20;               ***<ARTICLE> IDENTIFIER='049'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='048'***



***10 siblings suivants :***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 5: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 1***

&#x20;  ***- PI target='CLG.MDFO' text='ID="O004001M015000" IDREF="C004001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32017R2401" ACTIVE.LOC="AR:1;PT:11" MOD.LEVEL="1"'***



***Niveau 6: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 7: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 050***

***====================================================================================================***

***Titre / texte : Article 50Common Equity Tier 1 capitalThe Common Equity Tier 1 capital of an institution shall consist of Common Equity Tier 1 items after the application of the adjustments requir...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<DIVISION>***

&#x20;           ***<DIVISION>***

&#x20;             ***<ARTICLE> IDENTIFIER='050'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***



***10 siblings suivants :***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 1***

&#x20;  ***- PI target='CLG.MDFO' text='ID="O004001M015000" IDREF="C004001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32017R2401" ACTIVE.LOC="AR:1;PT:11" MOD.LEVEL="1"'***



***Niveau 5: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 051***

***====================================================================================================***

***Titre / texte : Article 51Additional Tier 1 itemsAdditional Tier 1 items shall consist of the following:(a)capital instruments, where the conditions laid down in Article 52(1) are met;(b)the share...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<DIVISION>***

&#x20;           ***<DIVISION>***

&#x20;             ***<ARTICLE> IDENTIFIER='051'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***



***10 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='052'***

&#x20; ***- <ARTICLE> IDENTIFIER='053'***

&#x20; ***- <ARTICLE> IDENTIFIER='054'***

&#x20; ***- <ARTICLE> IDENTIFIER='055'***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 1***

&#x20;  ***- PI target='CLG.MDFO' text='ID="O004001M015000" IDREF="C004001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32017R2401" ACTIVE.LOC="AR:1;PT:11" MOD.LEVEL="1"'***



***Niveau 5: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***



***====================================================================================================***

***ARTICLE 052***

***====================================================================================================***

***Titre / texte : Article 52Additional Tier 1 instruments1.Capital instruments shall qualify as Additional Tier 1 instruments only if the following conditions are met:(a)the instruments are directly...***



***CHAINE DES ANCETRES :***

***<CONS.ACT>***

&#x20; ***<CONS.DOC>***

&#x20;   ***<ENACTING.TERMS>***

&#x20;     ***<DIVISION>***

&#x20;       ***<DIVISION>***

&#x20;         ***<DIVISION>***

&#x20;           ***<DIVISION>***

&#x20;             ***<ARTICLE> IDENTIFIER='052'***



***Parent immédiat : <DIVISION>***



***10 siblings précédents :***

&#x20; ***- <TITLE>***

&#x20; ***- <ARTICLE> IDENTIFIER='051'***



***10 siblings suivants :***

&#x20; ***- <ARTICLE> IDENTIFIER='053'***

&#x20; ***- <ARTICLE> IDENTIFIER='054'***

&#x20; ***- <ARTICLE> IDENTIFIER='055'***



***CONTEXTE AUX NIVEAUX SUPERIEURS :***



***Niveau 1: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 2: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 3: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 4: <DIVISION>***

&#x20; ***ACTION=DELETED à proximité : 1***

&#x20;  ***- PI target='CLG.MDFO' text='ID="O004001M015000" IDREF="C004001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32017R2401" ACTIVE.LOC="AR:1;PT:11" MOD.LEVEL="1"'***



***Niveau 5: <ENACTING.TERMS>***

&#x20; ***ACTION=DELETED à proximité : 0***



***Niveau 6: <CONS.DOC>***

&#x20; ***ACTION=DELETED à proximité : 0***





***=====================================================>***

***Oui, ce test apporte une réponse importante : les quatre articles 050A–050D ne sont pas réellement “perdus” comme on pouvait le craindre.***



***Leur chemin XML est :***



***CONS.ACT***

***└── CONS.DOC***

&#x20;   ***└── ENACTING.TERMS***

&#x20;       ***└── DIVISION***

&#x20;           ***└── DIVISION***

&#x20;               ***└── ARTICLE 520***

&#x20;                   ***└── ALINEA***

&#x20;                       ***└── LIST***

&#x20;                           ***└── ITEM***

&#x20;                               ***└── NP***

&#x20;                                   ***└── P***

&#x20;                                       ***└── QUOT.S***

&#x20;                                           ***└── DIVISION***

&#x20;                                               ***├── ARTICLE 050A***

&#x20;                                               ***├── ARTICLE 050B***

&#x20;                                               ***├── ARTICLE 050C***

&#x20;                                               ***└── ARTICLE 050D***



***C’est très différent d’un article normal comme 049, dont le chemin mène directement de plusieurs DIVISION vers <ARTICLE IDENTIFIER="049">.***



***Autrement dit, 050A–050D sont des articles contenus dans une citation structurée (QUOT.S) à l’intérieur de l’article 520. Ils ne constituent donc pas quatre articles autonomes du CRR consolidé. Cela explique pourquoi EKB\_rpc ne crée pas quatre objets JSON supplémentaires pour eux.***



***C’est aussi une découverte importante pour notre audit : les 790 balises <ARTICLE> du XML ne signifient pas nécessairement 790 articles juridiques autonomes du document. Certaines balises <ARTICLE> peuvent représenter du texte législatif cité ou imbriqué dans un autre article.***



***Il reste néanmoins une chose à vérifier : EKB\_rpc ne crée pas 050A–050D comme objets autonomes, mais son GenericTag devrait normalement conserver leur texte à l’intérieur du JSON de l’article 520. C’est ce que nous devons maintenant prouver.***



***Le Test 07d met également en évidence une faiblesse de notre Test 07c : la simple présence d’un ACTION="DELETED" « à proximité » ne suffit pas à conclure qu’un article est supprimé. Les articles témoins 049, 050, 051 et 052, qui sont bien présents dans le JSON, ont eux aussi un ACTION="DELETED" à proximité à un niveau supérieur. Nous devrons donc, pour les 17 autres articles, vérifier les paires exactes CLG.MDFO / CLG.MDFC qui encadrent les blocs, plutôt que d’utiliser uniquement une fenêtre de voisins.***



***Test 07e — vérifier que 050A–050D sont conservés dans l'article 520***



***Crée :***



***tests\_manual\\test\_07e\_nested\_articles.py***





***===========================================================================================================================================================================================================================================>***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_07e\_nested\_articles.py***

***====================================================================================================***

***AUDIT DES ARTICLES IMBRIQUES DANS ARTICLE 520***

***====================================================================================================***



***Article\_number : 520***

***Longueur texte : 11514***



***Début de l'article 520 :***

***### Article 520 : Amendment of Regulation (EU) No 648/2012***

***Regulation (EU) No 648/2012 is amended as follows:***



&#x20;                       ***(1) the following Chapter is added in Title IV:‘CHAPTER 4***

***Calculations and reporting for the purposes of Regulation (EU) No 575/2013***

***Article 50aCalculation of KCCP***

***1. For the purposes of Article 308 of Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms, a CCP shall calculate KCCP as specified in paragraph 2 of this Article for all contracts and transactions it clears for all its clearing members falling within the coverage of the given default fund.***





***2. A CCP shall calculate the hypothetical capital (KCCP) as follows:***

***KCCPimaxEBRMi IMi DFi;0 RW  captial ratiowhere:***

***EBRMiexposure value before risk mitigation that is equal to the exposure value of the CCP to clearing member i arising from all the contracts and transactions with that clearing member, calculated with***



***----------------------------------------------------------------------------------------------------***

***RECHERCHE DES ARTICLES IMBRIQUES***

***----------------------------------------------------------------------------------------------------***



***ARTICLE 050A: TROUVÉ***

***Phrase : Calculation of KCCP***



***Extrait :***

***:***



&#x20;                       ***(1) the following Chapter is added in Title IV:‘CHAPTER 4***

***Calculations and reporting for the purposes of Regulation (EU) No 575/2013***

***Article 50aCalculation of KCCP***

***1. For the purposes of Article 308 of Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms, a CCP shall calculate KCCP as specified in paragraph 2 of this Article for all contracts and transactions it clears for all its clearing members fal***



***ARTICLE 050B: TROUVÉ***

***Phrase : General rules for the calculation of KCCP***



***Extrait :***

***the implementing technical standards referred to in the first subparagraph in accordance with Article 15 of Regulation (EU) No 1093/2010.***



***Article 50bGeneral rules for the calculation of KCCPFor the purposes of the calculation laid down in Article 50a(2), the following shall apply:***



&#x20;                               ***(a) a CCP shall calculate the value of the exposures it has to its clearing members as follows:***

&#x20;                                       ***(i) for exposures arising from contracts and transactions listed in Article 301(1)(a) and (d) of Regulation (EU) No 575/2013 it shall calculate them in***



***ARTICLE 050C: TROUVÉ***

***Phrase : Reporting of information***



***Extrait :***

***ere a CCP has more than one default fund, it shall carry out the calculation laid down in Article 50a(2) for each default fund separately.***

***Article 50cReporting of information***

***1. For the purposes of Article 308 of Regulation (EU) No 575/2013, a CCP shall report the following information to those of its clearing members which are institutions and to their competent authorities:***



&#x20;                               ***(a) the hypothetical capital (KCCP);***

&#x20;                               ***(b) the sum of pre-funded contributions (DFCM);***

&#x20;                               ***(c) the amount of its pre-funded financial reso***



***ARTICLE 050D: TROUVÉ***

***Phrase : Calculation of specific items to be reported by the CCP***



***Extrait :***

***the implementing technical standards referred to in the first subparagraph in accordance with Article 15 of Regulation (EU) No 1093/2010.***



***Article 50dCalculation of specific items to be reported by the CCPFor the purposes of Article 50c, the following shall apply:***



&#x20;                               ***(a) where the rules of a CCP provide that it use part or all of its financial resources in parallel to the pre-funded contributions of its clearing members in a manner that makes those resources equivalent to pre-funded contributions of a clearing member in terms of how they absorb th***



***====================================================================================================***

***FIN***

***====================================================================================================***











***Parfait. Le Test 07e confirme clairement que 050A–050D sont bien conservés dans le JSON, mais comme contenu imbriqué de l’article 520, pas comme objets JSON autonomes.***



***On peut donc établir ceci :***



***FORMEX***

***790 balises <ARTICLE>***

&#x20;   ***↓***

***certaines = articles autonomes***

***certaines = articles imbriqués/cités***

***certaines = structures supprimées historiquement***



***Dans notre cas, 050A, 050B, 050C, 050D sont bien présents textuellement dans Article 520. Il n’y a donc pas de perte de texte, mais une perte de granularité structurelle : leurs frontières propres ne sont pas conservées dans le JSON.***



***C’est une distinction importante pour la suite de l’audit :***



***1. perte de contenu      → texte disparu***

***2. perte de structure    → texte présent mais structure aplatie***

***3. exclusion légitime    → bloc FORMEX marqué supprimé***



***À ce stade, les 4 articles 050A–050D sont dans la catégorie 2.***



***La prochaine vérification logique est maintenant de sécuriser la catégorie 3 : prouver que les 17 autres articles sont réellement encadrés par les paires exactes CLG.MDFO ACTION="DELETED" / CLG.MDFC, et pas seulement proches d’un marqueur DELETED.***



***Je garde cette conclusion dans les remarques à enregistrer en bloc à ta demande.***









***==================================================================================================================>***





***La prochaine vérification doit corriger la faiblesse du Test 07c. Jusqu’ici, nous avons seulement cherché un ACTION="DELETED" à proximité des articles. Or le Test 07d a montré que cette méthode peut produire des faux positifs : des articles valides comme 049, 050, 051 et 052 ont eux aussi un marqueur DELETED quelque part près d’un ancêtre, tout en restant correctement présents dans le JSON.***



***Il faut maintenant reproduire beaucoup plus fidèlement la sémantique FORMEX :***



***<?CLG.MDFO***

&#x20;   ***ID="O..."***

&#x20;   ***IDREF="C..."***

&#x20;   ***ACTION="DELETED"***

***?>***

&#x20;       ***↓***

&#x20;  ***contenu supprimé***

&#x20;       ***↓***

***<?CLG.MDFC***

&#x20;   ***ID="C..."***

&#x20;   ***IDREF="O..."***

***?>***



***Autrement dit, nous devons vérifier si chacun des 17 articles se trouve réellement entre une ouverture CLG.MDFO ACTION="DELETED" et sa fermeture CLG.MDFC correspondante, éventuellement à un niveau parent.***



***Test 07f — appariement exact des blocs supprimés***



***Crée :***



***tests\_manual\\test\_07f\_exact\_deleted\_blocks.py***





***Puis :***



***python tests\_manual\\test\_07f\_exact\_deleted\_blocks.py***



***Le résultat idéal serait :***



***Articles absents réellement dans un bloc DELETED : 17***

***Articles absents NON expliqués par un bloc DELETED : 0***

***Articles témoins présents mais détectés comme DELETED : 0***



***Si nous obtenons cela, nous aurons une démonstration beaucoup plus solide de ce que fait EKB\_rpc :***



***790 balises ARTICLE dans le FORMEX***

&#x20;       ***│***

&#x20;       ***├── 17 appartenant à des blocs***

&#x20;       ***│      ACTION="DELETED"***

&#x20;       ***│      → exclusion légitime***

&#x20;       ***│***

&#x20;       ***├── 4 articles imbriqués 050A-D***

&#x20;       ***│      → texte conservé dans Article 520***

&#x20;       ***│      → structure aplatie***

&#x20;       ***│***

&#x20;       ***└── 769 articles autonomes actifs***

&#x20;              ***→ 769 objets JSON article***



***Et avec le préambule ajouté par notre version adaptée :***



***769 articles***

***+ 1 preamble***

***──────────────***

***770 objets JSON***



***Ce serait une étape importante : nous saurions alors que, sur le périmètre des articles, le chiffre de 769 n’est probablement pas dû à une perte arbitraire du parser. Ensuite, nous pourrons passer à un sujet beaucoup plus critique pour ton objectif : tables TBL, formules/images INCL.ELEMENT, préambule et annexes, afin de mesurer ce qui est réellement aplati ou perdu lors du passage FORMEX → JSON.***















***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_07f\_exact\_deleted\_blocks.py***

***====================================================================================================***

***AUDIT EXACT DES BLOCS ACTION=DELETED***

***====================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***



***# 17 ARTICLES ABSENTS DU JSON***



***====================================================================================================***

***ARTICLE 012***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='012'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O009001M004000***

&#x20; ***Close ID : C009001M004000***

&#x20; ***ACTIVE.DOC : 32019R0876***

&#x20; ***ACTIVE.LOC : AR:1;PT:7***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O009001M004000" IDREF="C009001M004000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R0876" ACTIVE.LOC="AR:1;PT:7" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C009001M004000" IDREF="O009001M004000"***



***====================================================================================================***

***ARTICLE 015***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='015'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O010001M018000***

&#x20; ***Close ID : C010001M018000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:7***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C010001M018000" IDREF="O010001M018000"***



***====================================================================================================***

***ARTICLE 016***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='016'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O010001M018000***

&#x20; ***Close ID : C010001M018000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:7***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C010001M018000" IDREF="O010001M018000"***



***====================================================================================================***

***ARTICLE 017***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='017'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O010001M018000***

&#x20; ***Close ID : C010001M018000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:7***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O010001M018000" IDREF="C010001M018000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:7" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C010001M018000" IDREF="O010001M018000"***



***====================================================================================================***

***ARTICLE 095***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='095'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O021001M001000***

&#x20; ***Close ID : C021001M001000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:14***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C021001M001000" IDREF="O021001M001000"***



***====================================================================================================***

***ARTICLE 096***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='096'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O021001M001000***

&#x20; ***Close ID : C021001M001000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:14***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C021001M001000" IDREF="O021001M001000"***



***====================================================================================================***

***ARTICLE 097***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='097'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O021001M001000***

&#x20; ***Close ID : C021001M001000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:14***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C021001M001000" IDREF="O021001M001000"***



***====================================================================================================***

***ARTICLE 098***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='098'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O021001M001000***

&#x20; ***Close ID : C021001M001000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:14***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O021001M001000" IDREF="C021001M001000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:14" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C021001M001000" IDREF="O021001M001000"***



***====================================================================================================***

***ARTICLE 155***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='155'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M173000***

&#x20; ***Close ID : C018001M173000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:80***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M173000" IDREF="C018001M173000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:80" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M173000" IDREF="O018001M173000"***



***====================================================================================================***

***ARTICLE 167***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='167'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M213000***

&#x20; ***Close ID : C018001M213000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:93***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M213000" IDREF="C018001M213000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:93" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M213000" IDREF="O018001M213000"***



***====================================================================================================***

***ARTICLE 202***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='202'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M280000***

&#x20; ***Close ID : C018001M280000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:116***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M280000" IDREF="C018001M280000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:116" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M280000" IDREF="O018001M280000"***



***====================================================================================================***

***ARTICLE 217***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='217'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M294000***

&#x20; ***Close ID : C018001M294000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:124***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M294000" IDREF="C018001M294000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:124" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M294000" IDREF="O018001M294000"***



***====================================================================================================***

***ARTICLE 225***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='225'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M306000***

&#x20; ***Close ID : C018001M306000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:131***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M306000" IDREF="C018001M306000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:131" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M306000" IDREF="O018001M306000"***



***====================================================================================================***

***ARTICLE 388***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='388'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O010001M039000***

&#x20; ***Close ID : C010001M039000***

&#x20; ***ACTIVE.DOC : 32019R2033***

&#x20; ***ACTIVE.LOC : AR:62;PT:24***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O010001M039000" IDREF="C010001M039000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2033" ACTIVE.LOC="AR:62;PT:24" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C010001M039000" IDREF="O010001M039000"***



***====================================================================================================***

***ARTICLE 430B***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='430B'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O018001M468000***

&#x20; ***Close ID : C018001M468000***

&#x20; ***ACTIVE.DOC : 32024R1623***

&#x20; ***ACTIVE.LOC : AR:1;PT:216***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O018001M468000" IDREF="C018001M468000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32024R1623" ACTIVE.LOC="AR:1;PT:216" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C018001M468000" IDREF="O018001M468000"***



***====================================================================================================***

***ARTICLE 467***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='467'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O008001M004000***

&#x20; ***Close ID : C008001M004000***

&#x20; ***ACTIVE.DOC : 32020R0873***

&#x20; ***ACTIVE.LOC : AR:1;PT:5***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O008001M004000" IDREF="C008001M004000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32020R0873" ACTIVE.LOC="AR:1;PT:5" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C008001M004000" IDREF="O008001M004000"***



***====================================================================================================***

***ARTICLE 496***

***====================================================================================================***

***Bloc DELETED exact trouvé : True***

***Nombre de blocs DELETED englobants : 1***



***Bloc supprimé #1***

&#x20; ***Niveau ancêtre : 0***

&#x20; ***Nœud englobé : <ARTICLE IDENTIFIER='496'>***

&#x20; ***Parent : <DIVISION>***

&#x20; ***Open ID : O013001M015000***

&#x20; ***Close ID : C013001M015000***

&#x20; ***ACTIVE.DOC : 32019R2160***

&#x20; ***ACTIVE.LOC : AR:1;PT:6***

&#x20; ***LEVEL : STRUCTURE***

&#x20; ***COMMAND : EXPLICIT***



&#x20; ***Ouverture : PI CLG.MDFO ID="O013001M015000" IDREF="C013001M015000" ACTION="DELETED" LEVEL="STRUCTURE" COMMAND="EXPLICIT" ACTIVE.DOC="32019R2160" ACTIVE.LOC="AR:1;PT:6" MOD.LEVEL="1"***

&#x20; ***Fermeture : PI CLG.MDFC ID="C013001M015000" IDREF="O013001M015000"***





***# ARTICLES TEMOINS PRESENTS DANS LE JSON***



***====================================================================================================***

***ARTICLE 049***

***====================================================================================================***

***Bloc DELETED exact trouvé : False***

***Nombre de blocs DELETED englobants : 0***



***====================================================================================================***

***ARTICLE 050***

***====================================================================================================***

***Bloc DELETED exact trouvé : False***

***Nombre de blocs DELETED englobants : 0***



***====================================================================================================***

***ARTICLE 051***

***====================================================================================================***

***Bloc DELETED exact trouvé : False***

***Nombre de blocs DELETED englobants : 0***



***====================================================================================================***

***ARTICLE 052***

***====================================================================================================***

***Bloc DELETED exact trouvé : False***

***Nombre de blocs DELETED englobants : 0***



***====================================================================================================***

***ARTICLE 520***

***====================================================================================================***

***Bloc DELETED exact trouvé : False***

***Nombre de blocs DELETED englobants : 0***



***====================================================================================================***

***RESUME***

***====================================================================================================***



***Articles absents réellement dans un bloc DELETED : 17***

***\['012', '015', '016', '017', '095', '096', '097', '098', '155', '167', '202', '217', '225', '388', '430B', '467', '496']***



***Articles absents NON expliqués par un bloc DELETED : 0***

***\[]***



***Articles témoins présents mais détectés comme DELETED : 0***

***\[]***



***====================================================================================================***

***RESULTAT : les 17 exclusions sont expliquées exactement par les blocs FORMEX ACTION=DELETED.***

***====================================================================================================***



***===========================================================================================================================================================***





***Parfait. Le Test 07f ferme proprement l’audit des articles. Les 17 articles absents sont tous exactement encadrés par des blocs FORMEX CLG.MDFO ACTION="DELETED" / CLG.MDFC, et aucun des articles témoins présents dans le JSON n’est faussement classé comme supprimé.***



***On peut donc désormais écrire avec confiance, dans les remarques futures, que pour ce CRR consolidé :***



***790 balises <ARTICLE> dans le FORMEX***

&#x20;       ***│***

&#x20;       ***├── 17 dans des blocs ACTION="DELETED"***

&#x20;       ***│      → exclusion légitime***

&#x20;       ***│***

&#x20;       ***├── 4 articles 050A–050D imbriqués dans Article 520***

&#x20;       ***│      → texte conservé, structure aplatie***

&#x20;       ***│***

&#x20;       ***└── 769 articles autonomes actifs***

&#x20;              ***→ 769 objets JSON article***



***Donc, sur le périmètre des articles, on n’a pas identifié de perte de contenu actif. C’est un résultat plutôt rassurant pour xml\_parser.py.***



***La prochaine zone de risque est beaucoup plus importante pour ton objectif d’exhaustivité : les tableaux FORMEX TBL. Nous savons qu’il y en a 79 dans le XML, mais nous ne savons pas encore si EKB\_rpc conserve seulement leur texte, s’il conserve les cellules, ni ce qu’il fait des fusions de cellules.***



***On va commencer par inventorier précisément les tableaux FORMEX avant de comparer au JSON.***



***Test 08a — structure réelle des tableaux FORMEX***



***Crée :***



***tests\_manual\\test\_08a\_formex\_tables.py***



***Puis lance :***



***python tests\_manual\\test\_08a\_formex\_tables.py***



***Ce test ne touche absolument pas au parser. Il nous dira d’abord comment EUR-Lex/Formex encode réellement les 79 tableaux : quelles balises représentent les lignes et cellules, quels attributs sont utilisés, et surtout si les fusions apparaissent sous forme de COLSPAN, ROWSPAN ou d’une autre convention.***



***Ensuite, le Test 08b prendra quelques tableaux concrets et comparera leur structure XML à ce qui est réellement retrouvé dans le JSON. C’est là qu’on pourra qualifier précisément la perte : texte conservé, structure de tableau perdue, cellules fusionnées perdues, ou contenu lui-même perdu.***



***Je conserve le Test 07f et toutes ses preuves détaillées pour la mise à jour groupée des remarques.***





***======================================================================================================================================================================>***











***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_08a\_formex\_tables.py***

***====================================================================================================***

***AUDIT DES TABLEAUX FORMEX***

***====================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***

***Nombre total de <TBL> : 79***



***----------------------------------------------------------------------------------------------------***

***BALISES UTILISEES DANS LES TABLEAUX***

***----------------------------------------------------------------------------------------------------***

***CELL                               6321***

***ROW                                1902***

***IE                                 1878***

***FT                                  334***

***P                                    92***

***TBL                                  79***

***CORPUS                               79***

***TITLE                                67***

***TI                                   67***

***HT                                   55***

***EXPR                                 25***

***ITEM                                 20***

***NP                                   20***

***NO.P                                 20***

***TXT                                  20***

***IND                                  14***

***OP.MATH                              13***

***FORMULA                               6***

***LIST                                  6***

***OP.CMP                                5***

***FRACTION                              5***

***DIVIDEND                              5***

***DIVISOR                               5***

***STI                                   3***



***----------------------------------------------------------------------------------------------------***

***ATTRIBUTS UTILISES DANS LES TABLEAUX***

***----------------------------------------------------------------------------------------------------***

***COL                                6321***

***TYPE                                749***

***COLS                                 79***

***NO.SEQ                               79***

***ROWSPAN                              62***

***COLSPAN                              34***

***ACCV                                  7***



***----------------------------------------------------------------------------------------------------***

***TABLEAUX PAR ARTICLE***

***----------------------------------------------------------------------------------------------------***

***Article 114            1 tableau(x)***

***Article 115            2 tableau(x)***

***Article 116            1 tableau(x)***

***Article 117            1 tableau(x)***

***Article 120            2 tableau(x)***

***Article 121            1 tableau(x)***

***Article 122            1 tableau(x)***

***Article 122A           1 tableau(x)***

***Article 125            1 tableau(x)***

***Article 126            1 tableau(x)***

***Article 129            1 tableau(x)***

***Article 131            1 tableau(x)***

***Article 137            1 tableau(x)***

***Article 153            1 tableau(x)***

***Article 158            1 tableau(x)***

***Article 161            1 tableau(x)***

***Article 164            1 tableau(x)***

***Article 224            4 tableau(x)***

***Article 230            1 tableau(x)***

***Article 259            2 tableau(x)***

***Article 261            1 tableau(x)***

***Article 263            2 tableau(x)***

***Article 264            2 tableau(x)***

***Article 278            2 tableau(x)***

***Article 279A           3 tableau(x)***

***Article 280            1 tableau(x)***

***Article 280A           1 tableau(x)***

***Article 280C           2 tableau(x)***

***Article 281            1 tableau(x)***

***Article 325AE          1 tableau(x)***

***Article 325AH          1 tableau(x)***

***Article 325AJ          1 tableau(x)***

***Article 325AK          1 tableau(x)***

***Article 325AM          1 tableau(x)***

***Article 325AP          1 tableau(x)***

***Article 325AS          1 tableau(x)***

***Article 325AT          1 tableau(x)***

***Article 325AX          2 tableau(x)***

***Article 325BC          1 tableau(x)***

***Article 325BD          2 tableau(x)***

***Article 325BF          1 tableau(x)***

***Article 325K           1 tableau(x)***

***Article 325Y           1 tableau(x)***

***Article 336            1 tableau(x)***

***Article 339            1 tableau(x)***

***Article 340            1 tableau(x)***

***Article 345            1 tableau(x)***

***Article 359            1 tableau(x)***

***Article 361            1 tableau(x)***

***Article 366            1 tableau(x)***

***Article 378            1 tableau(x)***

***Article 379            1 tableau(x)***

***Article 383K           1 tableau(x)***

***Article 383L           1 tableau(x)***

***Article 383P           1 tableau(x)***

***Article 383R           1 tableau(x)***

***Article 383S           1 tableau(x)***

***Article 383U           1 tableau(x)***

***Article 383V           1 tableau(x)***

***Article 383X           1 tableau(x)***

***Article 384            2 tableau(x)***

***Article 397            1 tableau(x)***

***Article None           2 tableau(x)***



***----------------------------------------------------------------------------------------------------***

***DETAIL DES 10 PREMIERS TABLEAUX***

***----------------------------------------------------------------------------------------------------***



***====================================================================================================***

***TABLEAU #1***

***Article parent : 114***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0001'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 69***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight0 %20 %50 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0001'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight0 %20 %50 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 0 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #2***

***Article parent : 115***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0002'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 70***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight20 %50 %50 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0002'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight20 %50 %50 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #3***

***Article parent : 115***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0003'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 71***



***Début du contenu :***

***Table 2Credit quality step123456Risk weight20 %50 %100 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0003'}***

&#x20;   ***texte : Table 2Credit quality step123456Risk weight20 %50 %100 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #4***

***Article parent : 116***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0004'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 111***



***Début du contenu :***

***Table 2Credit quality step to which central government is assigned123456Risk weight20 %50 %100 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0004'}***

&#x20;   ***texte : Table 2Credit quality step to which central government is assigned123456Risk weight20 %50 %100 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Credit quality step to which central government is assigned***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #5***

***Article parent : 117***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0005'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 70***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight20 %30 %50 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0005'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight20 %30 %50 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 30 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #6***

***Article parent : 120***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0006'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 70***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight20 %30 %50 %100 %100 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0006'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight20 %30 %50 %100 %100 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 30 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #7***

***Article parent : 120***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0007'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 68***



***Début du contenu :***

***Table 2Credit quality step123456Risk weight20 %20 %20 %50 %50 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0007'}***

&#x20;   ***texte : Table 2Credit quality step123456Risk weight20 %20 %20 %50 %50 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #8***

***Article parent : 121***

***Attributs TBL : {'COLS': '4', 'NO.SEQ': '0008'}***



***Balises internes :***

&#x20; ***CELL                          12***

&#x20; ***ROW                            3***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 123***



***Début du contenu :***

***Table 1Credit risk assessmentGrade AGrade BGrade CRisk weight for short-term exposures20 %50 %150 %Risk weight40 %75 %150 %***



***Éléments avec attributs : 14***



&#x20; ***TBL {'COLS': '4', 'NO.SEQ': '0008'}***

&#x20;   ***texte : Table 1Credit risk assessmentGrade AGrade BGrade CRisk weight for short-term exposures20 %50 %150 %Risk weight40 %75 %150 %***



&#x20; ***ROW {'TYPE': 'HEADER'}***

&#x20;   ***texte : Credit risk assessmentGrade AGrade BGrade C***



&#x20; ***CELL {'COL': '1', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Credit risk assessment***



&#x20; ***CELL {'COL': '2', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Grade A***



&#x20; ***CELL {'COL': '3', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Grade B***



&#x20; ***CELL {'COL': '4', 'TYPE': 'HEADER'}***

&#x20;   ***texte : Grade C***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight for short-term exposures***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 40 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 75 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #9***

***Article parent : 122***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0009'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 70***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight20 %50 %75 %100 %150 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0009'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight20 %50 %75 %100 %150 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 75 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 150 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***TABLEAU #10***

***Article parent : 122A***

***Attributs TBL : {'COLS': '7', 'NO.SEQ': '0010'}***



***Balises internes :***

&#x20; ***CELL                          14***

&#x20; ***ROW                            2***

&#x20; ***TBL                            1***

&#x20; ***TITLE                          1***

&#x20; ***TI                             1***

&#x20; ***P                              1***

&#x20; ***CORPUS                         1***



***Longueur texte : 70***



***Début du contenu :***

***Table 1Credit quality step123456Risk weight20 %50 %75 %100 %150 %150 %***



***Éléments avec attributs : 15***



&#x20; ***TBL {'COLS': '7', 'NO.SEQ': '0010'}***

&#x20;   ***texte : Table 1Credit quality step123456Risk weight20 %50 %75 %100 %150 %150 %***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Credit quality step***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 1***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 2***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 3***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 4***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 5***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 6***



&#x20; ***CELL {'COL': '1'}***

&#x20;   ***texte : Risk weight***



&#x20; ***CELL {'COL': '2'}***

&#x20;   ***texte : 20 %***



&#x20; ***CELL {'COL': '3'}***

&#x20;   ***texte : 50 %***



&#x20; ***CELL {'COL': '4'}***

&#x20;   ***texte : 75 %***



&#x20; ***CELL {'COL': '5'}***

&#x20;   ***texte : 100 %***



&#x20; ***CELL {'COL': '6'}***

&#x20;   ***texte : 150 %***



&#x20; ***CELL {'COL': '7'}***

&#x20;   ***texte : 150 %***



***====================================================================================================***

***FIN AUDIT TABLEAUX FORMEX***

***====================================================================================================***



***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****





***Oui, le Test 08a met en évidence un point beaucoup plus critique que l’audit des articles : le FORMEX contient une vraie structure tabulaire riche, alors que le JSON EKB\_rpc est avant tout textuel.***



***Sur le CRR consolidé, nous avons exactement 79 tableaux, représentant au total 6 321 cellules et 1 902 lignes. Surtout, le FORMEX encode explicitement les fusions : ROWSPAN apparaît 62 fois et COLSPAN 34 fois. On a donc maintenant la preuve que les tableaux fusionnés ne sont pas une hypothèse ou un cas théorique : ils existent réellement dans ce document.***



***Le FORMEX conserve aussi beaucoup plus que du simple texte dans ces tableaux : on observe notamment FORMULA 6 fois, EXPR 25 fois, OP.MATH 13 fois, ainsi que FRACTION, DIVIDEND et DIVISOR. Il faudra donc distinguer dans les remarques plusieurs niveaux de fidélité : conservation du texte des cellules, conservation des lignes/colonnes, conservation des fusions ROWSPAN/COLSPAN, conservation des formules mathématiques, et rattachement du tableau au bon article.***



***Les premiers tableaux montrent déjà pourquoi l’aplatissement en texte peut être problématique. Par exemple le tableau 1 de l’article 114 devient textuellement :***



***Table 1Credit quality step123456Risk weight0 %20 %50 %100 %100 %150 %***



***Le contenu est là, mais la relation ligne × colonne disparaît potentiellement. Sans connaître la structure originale, on ne sait plus naturellement que :***



***Credit quality step | 1   | 2    | 3    | 4     | 5     | 6***

***Risk weight         | 0 % | 20 % | 50 % | 100 % | 100 % | 150 %***



***Ce sera particulièrement dangereux pour des tableaux beaucoup plus complexes avec ROWSPAN et COLSPAN.***



***Autre découverte : 77 tableaux sont rattachés à un article, mais 2 ont Article None. Il faut impérativement déterminer où ils se trouvent avant de juger le parser : préambule, autre bloc structurel, citation, éventuelle structure assimilable à une annexe, etc.***



***Je garde tout cela en mémoire, avec le niveau de détail demandé.***



***Test 08b — vérifier ce que devient réellement un tableau complexe dans le JSON***



***Nous allons maintenant sélectionner automatiquement trois cas : un tableau avec fusion, un tableau avec formule, et les tableaux hors article. Puis nous comparerons XML et JSON.***



***Crée :***



***tests\_manual\\test\_08b\_tables\_vs\_json.py***



***Exécute :***



***python tests\_manual\\test\_08b\_tables\_vs\_json.py***



***Ce test devrait nous permettre de répondre très précisément à la question essentielle : EKB\_rpc conserve-t-il seulement les mots contenus dans les tableaux, ou conserve-t-il réellement leur structure ?***



***Mon hypothèse actuelle — à confirmer par le test — est que GenericTag va conserver une bonne partie du texte des cellules mais perdre la géométrie du tableau (ROW, CELL, ROWSPAN, COLSPAN) puisque le JSON ne possède pas de modèle dédié table/row/cell. Mais on ne l’inscrit pas encore comme conclusion définitive tant que le Test 08b ne l’a pas démontré.***







***=================>output dans un fichier: set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_08b\_tables\_vs\_json.py > test\_08b\_output.txt 2>\&1***



***Ensuite vérifie rapidement la fin :***



***powershell -Command "Get-Content test\_08b\_output.txt -Tail 50"***









***===========================================================================================================================================***



***Parfait, le Test 08b est maintenant complet, et il confirme plusieurs limites importantes du parser actuel.***



***Pour le tableau fusionné de l’article 161, le FORMEX contient bien une structure riche : 6 ROW, 12 CELL, avec COLSPAN=3, COLSPAN=2 et ROWSPAN=4. Le JSON retrouve les 10/10 contenus textuels que nous avons testés, donc le texte des cellules n’est pas perdu. En revanche, toute la géométrie du tableau disparaît : aucun ROWSPAN, COLSPAN, ROW, CELL ou TBL n’est conservé. Le JSON concatène simplement les valeurs, par exemple ...LGDS-floor)25 %financial collateral0 %receivables10 %.... Donc ici, contenu lexical conservé, structure tabulaire perdue.***



***Le cas des formules de l’article 259 est encore plus critique. Les chaînes textuelles aplaties sont bien présentes dans le JSON, mais les opérateurs et la structure mathématique sont portés par les balises FORMEX elles-mêmes. Par exemple :***



***<OP.CMP TYPE="EQ"/>***

***<OP.MATH TYPE="MINUS"/>***

***<OP.MATH TYPE="PLUS"/>***

***<FRACTION>***

&#x20; ***<DIVIDEND>...</DIVIDEND>***

&#x20; ***<DIVISOR>...</DIVISOR>***

***</FRACTION>***



***Or itertext() ne restitue pas la signification de ces attributs. Résultat : une expression mathématique structurée devient une chaîne du type :***



***RWKIRB AD A · 12.5D KIRBD A · 12.5 · KSSFAKIRB***



***Le signe =, les -, le +, les parenthèses et la structure de fraction peuvent disparaître. Ici, il ne s’agit donc plus seulement d’une perte de mise en forme : il y a perte de sémantique mathématique.***



***Le Test 08b explique aussi les deux tableaux Article None du Test 08a. Ils sont dans les annexes :***



***CONS.ACT***

***└── CONS.DOC***

&#x20;   ***└── CONS.ANNEX***

&#x20;       ***└── CONTENTS***



***Le premier est le tableau 0078, avec 6 lignes et 12 cellules. Le second est énorme : 0079, avec 1 321 lignes et 3 963 cellules, sous CONS.ANNEX > CONTENTS > GR.SEQ. Aucun des deux n’a d’objet JSON article directement associé.***



***Mais attention : cela ne prouve pas encore que leur texte est totalement absent de tout le JSON. Le test actuel montre seulement qu’ils ne sont rattachés à aucun article. Pour conclure proprement sur les annexes, il faut maintenant rechercher leurs contenus distinctifs dans l’ensemble du JSON.***



***Test 08c — les annexes sont-elles réellement absentes du JSON ?***



***Crée :***



***tests\_manual\\test\_08c\_annex\_presence.py***





***Puis :***



***python tests\_manual\\test\_08c\_annex\_presence.py***



***Si toutes les recherches retournent :***



***Nombre de correspondances : 0***



***alors nous aurons une preuve directe que le contenu des annexes n’entre pas dans le JSON actuel.***



***Ce serait une différence majeure par rapport aux tableaux situés dans les articles :***



***Tableau dans ARTICLE***

***→ texte conservé***

***→ structure perdue***





***Tableau dans CONS.ANNEX***

***→ potentiellement absent totalement du JSON***



***Après ce test, on pourra passer à l’inventaire complet de CONS.ANNEX pour savoir combien d’annexes, de tableaux, de paragraphes et d’autres structures sont laissés de côté par xml\_parser.py.***











***==============================================================================***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_08c\_annex\_presence.py***

***====================================================================================================***

***AUDIT PRESENCE DES ANNEXES DANS LE JSON***

***====================================================================================================***

***JSON : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\json\\02013R0575-20260626.json***

***Nombre d'objets JSON : 770***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0078\_HEADER***

***----------------------------------------------------------------------------------------------------***

***Phrase : Bucket***

***Nombre de correspondances : 64***

&#x20; ***index= 131 Article\_number= 111 content\_type= article***

&#x20; ***index= 146 Article\_number= 124 content\_type= article***

&#x20; ***index= 147 Article\_number= 125 content\_type= article***

&#x20; ***index= 148 Article\_number= 126 content\_type= article***

&#x20; ***index= 318 Article\_number= 280A content\_type= article***

&#x20; ***index= 324 Article\_number= 281 content\_type= article***

&#x20; ***index= 372 Article\_number= 325D content\_type= article***

&#x20; ***index= 374 Article\_number= 325F content\_type= article***

&#x20; ***index= 375 Article\_number= 325G content\_type= article***

&#x20; ***index= 376 Article\_number= 325H content\_type= article***

&#x20; ***index= 377 Article\_number= 325I content\_type= article***

&#x20; ***index= 378 Article\_number= 325J content\_type= article***

&#x20; ***index= 380 Article\_number= 325L content\_type= article***

&#x20; ***index= 381 Article\_number= 325M content\_type= article***

&#x20; ***index= 382 Article\_number= 325N content\_type= article***

&#x20; ***index= 383 Article\_number= 325O content\_type= article***

&#x20; ***index= 384 Article\_number= 325P content\_type= article***

&#x20; ***index= 385 Article\_number= 325Q content\_type= article***

&#x20; ***index= 393 Article\_number= 325Y content\_type= article***

&#x20; ***index= 395 Article\_number= 325AA content\_type= article***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0078\_TEXT***

***----------------------------------------------------------------------------------------------------***

***Phrase : Credit derivatives and general guarantees of indebtedness***

***Nombre de correspondances : 0***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0079\_HEADER\_1***

***----------------------------------------------------------------------------------------------------***

***Phrase : This Regulation***

***Nombre de correspondances : 147***

&#x20; ***index= 1 Article\_number= 001 content\_type= article***

&#x20; ***index= 2 Article\_number= 002 content\_type= article***

&#x20; ***index= 3 Article\_number= 003 content\_type= article***

&#x20; ***index= 4 Article\_number= 004 content\_type= article***

&#x20; ***index= 6 Article\_number= 005A content\_type= article***

&#x20; ***index= 7 Article\_number= 006 content\_type= article***

&#x20; ***index= 11 Article\_number= 010 content\_type= article***

&#x20; ***index= 12 Article\_number= 010A content\_type= article***

&#x20; ***index= 13 Article\_number= 011 content\_type= article***

&#x20; ***index= 15 Article\_number= 013 content\_type= article***

&#x20; ***index= 16 Article\_number= 014 content\_type= article***

&#x20; ***index= 17 Article\_number= 018 content\_type= article***

&#x20; ***index= 25 Article\_number= 026 content\_type= article***

&#x20; ***index= 30 Article\_number= 031 content\_type= article***

&#x20; ***index= 33 Article\_number= 034 content\_type= article***

&#x20; ***index= 35 Article\_number= 036 content\_type= article***

&#x20; ***index= 76 Article\_number= 072B content\_type= article***

&#x20; ***index= 79 Article\_number= 072E content\_type= article***

&#x20; ***index= 92 Article\_number= 078 content\_type= article***

&#x20; ***index= 93 Article\_number= 078A content\_type= article***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0079\_HEADER\_2***

***----------------------------------------------------------------------------------------------------***

***Phrase : Directive 2006/48/EC***

***Nombre de correspondances : 9***

&#x20; ***index= 682 Article\_number= 472 content\_type= article***

&#x20; ***index= 683 Article\_number= 473 content\_type= article***

&#x20; ***index= 691 Article\_number= 479 content\_type= article***

&#x20; ***index= 693 Article\_number= 481 content\_type= article***

&#x20; ***index= 695 Article\_number= 483 content\_type= article***

&#x20; ***index= 696 Article\_number= 484 content\_type= article***

&#x20; ***index= 697 Article\_number= 485 content\_type= article***

&#x20; ***index= 698 Article\_number= 486 content\_type= article***

&#x20; ***index= 702 Article\_number= 490 content\_type= article***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0079\_HEADER\_3***

***----------------------------------------------------------------------------------------------------***

***Phrase : Directive 2006/49/EC***

***Nombre de correspondances : 1***

&#x20; ***index= 693 Article\_number= 481 content\_type= article***



***----------------------------------------------------------------------------------------------------***

***ANNEX\_TABLE\_0079\_SAMPLE***

***----------------------------------------------------------------------------------------------------***

***Phrase : Point (1) of Article 4(1)***

***Nombre de correspondances : 1***

&#x20; ***index= 4 Article\_number= 004 content\_type= article***



***====================================================================================================***

***FIN***

***====================================================================================================***





















***===============================================================================================================================================================================================================================***





***Le Test 08c est utile, mais il montre surtout qu’il faut distinguer preuve réelle de présence et simple collision de mots.***



***Pour ANNEX\_TABLE\_0078\_TEXT, la phrase :***



***Credit derivatives and general guarantees of indebtedness***



***donne :***



***Nombre de correspondances : 0***



***C’est un marqueur suffisamment spécifique. Donc, pour ce tableau d’annexe, nous avons déjà un indice très fort que son contenu n’est pas repris dans les 770 objets JSON.***



***En revanche, les autres marqueurs choisis sont trop génériques. Bucket apparaît dans 64 articles, This Regulation dans 147, Directive 2006/48/EC dans 9, etc. Cela ne veut pas dire que l’annexe est présente : ces mêmes expressions apparaissent naturellement ailleurs dans le CRR.***



***Autrement dit :***



***"Bucket" trouvé dans Article 111***

***≠***

***tableau d'annexe 0078 retrouvé***





***"This Regulation" trouvé dans Article 001***

***≠***

***tableau d'annexe 0079 retrouvé***



***Nous devons donc faire un test plus robuste, basé sur des empreintes de plusieurs cellules/lignes consécutives, suffisamment longues pour qu’une collision soit pratiquement impossible.***



***Test 08d — empreinte exacte des annexes dans tout le JSON***



***Le principe sera :***



***CONS.ANNEX / TBL***

&#x20;    ***↓***

***prendre plusieurs cellules consécutives***

&#x20;    ***↓***

***normaliser espaces/casse***

&#x20;    ***↓***

***fabriquer une signature longue***

&#x20;    ***↓***

***chercher cette signature dans TOUS les objets JSON***



***Ainsi, pour le tableau 0079, au lieu de chercher seulement :***





***on cherchera quelque chose conceptuellement proche de :***



***This Regulation***

***Directive 2006/48/EC***

***Directive 2006/49/EC***

***Article 1***

***Article 2***

***Article 3***

***Point (1) of Article 4(1)***

***Article 4 (1)***



***Si cette séquence complète n’existe nulle part dans le JSON, la conclusion sera beaucoup plus solide.***



***Crée :***



***tests\_manual\\test\_08d\_annex\_fingerprints.py***





***Puis lance :***



***python tests\_manual\\test\_08d\_annex\_fingerprints.py***



***La partie la plus importante sera la fin. Si nous obtenons, par exemple :***



***TYPES DE CONTENU JSON***

***article                       769***

***preamble                        1***



***et :***



***Nombre total d'empreintes testées : 6***

***Empreintes retrouvées dans le JSON : 0***

***Empreintes absentes du JSON : 6***



***alors la conclusion sera pratiquement définitive :***



***CONS.ANNEX présent dans FORMEX***

&#x20;            ***│***

&#x20;            ***├── tableau 0078***

&#x20;            ***├── tableau 0079***

&#x20;            ***└── contenu d'annexe***

&#x20;                    ***↓***

&#x20;             ***NON intégré au JSON***



***Et ce serait nettement plus grave que le cas des tableaux à l’intérieur des articles.***



***Pour les tableaux internes aux articles, nous avons actuellement :***



***FORMEX TBL***

&#x20;   ***↓***

***texte des cellules conservé***

&#x20;   ***↓***

***ROW/CELL/COLSPAN/ROWSPAN perdus***

&#x20;   ***↓***

***JSON textuel***



***Pour les annexes, nous sommes en train de vérifier si le comportement est plutôt :***



***CONS.ANNEX***

&#x20;   ***↓***

***non parcouru par RegDocument***

&#x20;   ***↓***

***aucun objet JSON***

&#x20;   ***↓***

***contenu potentiellement absent entièrement***



***Et cela correspondrait directement à l’architecture que nous avions observée dans RegDocument, qui travaille principalement à partir de ENACTING.TERMS.***



***Je conserve le Test 08c avec sa nuance méthodologique — notamment les faux positifs causés par les mots trop génériques — dans les remarques détaillées à rédiger plus tard.***

















***================================================================================================***

































***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_08d\_annex\_fingerprints.py***

***==============================================================================================================***

***AUDIT ROBUSTE DES ANNEXES FORMEX -> JSON***

***==============================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***

***JSON: C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\json\\02013R0575-20260626.json***



***Nombre d'objets JSON : 770***



***--------------------------------------------------------------------------------------------------------------***

***TYPES DE CONTENU JSON***

***--------------------------------------------------------------------------------------------------------------***

***article                        769***

***preamble                       1***



***--------------------------------------------------------------------------------------------------------------***

***TABLEAUX DANS CONS.ANNEX***

***--------------------------------------------------------------------------------------------------------------***

***Nombre de tableaux : 2***



***--------------------------------------------------------------------------------------------------------------***

***RECHERCHE DES EMPREINTES***

***--------------------------------------------------------------------------------------------------------------***



***==============================================================================================================***

***TABLE : 0078***

***EMPREINTE : 1***

***Lignes : 1 à 5***

***Longueur signature : 2178***

***Trouvée normalisée : False***

***Trouvée compacte    : False***



***Début signature :***

***Bucket Items 1 (a)Credit derivatives and general guarantees of indebtedness, including standby letters of credit serving as financial guarantees for loans and securities, and acceptances, including endorsements with the character of acceptances, as well as any other direct credit substitutes;(b)Sale and repurchase agreements and asset sales with recourse where the credit risk remains with the institution;(c)Securities lent by the institution or securities posted by the institution as collateral, including instances where those arise out of repo-style transactions;(d)Forward asset purchases, forward deposits and partly paid shares and securities, which represent commitments with certain drawdown;(e)Off-balance-sheet items constituting a credit substitute where not explicitly included in any***



***==============================================================================================================***

***TABLE : 0078***

***EMPREINTE : 2***

***Lignes : 2 à 6***

***Longueur signature : 2745***

***Trouvée normalisée : False***

***Trouvée compacte    : False***



***Début signature :***

***1 (a)Credit derivatives and general guarantees of indebtedness, including standby letters of credit serving as financial guarantees for loans and securities, and acceptances, including endorsements with the character of acceptances, as well as any other direct credit substitutes;(b)Sale and repurchase agreements and asset sales with recourse where the credit risk remains with the institution;(c)Securities lent by the institution or securities posted by the institution as collateral, including instances where those arise out of repo-style transactions;(d)Forward asset purchases, forward deposits and partly paid shares and securities, which represent commitments with certain drawdown;(e)Off-balance-sheet items constituting a credit substitute where not explicitly included in any other catego***



***==============================================================================================================***

***TABLE : 0079***

***EMPREINTE : 1***

***Lignes : 1 à 5***

***Longueur signature : 127***

***Trouvée normalisée : False***

***Trouvée compacte    : False***



***Début signature :***

***This Regulation Directive 2006/48/EC Directive 2006/49/EC Article 1 Article 2 Article 3 Point (1) of Article 4(1) Article 4 (1)***



***==============================================================================================================***

***TABLE : 0079***

***EMPREINTE : 2***

***Lignes : 661 à 665***

***Longueur signature : 242***

***Trouvée normalisée : False***

***Trouvée compacte    : False***



***Début signature :***

***Article 229(3) Annex VIII, Part 3, points 63 and 67 Article 230(1) Annex VIII, Part 3, points 68 to 71 Article 230(2) Annex VIII, Part 3, point 72 Article 230(3) Annex VIII, Part 3, points 73 and 74 Article 231(1) Annex VIII, Part 3, point 76***



***==============================================================================================================***

***TABLE : 0079***

***EMPREINTE : 3***

***Lignes : 1317 à 1321***

***Longueur signature : 68***

***Trouvée normalisée : False***

***Trouvée compacte    : False***



***Début signature :***

***Article 520 Article 521 Annex I Annex II Annex II Annex IV Annex III***





***--------------------------------------------------------------------------------------------------------------***

***CORRESPONDANCES PAR OBJET JSON***

***--------------------------------------------------------------------------------------------------------------***



***==============================================================================================================***

***RESUME***

***==============================================================================================================***

***Nombre total d'empreintes testées : 5***

***Empreintes retrouvées dans le JSON : 0***

***Empreintes absentes du JSON : 5***



***CONCLUSION TECHNIQUE : aucune empreinte longue des tableaux CONS.ANNEX n'a été retrouvée dans le JSON.***



***==============================================================================================================***

***FIN***

***==============================================================================================================***

























***Oui. À ce stade, le résultat est suffisamment robuste pour établir une conclusion forte sur les tableaux des annexes.***



***Le JSON contient exactement :***



***769 objets article***

&#x20; ***1 objet preamble***

&#x20; ***0 objet annex***

***------------------***

***770 objets***



***Et les 2 tableaux situés sous CONS.ANNEX ont été testés avec 5 empreintes longues réparties dans leur contenu. Résultat :***



***Empreintes testées     : 5***

***Empreintes retrouvées  : 0***

***Empreintes absentes    : 5***



***Ce n’est plus le problème de faux positifs du Test 08c : ici les signatures font jusqu’à 2 745 caractères, et le test les cherche également après suppression des espaces. Elles sont réellement absentes.***



***On peut donc maintenant distinguer deux comportements du parser :***



***FORMEX***

***│***

***├── ENACTING.TERMS***

***│   └── ARTICLE***

***│       └── TBL***

***│           ↓***

***│       texte conservé***

***│       lignes/cellules/fusions perdues***

***│***

***└── CONS.ANNEX***

&#x20;   ***└── TBL***

&#x20;       ***↓***

&#x20;   ***contenu tabulaire absent du JSON***



***C’est une limite P0 pour ton objectif d’exhaustivité.***



***Et nous avons également résolu une ancienne ambiguïté : nous avions trouvé 0 <ANNEX> en cherchant littéralement la balise ANNEX. En réalité, dans ce FORMEX consolidé, les annexes sont représentées sous CONS.ANNEX. C’est important à documenter précisément.***



***Mais je ne veux pas encore écrire :***



***« toutes les annexes sont absentes »***



***car nous avons prouvé cela pour leurs tableaux, pas encore pour tout éventuel texte non tabulaire de CONS.ANNEX.***



***La prochaine vérification doit donc fermer ce point.***



***Test 08e — inventaire exhaustif de CONS.ANNEX***



***Il va répondre à quatre questions :***



***1. Combien de structures CONS.ANNEX existe-t-il ?***

***2. Que contiennent-elles exactement ?***

***3. Quelle quantité de texte existe hors des tableaux ?***

***4. Ce texte hors tableaux est-il lui aussi absent du JSON ?***



***Crée :***



***tests\_manual\\test\_08e\_annex\_full\_audit.py***





***Exécute :***



***python tests\_manual\\test\_08e\_annex\_full\_audit.py > test\_08e\_output.txt 2>\&1***



***Puis :***



***powershell -Command "Get-Content test\_08e\_output.txt -Tail 100"***



***Si la sortie est raisonnable, tu peux la coller. Sinon, upload simplement test\_08e\_output.txt.***



***Ce que ce test va définitivement trancher***



***Nous pourrons arriver à l’une de ces situations.***



***Cas 1 — CONS.ANNEX ne contient pratiquement que les deux tableaux***



***Alors l’absence déjà démontrée des tableaux signifie que l’essentiel des annexes est perdu.***



***Cas 2 — il existe également beaucoup de texte hors tableaux, et ses empreintes sont absentes du JSON***



***Alors nous pourrons conclure :***



***CONS.ANNEX***

&#x20;   ***↓***

***non traité par xml\_parser***

&#x20;   ***↓***

***tableaux absents***

***texte non tabulaire absent***

***structure absente***

&#x20;   ***↓***

***annexes effectivement exclues du JSON***



***Cas 3 — le texte hors tableau apparaît ailleurs dans le JSON***



***Il faudra identifier pourquoi et sous quelle structure il est récupéré.***



***Ce Test 08e est important parce qu’il va nous permettre de passer d’une conclusion précise mais limitée — « les tableaux des annexes sont absents » — à une conclusion globale ou non sur l’intégralité de CONS.ANNEX.***



***Après cela, je veux auditer séparément les 334 INCL.ELEMENT / fichiers TIF, car pour ton objectif « tout le contenu FORMEX », ce sera probablement l’autre grande zone de perte après les annexes et les formules.***



























***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>python tests\_manual\\test\_08e\_annex\_full\_audit.py > test\_08e\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_08e\_output.txt -Tail 100"***

&#x20; ***- TITLE {}***

&#x20; ***- CONTENTS {}***



***Titres / TI / STI : 4***

&#x20; ***- TITLE : ANNEX III***

&#x20; ***- TI : ANNEX III***

&#x20; ***- TITLE : Items subject to supplementary reporting of liquid assets***

&#x20; ***- TI : Items subject to supplementary reporting of liquid assets***



***Statistiques :***

&#x20; ***TBL          : 0***

&#x20; ***FORMULA      : 0***

&#x20; ***INCL.ELEMENT : 0***

&#x20; ***ARTICLE      : 0***

&#x20; ***DIVISION     : 0***

&#x20; ***P/PARAG/etc. : 7***

&#x20; ***LIST         : 4***



***Longueur texte total : 4423***



***DÃ©but texte total :***

***ANNEX IIIItems subject to supplementary reporting of liquid assets1.Cash.2.Central bank exposures, to the extent that these exposures can be drawn down in times of stress.3.Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, the Bank for International Settlements, the International Monetary Fund, the European Union, the European Financial Stability Facility, the European Stability Mechanism or multilateral development banks and satisfying all of the following conditions:(a)they are assigned a 0 % risk-weight under Chapter 2, Title II of Part Three;(b)they are not an obligation of an institution or investment firm or any of its affiliated entities.4.Transferable securities other than those referred to in point 3 representing claims on or claims guaranteed by sovereigns or central banks issued in domestic currencies by the sovereign or central bank in the currency and country in which the liquidity risk is being taken or issued in foreign currencies, to the extent that holding of such debt matches the liquidity needs of the bank's operations in that third country.5.Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, or multilateral developm***



***Longueur texte hors TBL : 4469***



***DÃ©but texte hors TBL :***

***ANNEX III Items subject to supplementary reporting of liquid assets 1. Cash. 2. Central bank exposures, to the extent that these exposures can be drawn down in times of stress. 3. Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, the Bank for International Settlements, the International Monetary Fund, the European Union, the European Financial Stability Facility, the European Stability Mechanism or multilateral development banks and satisfying all of the following conditions: (a) they are assigned a 0 % risk-weight under Chapter 2, Title II of Part Three; (b) they are not an obligation of an institution or investment firm or any of its affiliated entities. 4. Transferable securities other than those referred to in point 3 representing claims on or claims guaranteed by sovereigns or central banks issued in domestic currencies by the sovereign or central bank in the currency and country in which the liquidity risk is being taken or issued in foreign currencies, to the extent that holding of such debt matches the liquidity needs of the bank's operations in that third country. 5. Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, or multilateral development banks and satisfying all of the following conditions: (a) they are assigned a 20 % risk-weight under Chapter 2, Title II of Part Three; (b) they are not an obligation of an institution or investment firm or any of its affiliated entities. 6. Transferable securities other than those referred to in points 3, 4 and 5 that qualify for a 20 % or better risk weight under Chapter 2, Title II of Part Three or are internally rated as having an equivalent credit quality, and fulfil any***



***--------------------------------------------------------------------------------------------------------------***

***EMPREINTES TEXTE HORS TABLEAUX***

***--------------------------------------------------------------------------------------------------------------***



***Empreinte : DEBUT***

***Longueur : 300***

***Correspondances JSON : 0***



***Signature :***

***ANNEX III Items subject to supplementary reporting of liquid assets 1. Cash. 2. Central bank exposures, to the extent that these exposures can be drawn down in times of stress. 3. Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government***



***Empreinte : MILIEU***

***Longueur : 300***

***Correspondances JSON : 0***



***Signature :***

***ution or investment firm or any of its affiliated entities; (b) they are bonds eligible for the treatment set out in Article 129(4) or (5); (c) they are covered bonds as defined in point (1) of Article 3 of Directive (EU) 2019/2162 other than those referred to in point (b) of this point. 7. Transfer***



***Empreinte : FIN***

***Longueur : 300***

***Correspondances JSON : 0***



***Signature :***

***ing conditions: (a) they are traded in simple repurchase agreements or cash markets characterised by a low level of concentration; (b) they have a proven record as a reliable source of liquidity by either repurchase agreement or sale even during stressed market conditions; (c) they are unencumbered.***



***==============================================================================================================***

***CONS.ANNEX #4***

***==============================================================================================================***

***Attributs : {}***



***Enfants directs :***

&#x20; ***- TITLE {}***

&#x20; ***- CONTENTS {}***



***Titres / TI / STI : 4***

&#x20; ***- TITLE : ANNEX IV***

&#x20; ***- TI : ANNEX IV***

&#x20; ***- TITLE : Correlation table***

&#x20; ***- TI : Correlation table***



***Statistiques :***

&#x20; ***TBL          : 1***

&#x20; ***FORMULA      : 0***

&#x20; ***INCL.ELEMENT : 0***

&#x20; ***ARTICLE      : 0***

&#x20; ***DIVISION     : 0***

&#x20; ***P/PARAG/etc. : 4***

&#x20; ***LIST         : 0***



***Longueur texte total : 41213***



***DÃ©but texte total :***

***ANNEX IVCorrelation tableThis RegulationDirective 2006/48/ECDirective 2006/49/ECArticle 1Article 2Article 3Point (1) of Article 4(1)Article 4 (1)Point (2) of Article 4(1)Article 3(1)bPoint (3) of Article 4(1)Article 3(1)cPoint (4) of Article 4(1)Article 3(1)pPoints (5)-(7) of Article 4(1)Point (8) of Article 4(1)Article 4(18)Points (9)-(12) of Article 4(1)Point (13) of Article 4(1)Article 4(41)Point (14) of Article 4(1)Article 4(42)Point (15) of Article 4(1)Article 4(12)Point (16) of Article 4(1)Article 4(13)Point (17) of Article 4(1)Article 4(3)Point (18) of Article 4(1)Article 4(21)Point (19) of Article 4(1)Point (20) of Article 4(1)Article 4(19)Point (21) of Article 4(1)Point (22) of Article 4(1)Article 4(20)Point (23) of Article 4(1)Point (24) of Article 4(1)Point (25) of Article 4(1)Article 3(1)cPoint (26) of Article 4(1)Article 4(5)Point (27) of Article 4(1)Point (28) of Article 4(1)Article 4(14)Point (29) of Article 4(1)Article 4(16)Point (30) of Article 4(1)Article 4(15)Point (31) of Article 4(1)Article 4(17)Points (32)-(34) of Article 4(1)Point (35) of Article 4(1)Article 4(10)Point (36) of Article 4(1)Point (37) of Article 4(1)Article 4(9)Point (38) of Article 4(1)Article 4(46)Point (39) of Article 4(1)Article 4(45)Point (40) of Article 4(1)Article 4(4)Point (41) of Article 4(1)Article 4(48)Point (42) of Article 4(1)Article 4(2)Point (43) of Article 4(1)Article 4(7)Point (44) of Article 4(1)Article 4(8)Point (45) of Article 4(1)Point (46) of Article 4(1)Article 4(23***



***Longueur texte hors TBL : 26***



***DÃ©but texte hors TBL :***

***ANNEX IV Correlation table***



***Pas assez de texte hors tableaux pour crÃ©er des empreintes robustes.***



***==============================================================================================================***

***RESUME GLOBAL***

***==============================================================================================================***

***CONS.ANNEX : 4***

***Texte total dans CONS.ANNEX : 49263 caractÃ¨res***

***Texte hors tableaux : 5407 caractÃ¨res***

***Texte contenu dans/associÃ© aux tableaux : 43856 caractÃ¨res environ***



***==============================================================================================================***

***FIN***

***==============================================================================================================***















***Oui. Le Test 08e nous permet maintenant de franchir un cap important : l’omission des annexes n’est pas limitée aux tableaux.***



***Le FORMEX contient exactement 4 branches CONS.ANNEX. L’Annexe I est essentiellement tabulaire, l’Annexe II est textuelle et organisée en listes, l’Annexe III est elle aussi textuelle/listée, et l’Annexe IV est essentiellement un immense tableau de corrélation.***



***L’inventaire global des annexes est substantiel : 3975 CELL, 1327 ROW, 1683 IE, 42 ITEM, 18 P, 12 LIST, 7 TITLE, 7 TI, etc. En revanche, on y trouve 0 ARTICLE et 0 DIVISION. C’est important, car un parser centré sur les articles ne peut pas récupérer naturellement cette branche sans traitement spécifique.***



***Ce que nous savons désormais annexe par annexe***



***Annexe I — Classification of off-balance-sheet items***



***Elle contient un tableau FORMEX avec tout le classement par Bucket. Le Test 08d avait déjà montré que ses longues signatures tabulaires sont absentes du JSON.***



***Annexe II — Types of derivatives***



***Elle ne contient aucun tableau. C’est du vrai contenu juridique textuel :***



***ANNEX II***

***Types of derivatives***





***1. Interest-rate contracts:***

***(a) single-currency interest rate swaps;***

***(b) basis-swaps;***

***...***



***Le Test 08e a pris deux empreintes indépendantes de 300 caractères, l’une au début et l’autre à la fin de l’annexe.***



***Résultat :***



***DEBUT → Correspondances JSON : 0***

***FIN   → Correspondances JSON : 0***



***Donc l’absence n’est clairement pas un problème propre aux tableaux.***



***Annexe III — Items subject to supplementary reporting of liquid assets***



***Elle est également non tabulaire et contient plusieurs milliers de caractères de contenu réglementaire.***



***Nous avons testé :***



***DEBUT  → 0 correspondance***

***MILIEU → 0 correspondance***

***FIN    → 0 correspondance***



***Trois zones très éloignées de l’annexe sont donc absentes du JSON.***



***Annexe IV — Correlation table***



***Elle contient le tableau géant de 1 321 lignes / 3 963 cellules. Le Test 08d avait déjà vérifié des signatures au début, au milieu et à la fin : aucune n’était présente dans le JSON.***



***Conclusion sur CONS.ANNEX***



***Nous pouvons maintenant formuler une conclusion beaucoup plus forte :***



***FORMEX***

***│***

***├── ENACTING.TERMS***

***│      ↓***

***│   articles traités***

***│***

***└── CONS.ANNEX***

&#x20;      ***│***

&#x20;      ***├── ANNEX I  — tableau***

&#x20;      ***├── ANNEX II — texte/listes***

&#x20;      ***├── ANNEX III — texte/listes***

&#x20;      ***└── ANNEX IV — grand tableau***

&#x20;              ***↓***

&#x20;         ***contenu substantiel***

&#x20;         ***absent du JSON***



***Donc, sur ce document, EKB\_rpc exclut effectivement la branche CONS.ANNEX de sa représentation JSON.***



***Ce n’est plus seulement :***



***« les tableaux des annexes ne sont pas conservés ».***



***C’est :***



***« les annexes FORMEX ne sont pas intégrées au JSON actuel, y compris leurs contenus textuels non tabulaires. »***



***C’est une anomalie P0 par rapport à ton objectif d’obtenir une représentation exhaustive du règlement.***



***Il faut aussi conserver une nuance dans nos remarques : le Test 08e affiche :***



***Texte total dans CONS.ANNEX : 49263***

***Texte hors tableaux          : 5407***

***Texte associé aux tableaux   : 43856 environ***



***Le mot « environ » est essentiel. Les deux longueurs ne sont pas calculées exactement par la même méthode de concaténation des nœuds texte. On le voit notamment avec l’Annexe II :***



***texte total     : 832***

***texte hors TBL  : 863***



***et l’Annexe III :***



***texte total     : 4423***

***texte hors TBL  : 4469***



***Ce n’est pas une anomalie du FORMEX : c’est notre méthode de mesure qui introduit quelques espaces supplémentaires. Nous ne devons donc jamais présenter 43 856 comme un nombre exact de caractères perdus dans les tableaux.***



***Je garde cette nuance explicitement dans les remarques.***



***Prochaine vérification : les 334 INCL.ELEMENT et les images TIF***





***MON message***



***"INCL.ELEMENT et les images TIF sont exclus volentairement de EKB\_rpc. donc passons cette étape mais mentionne cela dans les remarques"***







***C’est enregistré. Nous abandonnons volontairement l’audit INCL.ELEMENT / TIF.***



***Dans les remarques, je préciserai bien que :***



***leur absence du JSON est intentionnelle ;***

***ce n’est donc pas un bug ni une perte accidentelle du parser ;***

***c’est une exclusion fonctionnelle assumée du périmètre EKB\_rpc ;***

***en revanche, si l’on parle d’« exhaustivité FORMEX absolue », il faudra toujours rappeler que les ressources graphiques/TIF sont explicitement hors scope.***



***La distinction sera importante :***



***Contenu absent du JSON***

***│***

***├── omission involontaire***

***│   → anomalie / limite à investiguer***

***│***

***└── exclusion volontaire***

&#x20;   ***→ décision fonctionnelle connue***



***Pour INCL.ELEMENT / TIF, nous sommes donc clairement dans le second cas.***



***La prochaine vérification la plus utile est maintenant le préambule / les considérants, parce que nous avons déjà une particularité importante : notre version adaptée crée un objet preamble, alors que le parser EKB\_rpc d’origine semblait principalement centré sur ENACTING.TERMS.***



***Il faut donc vérifier précisément :***



***combien de structures de préambule existent dans le FORMEX ;***

***combien de considérants sont présents ;***

***si leur texte est intégralement conservé dans l’unique objet JSON preamble ;***

***si les numéros de considérants et leur ordre sont préservés ;***

***si du contenu du préambule est perdu ou aplati.***



***On peut passer directement au Test 09 — audit exhaustif FORMEX → JSON du préambule.***







































***=====================================================================================================================================================================================================***



***On passe au préambule / considérants, sans toucher au code métier.***



***Nous savons déjà deux choses importantes :***



***FORMEX : 3 balises <PREAMBLE>***

***JSON   : 1 objet content\_type="preamble"***



***Mais ce rapprochement est encore insuffisant. Les trois balises XML peuvent être trois morceaux structurels d’un même préambule, et non trois préambules juridiques distincts.***



***Le but du prochain test est donc de répondre précisément à ceci :***



***FORMEX***

&#x20; ***PREAMBLE #1***

&#x20; ***PREAMBLE #2***

&#x20; ***PREAMBLE #3***

&#x20;      ***│***

&#x20;      ***├─ titres ?***

&#x20;      ***├─ considérants ?***

&#x20;      ***├─ citations ?***

&#x20;      ***├─ signatures ?***

&#x20;      ***└─ autre contenu ?***

&#x20;             ***↓***

&#x20;       ***objet JSON preamble***

&#x20;             ***↓***

&#x20;       ***contenu réellement conservé ?***

***Test 09a — structure et fidélité du préambule***



***Crée :***



***tests\_manual\\test\_09a\_preamble\_audit.py***



***Exécute-le ainsi pour éviter une sortie CMD tronquée :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09a\_preamble\_audit.py > test\_09a\_output.txt 2>\&1***



***Puis :***



***powershell -Command "Get-Content test\_09a\_output.txt -Tail 120"***



***Si le fichier est volumineux, upload directement :***



***test\_09a\_output.txt***

***Ce que nous chercherons dans le résultat***



***Un résultat satisfaisant serait quelque chose comme :***



***PREAMBLE XML : 3***

***Objets JSON preamble : 1***





***PREAMBLE #1***

***empreintes début/milieu/fin → trouvées***





***PREAMBLE #2***

***empreintes début/milieu/fin → trouvées***





***PREAMBLE #3***

***empreintes début/milieu/fin → trouvées***





***Éléments numérotés retrouvés : X/X***



***Dans ce cas, les trois structures FORMEX seraient simplement agrégées correctement dans un seul objet JSON preamble.***



***À l’inverse, si une des trois balises ou plusieurs considérants donnent False, nous aurons une nouvelle omission à expliquer.***



***Et je maintiens bien la distinction pour les remarques : INCL.ELEMENT/TIF ne sera pas compté comme défaut, puisqu’il est volontairement hors périmètre EKB\_rpc.***















***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09a\_preamble\_audit.py > test\_09a\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_09a\_output.txt -Tail 120"***

***==============================================================================================================***

***AUDIT FORMEX -> JSON DU PREAMBULE***

***==============================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***

***JSON: C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\json\\02013R0575-20260626.json***



***Nombre d'objets JSON total : 770***

***Nombre d'objets JSON preamble : 1***



***Nombre de balises <PREAMBLE> XML : 1***



***--------------------------------------------------------------------------------------------------------------***

***BALISES DANS LES PREAMBLES***

***--------------------------------------------------------------------------------------------------------------***

***PREAMBLE                            1***

***PREAMBLE.INIT                       1***

***PREAMBLE.FINAL                      1***



***--------------------------------------------------------------------------------------------------------------***

***ATTRIBUTS DANS LES PREAMBLES***

***--------------------------------------------------------------------------------------------------------------***



***==============================================================================================================***

***PREAMBLE XML #1***

***==============================================================================================================***

***ChaÃ®ne d'ancÃªtres : CONS.ACT > CONS.DOC***

***Attributs : {}***

***Longueur texte : 0***



***Enfants directs :***

&#x20; ***- PREAMBLE.INIT {} :***

&#x20; ***- PREAMBLE.FINAL {} :***



***DÃ©but du texte :***





***==============================================================================================================***

***OBJET JSON PREAMBLE***

***==============================================================================================================***

***Metadata :***

&#x20; ***id = CL2013R0575EN0210010.0001.xml > 575/2013 > 32013R0575 > 176 > preamble > Preamble / Recitals > PREAMBLE:CL2013R0575EN0210010.0001.xml***

&#x20; ***Article\_number = PREAMBLE:CL2013R0575EN0210010.0001.xml***

&#x20; ***Article\_Title = Preamble / Recitals***

&#x20; ***content\_type = preamble***

&#x20; ***no.oj = 176***

&#x20; ***celex = 32013R0575***

&#x20; ***document = Regulation (EU) No 575/2013 of the European Parliament and of the Council***

***of 26 June 2013***

***on prudential requirements for credit institutions and amending Regulation (EU) No 648/2012***

***(Text with EEA relevance)***



&#x20; ***source = CL2013R0575EN0210010.0001.xml***



***Longueur texte JSON : 0***



***DÃ©but texte JSON :***





***==============================================================================================================***

***COMPARAISON XML -> JSON***

***==============================================================================================================***



***--------------------------------------------------------------------------------------------------------------***

***PREAMBLE XML #1***

***--------------------------------------------------------------------------------------------------------------***

***Aucun texte XML.***



***==============================================================================================================***

***AUDIT DES CONSIDERANTS***

***==============================================================================================================***



***NÅ“uds contenant NO.P : 0***

***NÅ“uds numÃ©rotÃ©s exploitables : 0***



***20 premiers Ã©lÃ©ments numÃ©rotÃ©s :***



***--------------------------------------------------------------------------------------------------------------***

***PRESENCE DES ELEMENTS NUMEROTES DANS JSON***

***--------------------------------------------------------------------------------------------------------------***

***Ã‰lÃ©ments numÃ©rotÃ©s retrouvÃ©s : 0 / 0***

***Ã‰lÃ©ments numÃ©rotÃ©s absents : 0***



***==============================================================================================================***

***RESUME***

***==============================================================================================================***

***PREAMBLE XML : 1***

***Objets JSON preamble : 1***

***Longueurs XML : \[0]***

***Longueur JSON preamble : 0***

***Ã‰lÃ©ments numÃ©rotÃ©s XML : 0***

***Ã‰lÃ©ments numÃ©rotÃ©s retrouvÃ©s : 0***

***Ã‰lÃ©ments numÃ©rotÃ©s absents : 0***



***==============================================================================================================***

***FIN***

***==============================================================================================================***























***Le Test 09a est très clair, et il corrige une erreur de comptage antérieure.***



***Dans le XML exact, il existe 1 seule balise <PREAMBLE>, sous CONS.ACT > CONS.DOC. Elle contient uniquement <PREAMBLE.INIT> et <PREAMBLE.FINAL>, tous deux vides. Il n’y a aucun texte, aucun NO.P, aucun considérant numéroté et aucun contenu exploitable dans cette branche.***



***Le JSON adapté contient bien un objet content\_type="preamble", mais son text vaut lui aussi 0 caractère. Donc, sur ce fichier, il n’y a pas de perte de texte entre <PREAMBLE> et le JSON, simplement parce que le <PREAMBLE> XML est vide.***



***Il faut aussi corriger notre ancienne formulation « 3 balises <PREAMBLE> ». Le comptage précédent a très probablement assimilé :***



***PREAMBLE***

***PREAMBLE.INIT***

***PREAMBLE.FINAL***



***à trois occurrences de « preamble ». Avec lxml et une requête exacte //PREAMBLE, nous savons maintenant qu’il n’y en a qu’une.***



***Autre nuance importante : l’objet JSON preamble que nous voyons ici est synthétique dans notre version adaptée. Il contient des métadonnées utiles — CELEX, OJ, titre, source — mais aucun texte. Il faudra donc éviter d’attribuer ce comportement au parser original tant que nous n’avons pas vérifié son code exact.***



***La vraie question devient maintenant :***



***Les considérants sont-ils absents du package FORMEX consolidé, ou sont-ils stockés ailleurs que dans <PREAMBLE> ?***



***On doit vérifier ça avant de conclure.***



***Test 09b — rechercher les considérants partout dans le XML***



***Crée :***



***tests\_manual\\test\_09b\_recitals\_global\_search.py***



***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09b\_recitals\_global\_search.py > test\_09b\_output.txt 2>\&1***



***puis :***



***powershell -Command "Get-Content test\_09b\_output.txt -Tail 150"***



***Ce test va nous dire si les considérants existent ailleurs dans le CONS.ACT. Si nous obtenons 0 "whereas", 0 éléments numérotés hors ENACTING.TERMS pertinents et presque aucun texte juridique hors articles/annexes, alors la conclusion sera différente : les considérants ne sont probablement tout simplement pas inclus dans cette manifestation consolidée FORMEX, et EKB\_rpc ne pourra pas les extraire depuis ce fichier précis.***













***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09b\_recitals\_global\_search.py > test\_09b\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_09b\_output.txt -Tail 150"***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > TBL > CORPUS > ROW > CELL > LIST > ITEM > NP***

***Texte : (b)The undrawn amount of retail credit lines for which the terms permit the institution to cancel them to the full extent allowable under consumer protection and related legal acts;***



***#19 Balise= NP NumÃ©ro= '(c)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > TBL > CORPUS > ROW > CELL > LIST > ITEM > NP***

***Texte : (c)Undrawn credit facilities for tender and performance guarantees which may be cancelled unconditionally at any time without prior notice, or that do effectively provide for automatic cancellation due to deterioration in a borrowerâ€™s creditworthiness;***



***#20 Balise= NP NumÃ©ro= '(d)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > TBL > CORPUS > ROW > CELL > LIST > ITEM > NP***

***Texte : (d)Other off-balance-sheet items carrying similar risk, as communicated to EBA.***



***#21 Balise= NP NumÃ©ro= '1.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 1.Interest-rate contracts:(a)single-currency interest rate swaps;(b)basis-swaps;(c)forward rate agreements;(d)interest-rate futures;(e)interest-rate options;(f)other contracts of similar nature.***



***#22 Balise= NP NumÃ©ro= '(a)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (a)single-currency interest rate swaps;***



***#23 Balise= NP NumÃ©ro= '(b)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (b)basis-swaps;***



***#24 Balise= NP NumÃ©ro= '(c)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (c)forward rate agreements;***



***#25 Balise= NP NumÃ©ro= '(d)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (d)interest-rate futures;***



***#26 Balise= NP NumÃ©ro= '(e)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (e)interest-rate options;***



***#27 Balise= NP NumÃ©ro= '(f)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (f)other contracts of similar nature.***



***#28 Balise= NP NumÃ©ro= '2.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 2.Foreign-exchange contracts and contracts concerning gold:(a)cross-currency interest-rate swaps;(b)forward foreign-exchange contracts;(c)currency futures;(d)currency options;(e)other contracts of a similar nature;(f)contracts of a nature similar to (a) to (e) concerning gold.***



***#29 Balise= NP NumÃ©ro= '(a)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (a)cross-currency interest-rate swaps;***



***#30 Balise= NP NumÃ©ro= '(b)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (b)forward foreign-exchange contracts;***



***#31 Balise= NP NumÃ©ro= '(c)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (c)currency futures;***



***#32 Balise= NP NumÃ©ro= '(d)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (d)currency options;***



***#33 Balise= NP NumÃ©ro= '(e)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (e)other contracts of a similar nature;***



***#34 Balise= NP NumÃ©ro= '(f)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (f)contracts of a nature similar to (a) to (e) concerning gold.***



***#35 Balise= NP NumÃ©ro= '3.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 3.Contracts of a nature similar to those in points 1(a) to (e) and 2(a) to (d) of this Annex concerning other reference items or indices. This includes as a minimum all instruments specified in points (4) to (7), (9), (10) and (11) of Section C of Annex I to Directive 2014/65/EU not otherwise included in point 1 or 2 of this Annex.***



***#36 Balise= NP NumÃ©ro= '1.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 1.Cash.***



***#37 Balise= NP NumÃ©ro= '2.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 2.Central bank exposures, to the extent that these exposures can be drawn down in times of stress.***



***#38 Balise= NP NumÃ©ro= '3.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 3.Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, the Bank for International Settlements, the International Monetary Fund, the European Union, the European Financial Stability Facility, the European Stability Mechanism or multilateral development banks and satisfying all of the following conditions:(a)they are assigned a 0 % risk-weight under Chapter 2, Title II of Part Three;(b)they are not an obligation of an institution or investment firm or any of its affiliated entities.***



***#39 Balise= NP NumÃ©ro= '(a)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (a)they are assigned a 0 % risk-weight under Chapter 2, Title II of Part Three;***



***#40 Balise= NP NumÃ©ro= '(b)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (b)they are not an obligation of an institution or investment firm or any of its affiliated entities.***



***#41 Balise= NP NumÃ©ro= '4.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 4.Transferable securities other than those referred to in point 3 representing claims on or claims guaranteed by sovereigns or central banks issued in domestic currencies by the sovereign or central bank in the currency and country in which the liquidity risk is being taken or issued in foreign currencies, to the extent that holding of such debt matches the liquidity needs of the bank's operations in that third country.***



***#42 Balise= NP NumÃ©ro= '5.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 5.Transferable securities representing claims on or claims guaranteed by sovereigns, central banks, non-central government public sector entities, regions with fiscal autonomy to raise and collect taxes and local authorities, or multilateral development banks and satisfying all of the following conditions:(a)they are assigned a 20 % risk-weight under Chapter 2, Title II of Part Three;(b)they are not an obligation of an institution or investment firm or any of its affiliated entities.***



***#43 Balise= NP NumÃ©ro= '(a)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (a)they are assigned a 20 % risk-weight under Chapter 2, Title II of Part Three;***



***#44 Balise= NP NumÃ©ro= '(b)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (b)they are not an obligation of an institution or investment firm or any of its affiliated entities.***



***#45 Balise= NP NumÃ©ro= '6.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 6.Transferable securities other than those referred to in points 3, 4 and 5 that qualify for a 20 % or better risk weight under Chapter 2, Title II of Part Three or are internally rated as having an equivalent credit quality, and fulfil any of the following conditions:(a)they do not represent a claim on an SSPE, an institution or investment firm or any of its affiliated entities;(b)they are bonds eligible for the treatment set out in Article 129(4) or (5);(c)they are covered bonds as defined in point (1) of Article 3 of Directive (EU) 2019/2162 other than those referred to in point (b) of this point.***



***#46 Balise= NP NumÃ©ro= '(a)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (a)they do not represent a claim on an SSPE, an institution or investment firm or any of its affiliated entities;***



***#47 Balise= NP NumÃ©ro= '(b)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (b)they are bonds eligible for the treatment set out in Article 129(4) or (5);***



***#48 Balise= NP NumÃ©ro= '(c)'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP > P > LIST > ITEM > NP***

***Texte : (c)they are covered bonds as defined in point (1) of Article 3 of Directive (EU) 2019/2162 other than those referred to in point (b) of this point.***



***#49 Balise= NP NumÃ©ro= '7.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 7.Transferable securities other than those referred to in points 3 to 6 that qualify for a 50 % or better risk weight under Chapter 2 of Title II of Part Three or are internally rated as having an equivalent credit quality, and do not represent a claim on an SSPE, an institution or investment firm or any of its affiliated entities.***



***#50 Balise= NP NumÃ©ro= '8.'***

***AncÃªtres : CONS.ACT > CONS.DOC > CONS.ANNEX > CONTENTS > GR.SEQ > NP***

***Texte : 8.Transferable securities other than those referred to in points 3 to 7 that are collateralised by assets that qualify for a 35 % or better risk weight under Chapter 2, Title II of Part Three or are internally rated as having an equivalent credit quality, and are fully and completely secured by mortgages on residential property in accordance with Article 125.***



***--------------------------------------------------------------------------------------------------------------***

***TEXTE HORS ENACTING.TERMS ET HORS CONS.ANNEX***

***--------------------------------------------------------------------------------------------------------------***

***Longueur texte : 11458***



***DÃ©but :***

***EN 1 20260626 EN 1 1 895 895 L 176 2013 EN 1 1 01 20130627 EN 0001 1 1 337 337 575 2013 EU 32013R0575 20130626 Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and amending Regulation (EU) No 648/2012 (Text with EEA relevance) L 208 2013 EN 68 1 01 20130802 EN 0003 68 1 72 5 32013R0575R(01) Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012 ( Official Journal of the European Union L 176 of 27 June 2013 ) L 321 2013 EN 6 1 01 20131130 EN 0002 6 1 342 337 32013R0575R(02) Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012 ( OJ L 176, 27.6.2013, p. 1 ) L 020 2017 EN 2 1 01 20170125 EN 0002 2 1 2 1 32013R0575R(04) Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012 ( Official Journal of the European Union L 176 of 27 June 2013 ) (Corrected version in Official Journal of the European Union L 321 of 30 November 2013 ) L 011 2015 EN 37 1 01 20150117 EN 0002 37 1 43 7 62 2015 EU 32015R0062 20141010 Commission Delegated Regulation (EU) 2015/62 of 10 October 2014 amending Regulation (EU) No 575/2013 of the European Parliament and of the Council with regard to the leverage ratio (Text with EEA relevance) L 171 2016 EN 153 1 01 20160629 EN 0004 153 1 154 2 1014 2016 EU 32016R1014 20160608 Regulation (EU) 2016/1014 of the European Parliament and of the Council of 8 June 2016 amending Regulation (EU) No 575/2013 as regards exemptions for commodity dealers (Text with EEA relevance) L 310 2017 EN 1 1 01 20171125 EN 0001 1 1 2 2 2188 2017 EU 32017R2188 20170811 Commission Delegated Regulation (EU) 2017/2188 of 11 August 2017 amending Regulation (EU) No 575/2013 of the European Parliament and of the Council as regards the waiver on own funds requirements for certain covered bonds (Text with EEA relevance) L 345 2017 EN 27 1 01 20171227 EN 0002 27 1 33 7 2395 2017 EU 32017R2395 20171212 Regulation (EU) 2017/2395 of the European Parliament and of the Council of 12 December 2017 amending Regulation (EU) No 575/2013 as regards transitional arrangements for mitigating the impact of the introduction of IFRS 9 on own funds and for the large exposures treatment of certain public sector exposures denominated in the domestic currency of any Member State (Text with EEA relevance) L 347 2017 EN 1 1 01 20171228 EN 0001 1 1 34 34 2401 2017 EU 32017R2401 20171212 Regulation (EU) 2017/2401 of the European Parliament and of the Council of 12 December 2017 amending Regulation (EU) No 575/2013 on prudential requirements for credit institutions and investment firms L 074 2018 EN 3 1 01 20180316 EN 0002 3 1 4 2 405 2018 EU 32018R0405 20171121 Commission Delegated Regulation (EU) 2018/405 of 21 November 2017 correcting certain language versions of Regulation (EU) No 575/2013 of the European Parliament and of the Council on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012 (Text with EEA relevance) L 111 2019 EN 4 1 01 20190425 EN 0002 4 1 12 9 630 2019 EU 32019R0630 20190417 Regulation (EU) 2019/630 of the European Parliament and of the Council of 17 April 2019 amending Regulation (EU) No 575/2013 as regards minimum loss coverage for non-performing exposures (Text with EEA relevance) L 335 2020 EN 20 1 01 20201013 EN 0007 20 1 20 1 32019R0630R(02) Corrigendum to Regulation (EU) 2019/630 of the European Parliament and of the Council of 17 April 2019 amending Regulation (EU) No 575/2013 as regards minimum loss coverage for non-performing exposures ( Official Journal of the European Union L 111 of 25 April 2019 ) L 150 2019 EN 1 1 01 20190607 EN 0001 1 1 225 225 876 2019 EU 32019R0876 20190520 Regulation (EU) 2019/876 of the European Parliament and of the Council of 20 May 2019 amending Regulation (EU) No 575/2013 as regards the leverage ratio, the net stable funding ratio, requirements for own funds and eligible liabilities, counterparty credit risk, market risk, exposures to central counterparties, exposures to collective investment undertakings, large exposures, reporting and disclosure requirements, and Regulation (EU) No 648/2012 (Text with EEA relevance) L 065 2021 EN 61 1 01 20210225 EN 0008 61 1 77 17 32019R0876R(08) Corrigendum to Regulation (EU) 2019/876 of the European Parliament and of the Council of 20 May 2019 amending Regulation (EU) No 575/2013 as regards the leverage ratio, the net stable funding ratio, requirements for own funds and eligible liabilities, counterparty credit risk, market risk,***



***==============================================================================================================***

***RESUME***

***==============================================================================================================***

***Balises liÃ©es au prÃ©ambule/recitals : 3***

***NÅ“uds contenant 'whereas' : 0***

***Ã‰lÃ©ments numÃ©rotÃ©s hors ENACTING.TERMS : 57***

***Longueur texte hors ENACTING.TERMS et hors CONS.ANNEX : 11458***



***==============================================================================================================***

***FIN***

***==============================================================================================================***









































***tu as vérifié tous les xml dans le zip?***

***Memory updated***



***Non. Jusqu’ici, nous n’avons pas audité exhaustivement tous les XML du ZIP/package FORMEX.***



***Nous avons surtout travaillé sur le XML principal consolidé :***



***CL2013R0575EN0210010.0001.xml***



***et ponctuellement sur le wrapper .doc.xml. Donc mes conclusions précédentes doivent être resserrées : par exemple, nous avons démontré que les considérants sont absents du XML principal analysé, pas encore qu’ils sont absents de tout le package FORMEX.***



***Tu as raison de soulever ce point, parce qu’avant de continuer sur les formules, il faut d’abord savoir exactement quels XML existent dans le package et à quoi chacun sert.***



***Je te propose donc de faire maintenant un inventaire exhaustif de tous les XML du dossier.***



***Crée :***



***tests\_manual\\test\_09c\_all\_xml\_inventory.py***







***Puis lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09c\_all\_xml\_inventory.py > test\_09c\_output.txt 2>\&1***



***et :***



***powershell -Command "Get-Content test\_09c\_output.txt -Tail 150"***



***Le plus utile sera ensuite d’uploader test\_09c\_output.txt.***



***Avec ce test, on saura enfin :***



***package FORMEX***

***│***

***├── wrapper .doc.xml***

***├── XML principal consolidé***

***├── éventuels XML annexes***

***├── éventuels fragments supplémentaires***

***└── autres XML techniques/métadonnées***



***Et seulement après ça, on pourra affirmer proprement si les considérants, annexes ou autres contenus existent ailleurs dans le ZIP. C’est la vérification à faire avant de poursuivre l’audit des formules.***











***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_09c\_all\_xml\_inventory.py > test\_09c\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_09c\_output.txt -Tail 150"***

***L17620130627ENENREG32013R05752013062618958951Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and amending Regulation (EU) No 648/2012 (Text with EEA relevance)Text with EEA relevance1***



***RÃ©fÃ©rences de fichiers :***

&#x20; ***('REF.PHYS', 'FILE', 'CL2013R0575EN0210010.0001.xml')***

&#x20; ***('REF.PHYS', 'TYPE', 'DOC.XML')***

&#x20; ***('ITEM.REF', 'REF.PDF', 'CL2013R0575EN0210010.0001.pdf')***



***========================================================================================================================***

***XML #2 : CL2013R0575EN0210010.0001.xml***

***========================================================================================================================***

***Taille : 3318545 octets***

***Racine : CONS.ACT***

***Attributs racine : {'{http://www.w3.org/2001/XMLSchema-instance}noNamespaceSchemaLocation': 'http://formex.publications.europa.eu/schema/formex-06.02.1-20231031.xd'}***



***Enfants directs : \['INFO.CONSLEG', 'INFO.PROD', 'CONS.DOC']***



***Comptages structuraux :***

&#x20; ***CONS.ACT                  1***

&#x20; ***CONS.DOC                  1***

&#x20; ***ENACTING.TERMS            1***

&#x20; ***ARTICLE                   790***

&#x20; ***DIVISION                  203***

&#x20; ***PREAMBLE                  1***

&#x20; ***PREAMBLE.INIT             1***

&#x20; ***PREAMBLE.FINAL            1***

&#x20; ***CONS.ANNEX                4***

&#x20; ***TBL                       79***

&#x20; ***FORMULA                   204***

&#x20; ***INCL.ELEMENT              334***

&#x20; ***WHEREAS text nodes        0***



***Longueur texte total : 2088334***



***DÃ©but du texte :***

***EN120260626EN11895895L1762013EN110120130627EN0001113373375752013EU32013R057520130626Regulation (EU) No 575/2013 of the European Parliament and of the Councilof 26 June 2013on prudential requirements for credit institutions and amending Regulation (EU) No 648/2012(Text with EEA relevance)L2082013EN6810120130802EN000368172532013R0575R(01)Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012(Official Journal of the European Union L 176 of 27 June 2013)L3212013EN610120131130EN00026134233732013R0575R(02)Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012(OJ L 176, 27.6.2013, p. 1)L0202017EN210120170125EN0002212132013R0575R(04)Corrigendum to Regulation (EU) No 575/2013 of the European Parliament and of the Council of 26 June 2013 on prudential requirements for credit institutions and investment firms and amending Regulation (EU) No 648/2012(Official Journal of the European Union L 176 of 27 June 2013)(Corrected version in Official Journal of the European Union L 321 of 30 November 2013)L0112015EN3710120150117EN0002371437622015EU32015R006220141010Commission Delegated Regulation (EU) 2015/62of 10 October 2014amending Regulation (EU) No 575/2013 of the European***



***RÃ©fÃ©rences de fichiers :***

&#x20; ***('DOCUMENT.REF', 'FILE', 'CL2013R0575EN0210010.0001.doc.xml')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.006901.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.006902.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.006903.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.007001.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.007301.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009201.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009301.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009302.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009303.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009304.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009305.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009306.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009307.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009308.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009309.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009310.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009601.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009801.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.009901.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021116EN.01002901.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021116EN.01002902.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.010401.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003701.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003703.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003705.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003802.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003804.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003806.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003902.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003906.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003907.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01003908.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.010501.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.010601.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01004002.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000301.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000302.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000303.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000304.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000305.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000306.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000401.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000402.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000403.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000404.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000405.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000406.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000407.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000408.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000409.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000501.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000502.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000503.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000504.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000505.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000506.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000801.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000802.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000803.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021084EN.01000804.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.012001.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.012101.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01004302.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.012102.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.012103.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.012501.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_2021398EN.01004402.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013701.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013702.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013703.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013704.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013705.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013706.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013707.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013708.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013801.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013802.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.013803.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014001.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014002.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014003.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014004.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014005.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014006.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014007.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014008.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014101.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014102.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014103.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014104.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014105.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014106.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014107.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014108.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014201.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014202.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014203.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014204.fmx.tif')***

&#x20; ***('INCL.ELEMENT', 'FILEREF', 'L\_202401623EN.014205.fmx.tif')***



***========================================================================================================================***

***RESUME GLOBAL***

***========================================================================================================================***

***Nombre XML : 2***



***Racines rencontrÃ©es :***

***DOC                                      1***

***CONS.ACT                                 1***



***========================================================================================================================***

***FIN***

***========================================================================================================================***



























***============================================================================================================================================================================================================================================***



***Presque. Le Test 09c montre qu’il y a 2 XML au premier niveau du dossier xml, mais le script utilise :***



***xml\_dir.glob("\*.xml")***



***donc il ne descend pas dans d’éventuels sous-dossiers.***



***Pour pouvoir dire rigoureusement « nous avons vérifié tous les XML du package », fais une dernière vérification récursive :***



***dir /s /b "data\\input\\02013R0575-20260626\\\*.xml"***



***Si le résultat contient uniquement :***



***...\\CL2013R0575EN0210010.0001.doc.xml***

***...\\CL2013R0575EN0210010.0001.xml***



***alors oui, nous pourrons conclure définitivement que le package comporte seulement :***



***FORMEX package***

***│***

***├── CL2013R0575EN0210010.0001.doc.xml***

***│   └── wrapper / manifeste DOC***

***│       ├── référence le XML principal***

***│       └── référence le PDF***

***│***

***└── CL2013R0575EN0210010.0001.xml***

&#x20;   ***└── CONS.ACT***

&#x20;       ***├── ENACTING.TERMS***

&#x20;       ***├── 790 ARTICLE***

&#x20;       ***├── 4 CONS.ANNEX***

&#x20;       ***├── PREAMBLE vide***

&#x20;       ***├── 79 TBL***

&#x20;       ***├── 204 FORMULA***

&#x20;       ***└── 334 INCL.ELEMENT***



***Et dans ce cas, notre conclusion sur les considérants deviendra package-wide : aucun autre XML caché ne pourrait contenir les recitals ; PREAMBLE est vide et aucun WHEREAS n’existe dans le XML juridique principal.***



***Une découverte très importante : 204 formules***



***Le Test 09c vient aussi de corriger une autre interprétation précédente.***



***Nous avions vu au Test 08a :***



***FORMULA : 6***



***mais ce comptage concernait les formules à l’intérieur des tableaux.***



***Le comptage global du XML principal est en réalité :***



***FORMULA : 204***



***Donc :***



***204 FORMULA au total***

&#x20;    ***│***

&#x20;    ***├── 6 dans les TBL***

&#x20;    ***│***

&#x20;    ***└── \~198 ailleurs***



***La différence exacte devra être mesurée, mais c’est beaucoup plus important que prévu.***



***Et nous savons déjà, grâce au cas de l’article 259, que l’aplatissement peut détruire des éléments mathématiques tels que :***



***<OP.CMP TYPE="EQ"/>***

***<OP.MATH TYPE="PLUS"/>***

***<OP.MATH TYPE="MINUS"/>***

***<FRACTION>***

***<DIVIDEND>***

***<DIVISOR>***



***Donc l’audit global des 204 formules devient maintenant une priorité P0, juste après cette vérification récursive.***



***Exécute simplement le dir /s /b ci-dessus ; si nous confirmons qu’il n’y a bien que les deux XML, on ferme définitivement la question du package et on passe aux 204 formules.***











***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>dir /s /b "data\\input\\02013R0575-20260626\\\*.xml"***

***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.doc.xml***

***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***









***Parfait. La vérification récursive confirme maintenant définitivement que le package FORMEX contient exactement 2 XML :***



***CL2013R0575EN0210010.0001.doc.xml***

***CL2013R0575EN0210010.0001.xml***



***Donc notre conclusion sur les considérants est désormais valable au niveau de tout le package : ils ne sont pas cachés dans un autre XML. Le wrapper ne contient pas le texte juridique, et le CONS.ACT principal a un PREAMBLE vide, aucun whereas, aucun RECITAL/CONSID.***



***Pour les formules, c’est également enregistré dans les remarques comme exclusion volontaire / choix fonctionnel, pas comme anomalie à corriger. Même si nous avons constaté que les 204 FORMULA peuvent perdre leur sémantique mathématique structurée lors de l’aplatissement, ce comportement est assumé dans le périmètre EKB\_rpc.***



***Nous avons donc maintenant deux exclusions volontaires clairement séparées des défauts :***



***Exclusions volontaires EKB\_rpc***

***├── INCL.ELEMENT / images TIF***

***└── FORMULA / fidélité mathématique structurée***



***Nous ne poursuivons donc pas les tests sur ces deux sujets. La prochaine zone utile à auditer est le reste des structures textuelles actives : listes, notes/footnotes, citations/quotations, indices/exposants et autres balises susceptibles d’être aplaties ou ignorées.***



***listes, notes/footnotes, citations/quotations, indices/exposants et autres balises susceptibles d’être aplaties ou ignorées.  , ils sont aussi exclus, note cela dans les remarques***

***Memory updated***



***C’est noté dans les remarques.***



***Les exclusions volontaires EKB\_rpc comprennent désormais :***



***- INCL.ELEMENT / images TIF***

***- FORMULA / structure mathématique***

***- listes***

***- notes / footnotes***

***- citations / quotations***

***- indices / exposants***

***- autres micro-structures de mise en forme ou balises textuelles aplaties/ignorées***



***Ces éléments ne seront donc pas considérés comme des défauts du parser dans l’audit actuel, et nous ne lancerons pas de tests spécifiques dessus sauf si tu changes le périmètre plus tard.***



***La distinction restera explicite dans les remarques entre omission involontaire et exclusion fonctionnelle assumée.***





















***Je propose donc de tester maintenant la hiérarchie juridique et le contenu situé hors des articles. C’est une zone qui n’est pas couverte par les exclusions volontaires que nous venons d’enregistrer.***



***Nous avons déjà démontré que les 769 articles autonomes actifs sont correctement réconciliés. Mais il reste à vérifier si EKB\_rpc conserve aussi correctement :***



***PART***

&#x20; ***└── TITLE***

&#x20;      ***└── CHAPTER***

&#x20;           ***└── SECTION***

&#x20;                ***└── Article***



***ainsi que les intitulés correspondants.***



***Test 10a — hiérarchie FORMEX et texte hors ARTICLE***



***Crée :***



***tests\_manual\\test\_10a\_hierarchy\_audit.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_10a\_hierarchy\_audit.py > test\_10a\_output.txt 2>\&1***



***Puis :***



***powershell -Command "Get-Content test\_10a\_output.txt -Tail 150"***



***Et idéalement upload aussi :***



***test\_10a\_output.txt***



***Ce test va nous permettre de distinguer deux choses importantes :***



***Article 114 correctement conservé***

***≠***

***position juridique de l'Article 114 correctement conservée***



***Si les DIVISION et leurs titres sont bien reportés dans les métadonnées JSON, ce volet sera validé. S’ils sont absents ou seulement partiels, nous aurons identifié une perte structurelle qui, contrairement aux images, formules, notes, listes, citations, etc., n’a pas été déclarée volontairement hors périmètre.***





***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_10a\_hierarchy\_audit.py > test\_10a\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_10a\_output.txt -Tail 150"***

***Aucun objet JSON autonome pour cet identifiant.***



***------------------------------------------------------------------------------------------------------------------------***

***ARTICLE XML : 521***

&#x20; ***Niveau 1: TITLE=PART ELEVENFINAL PROVISIONS***



***Aucun objet JSON autonome pour cet identifiant.***



***========================================================================================================================***

***PRESERVATION DES TITRES DE HIERARCHIE DANS LES METADATA JSON***

***========================================================================================================================***

***Articles JSON testÃ©s : 0***

***Articles ayant au moins un titre de DIVISION : 0***

***Tous les titres retrouvÃ©s : 0***

***PrÃ©sence partielle : 0***

***Aucun titre retrouvÃ© : 0***



***------------------------------------------------------------------------------------------------------------------------***

***EXEMPLES DE HIERARCHIE MANQUANTE/PARTIELLE***

***------------------------------------------------------------------------------------------------------------------------***



***========================================================================================================================***

***TEXTE ENACTING.TERMS HORS ARTICLE***

***========================================================================================================================***

***NÅ“uds texte substantiels hors ARTICLE : 404***

***Longueur cumulÃ©e : 9495***



***Parents des textes hors ARTICLE :***

***P                                        286***

***HT                                       118***



***------------------------------------------------------------------------------------------------------------------------***

***100 PREMIERS TEXTES HORS ARTICLE***

***------------------------------------------------------------------------------------------------------------------------***

***001 \[P] PART ONE***

***002 \[P] GENERAL PROVISIONS***

***003 \[P] TITLE I***

***004 \[P] SUBJECT MATTER, SCOPE AND DEFINITIONS***

***005 \[P] TITLE II***

***006 \[P] LEVEL OF APPLICATION OF REQUIREMENTS***

***007 \[P] CHAPTER 1***

***008 \[P] Application of requirements on an individual basis***

***009 \[P] CHAPTER 2***

***010 \[P] Prudential consolidation***

***011 \[P] Section 1***

***012 \[P] Application of requirements on a consolidated basis***

***013 \[P] Section 2***

***014 \[P] Methods for prudential consolidation***

***015 \[P] Section 3***

***016 \[P] Scope of prudential consolidation***

***017 \[P] PART TWO***

***018 \[HT] OWN FUNDS AND ELIGIBLE LIABILITIES***

***019 \[P] TITLE I***

***020 \[P] ELEMENTS OF OWN FUNDS***

***021 \[P] CHAPTER 1***

***022 \[P] Tier 1 capital***

***023 \[P] CHAPTER 2***

***024 \[P] Common Equity Tier 1 capital***

***025 \[P] Section 1***

***026 \[P] Common Equity Tier 1 items and instruments***

***027 \[P] Section 2***

***028 \[P] Prudential filters***

***029 \[P] Section 3***

***030 \[P] Deductions from Common Equity Tier 1 items, exemptions and alternatives***

***031 \[P] Sub-Section 1***

***032 \[P] Deductions from Common Equity Tier 1 items***

***033 \[P] Sub-Section 2***

***034 \[P] Exemptions from and alternatives to deduction from Common Equity Tier 1 items***

***035 \[P] Section 4***

***036 \[P] Common Equity Tier 1 capital***

***037 \[P] CHAPTER 3***

***038 \[P] Additional Tier 1 capital***

***039 \[P] Section 1***

***040 \[P] Additional Tier 1 items and instruments***

***041 \[P] Section 2***

***042 \[P] Deductions from Additional Tier 1 items***

***043 \[P] Section 3***

***044 \[P] Additional Tier 1 capital***

***045 \[P] CHAPTER 4***

***046 \[P] Tier 2 capital***

***047 \[P] Section 1***

***048 \[P] Tier 2 items and instruments***

***049 \[P] Section 2***

***050 \[P] Deductions from Tier 2 items***

***051 \[P] Section 3***

***052 \[P] Tier 2 capital***

***053 \[P] CHAPTER 5***

***054 \[P] Own funds***

***055 \[HT] CHAPTER 5a***

***056 \[HT] Eligible liabilities***

***057 \[HT] Section 1***

***058 \[HT] Eligible liabilities items and instruments***

***059 \[HT] Section 2***

***060 \[HT] Deductions from eligible liabilities items***

***061 \[HT] Section 3***

***062 \[HT] Own funds and eligible liabilities***

***063 \[P] CHAPTER 6***

***064 \[P] General requirements for own funds and eligible liabilities***

***065 \[P] TITLE II***

***066 \[P] MINORITY INTEREST AND ADDITIONAL TIER 1 AND TIER 2 INSTRUMENTS ISSUED BY SUBSIDIARIES***

***067 \[P] TITLE III***

***068 \[P] QUALIFYING HOLDINGS OUTSIDE THE FINANCIAL SECTOR***

***069 \[P] PART THREE***

***070 \[P] CAPITAL REQUIREMENTS***

***071 \[P] TITLE I***

***072 \[P] GENERAL REQUIREMENTS, VALUATION AND REPORTING***

***073 \[P] CHAPTER 1***

***074 \[P] Required level of own funds***

***075 \[P] Section 1***

***076 \[P] Own funds requirements for institutions***

***077 \[P] Section 2***

***078 \[P] Own funds requirements for investment firms with limited authorisation to provide investment services***

***079 \[P] CHAPTER 2***

***080 \[P] Calculation and reporting requirements***

***081 \[P] CHAPTER 3***

***082 \[P] Trading book***

***083 \[P] TITLE II***

***084 \[P] CAPITAL REQUIREMENTS FOR CREDIT RISK***

***085 \[P] CHAPTER 1***

***086 \[P] General principles***

***087 \[P] CHAPTER 2***

***088 \[P] Standardised approach***

***089 \[P] Section 1***

***090 \[P] General principles***

***091 \[P] Section 2***

***092 \[P] Risk weights***

***093 \[P] Section 3***

***094 \[P] Recognition and mapping of credit risk assessment***

***095 \[P] Sub-Section 1***

***096 \[P] Recognition of ECAIs***

***097 \[P] Sub-Section 2***

***098 \[P] Mapping of ECAI's credit assessments***

***099 \[P] Sub-Section 3***

***100 \[P] Use of credit assessments by Export Credit Agencies***



***========================================================================================================================***

***RESUME***

***========================================================================================================================***

***DIVISION XML : 203***

***ARTICLE XML : 790***

***Articles JSON autonomes : 0***

***Articles avec hiÃ©rarchie : 0***

***HiÃ©rarchie complÃ¨tement retrouvÃ©e dans metadata : 0***

***HiÃ©rarchie partiellement retrouvÃ©e : 0***

***HiÃ©rarchie non retrouvÃ©e : 0***

***NÅ“uds texte hors ARTICLE : 404***



***========================================================================================================================***

***FIN***

***========================================================================================================================***















***Le résultat est utile, mais les zéros sur les articles sont un faux résultat du test.***



***Le script a fait :***



***if metadata.get("content\_type") != "article":***

&#x20;   ***continue***



***Or ton JSON montre que content\_type n’existe que 1 fois, sur le preamble. Les 769 articles n’ont pas ce champ. C’est pour cela que le test affiche artificiellement :***



***Articles JSON : 0***



***alors que le même fichier montre bien :***



***Article\_number     770***

***level 1            769***

***level 2            731***

***level 3            577***

***level 4            481***

***level 5            189***



***Donc il y a au contraire un signal fort que la hiérarchie est déjà conservée dans les métadonnées JSON.***



***Autre résultat intéressant : le FORMEX comporte 203 DIVISION, sans attribut TYPE; leur nature juridique est portée par leur contenu (PART ONE, TITLE I, CHAPTER 1, Section 1, etc.). Le test trouve aussi 404 nœuds textuels hors <ARTICLE>, qui correspondent justement pour l’essentiel à ces titres hiérarchiques.***



***Il faut donc corriger le test, pas EKB\_rpc.***



***Test 10b — comparaison exacte des level 1..5***



***Crée :***



***tests\_manual\\test\_10b\_hierarchy\_exact.py***



***Ce que j’attends particulièrement***



***Il y a de bonnes chances que nous obtenions quelque chose proche de :***



***Articles JSON détectés : 769***

***Articles XML sans objet JSON : 21***



***ce qui retrouverait exactement notre réconciliation précédente :***



***17 articles supprimés***

***+ 4 articles imbriqués dans une quotation***

***= 21 sans objet autonome***



***Et le résultat vraiment important sera :***



***Hiérarchie entièrement correcte : X / 769***



***Si nous obtenons 769 / 769, nous pourrons considérer la conservation PART / TITLE / CHAPTER / SECTION / SUB-SECTION comme empiriquement validée et passer au sujet suivant.***















***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_10b\_hierarchy\_exact.py > test\_10b\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_10b\_output.txt -Tail 160"***

&#x20;   ***JSON: CHAPTER 2Prudential consolidation : Prudential consolidation***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 3Scope of prudential consolidation***

&#x20;   ***JSON: Section 3Scope of prudential consolidation : Scope of prudential consolidation***



***Article : 022***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART ONEGENERAL PROVISIONS***

&#x20;   ***JSON: PART ONEGENERAL PROVISIONS : GENERAL PROVISIONS***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IILEVEL OF APPLICATION OF REQUIREMENTS***

&#x20;   ***JSON: TITLE IILEVEL OF APPLICATION OF REQUIREMENTS : LEVEL OF APPLICATION OF REQUIREMENTS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Prudential consolidation***

&#x20;   ***JSON: CHAPTER 2Prudential consolidation : Prudential consolidation***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 3Scope of prudential consolidation***

&#x20;   ***JSON: Section 3Scope of prudential consolidation : Scope of prudential consolidation***



***Article : 023***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART ONEGENERAL PROVISIONS***

&#x20;   ***JSON: PART ONEGENERAL PROVISIONS : GENERAL PROVISIONS***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IILEVEL OF APPLICATION OF REQUIREMENTS***

&#x20;   ***JSON: TITLE IILEVEL OF APPLICATION OF REQUIREMENTS : LEVEL OF APPLICATION OF REQUIREMENTS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Prudential consolidation***

&#x20;   ***JSON: CHAPTER 2Prudential consolidation : Prudential consolidation***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 3Scope of prudential consolidation***

&#x20;   ***JSON: Section 3Scope of prudential consolidation : Scope of prudential consolidation***



***Article : 024***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART ONEGENERAL PROVISIONS***

&#x20;   ***JSON: PART ONEGENERAL PROVISIONS : GENERAL PROVISIONS***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IILEVEL OF APPLICATION OF REQUIREMENTS***

&#x20;   ***JSON: TITLE IILEVEL OF APPLICATION OF REQUIREMENTS : LEVEL OF APPLICATION OF REQUIREMENTS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Prudential consolidation***

&#x20;   ***JSON: CHAPTER 2Prudential consolidation : Prudential consolidation***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 3Scope of prudential consolidation***

&#x20;   ***JSON: Section 3Scope of prudential consolidation : Scope of prudential consolidation***



***Article : 025***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 1Tier 1 capital***

&#x20;   ***JSON: CHAPTER 1Tier 1 capital : Tier 1 capital***



***Article : 026***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***Article : 027***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***Article : 028***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***Article : 029***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***Article : 030***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***Article : 031***

&#x20; ***level 1 \[DIFFERENT]***

&#x20;   ***XML : PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20;   ***JSON: PART TWOOWN FUNDS AND ELIGIBLE LIABILITIES : OWN FUNDS AND ELIGIBLE LIABILITIES***

&#x20; ***level 2 \[DIFFERENT]***

&#x20;   ***XML : TITLE IELEMENTS OF OWN FUNDS***

&#x20;   ***JSON: TITLE IELEMENTS OF OWN FUNDS : ELEMENTS OF OWN FUNDS***

&#x20; ***level 3 \[DIFFERENT]***

&#x20;   ***XML : CHAPTER 2Common Equity Tier 1 capital***

&#x20;   ***JSON: CHAPTER 2Common Equity Tier 1 capital : Common Equity Tier 1 capital***

&#x20; ***level 4 \[DIFFERENT]***

&#x20;   ***XML : Section 1Common Equity Tier 1 items and instruments***

&#x20;   ***JSON: Section 1Common Equity Tier 1 items and instruments : Common Equity Tier 1 items and instruments***



***========================================================================================================================***

***RESUME***

***========================================================================================================================***

***ARTICLE XML brut : 790***

***Articles JSON dÃ©tectÃ©s : 769***

***Articles XML appariÃ©s au JSON : 769***

***Articles XML sans objet JSON : 21***

***Articles appariÃ©s avec hiÃ©rarchie : 769***

***HiÃ©rarchie entiÃ¨rement correcte : 0***

***HiÃ©rarchie partiellement correcte : 0***

***Aucun niveau correct : 769***



***Identifiants XML sans objet JSON :***

***\['012', '015', '016', '017', '095', '096', '097', '098', '155', '167', '202', '217', '225', '388', '430B', '467', '496', '050A', '050B', '050C', '050D']***



***========================================================================================================================***

***FIN***

***========================================================================================================================***



















***Le Test 10b est très rassurant sur la hiérarchie. Le 0/769 affiché pour « hiérarchie correcte » ne signifie pas que la hiérarchie est perdue : c’est encore notre critère de comparaison qui est trop strict.***



***Les volumes correspondent parfaitement entre XML et JSON :***



***level 1 : attendu 769 / présent 769***

***level 2 : attendu 731 / présent 731***

***level 3 : attendu 577 / présent 577***

***level 4 : attendu 481 / présent 481***

***level 5 : attendu 189 / présent 189***



***Donc aucun niveau hiérarchique attendu n’est absent.***



***Et les exemples montrent que le JSON conserve bien la valeur XML, mais l’enrichit :***



***XML :***

***PART THREECAPITAL REQUIREMENTS***





***JSON :***

***PART THREECAPITAL REQUIREMENTS : CAPITAL REQUIREMENTS***



***ou :***



***XML :***

***Section 2Risk weights***





***JSON :***

***Section 2Risk weights : Risk weights***



***La comparaison actuelle exigeait une égalité stricte après normalisation. Évidemment :***



***partthreecapitalrequirements***



***n’est pas égal à :***



***partthreecapitalrequirementscapitalrequirements***



***alors que le second contient intégralement le premier.***



***Autre confirmation très importante : la réconciliation des articles retombe exactement sur notre audit précédent :***



***790 ARTICLE XML***

***- 21 sans objet JSON autonome***

***= 769 articles JSON***



***et les 21 sont exactement les mêmes :***



***17 supprimés :***

***012, 015, 016, 017,***

***095, 096, 097, 098,***

***155, 167, 202, 217, 225,***

***388, 430B, 467, 496***





***4 imbriqués dans la quotation de l'article 520 :***

***050A, 050B, 050C, 050D***



***Donc aucune nouvelle perte d’article n’est apparue.***



***Dernière vérification de la hiérarchie : Test 10c***



***Il faut simplement vérifier les 2 747 niveaux hiérarchiques présents sur les 769 articles en utilisant une relation de préfixe/contenance plutôt qu’une égalité stricte.***



***Crée :***



***tests\_manual\\test\_10c\_hierarchy\_preservation.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_10c\_hierarchy\_preservation.py > test\_10c\_output.txt 2>\&1***



***et :***



***type test\_10c\_output.txt***

***Résultat attendu***



***Au vu du Test 10b, je m’attends plutôt à :***



***Niveaux testés : 2747***





***PREFIX / COMPACT\_PREFIX : \~2747***

***DIFFERENT               : 0***

***MISSING                 : 0***





***Articles avec toute la hiérarchie préservée :***

***769 / 769***



***Si c’est confirmé, nous pourrons fermer définitivement la hiérarchie comme conforme : les niveaux PART / TITLE / CHAPTER / SECTION / SUBSECTION sont bien conservés dans les métadonnées, avec simplement un enrichissement du libellé JSON après :.***









***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_10c\_hierarchy\_preservation.py > test\_10c\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>type test\_10c\_output.txt***

***========================================================================================================================***

***AUDIT FINAL DE PRESERVATION DE LA HIERARCHIE***

***========================================================================================================================***



***Articles JSON : 769***

***Articles XML appari├®s : 769***

***Niveaux hi├®rarchiques test├®s : 2747***



***------------------------------------------------------------------------------------------------------------------------***

***NIVEAUX TESTES***

***------------------------------------------------------------------------------------------------------------------------***

***level 1         769***

***level 2         731***

***level 3         577***

***level 4         481***

***level 5         189***



***------------------------------------------------------------------------------------------------------------------------***

***STATUTS***

***------------------------------------------------------------------------------------------------------------------------***

***PREFIX                    2747***



***Niveaux consid├®r├®s pr├®serv├®s : 2747 / 2747***

***Taux de pr├®servation : 100.00 %***



***Articles avec toute la hi├®rarchie pr├®serv├®e : 769 / 769***

***Articles avec probl├¿me : 0***



***========================================================================================================================***

***SUFFIXES AJOUTES PAR LE JSON***

***========================================================================================================================***

&#x20; ***414 ': CAPITAL REQUIREMENTS'***

&#x20; ***229 ': CAPITAL REQUIREMENTS FOR CREDIT RISK'***

&#x20; ***121 ': OWN FUNDS REQUIREMENTS FOR MARKET RISK'***

&#x20;  ***94 ': TRANSITIONAL PROVISIONS, REPORTS, REVIEWS AND AMENDMENTS'***

&#x20;  ***86 ': OWN FUNDS AND ELIGIBLE LIABILITIES'***

&#x20;  ***73 ': ELEMENTS OF OWN FUNDS'***

&#x20;  ***70 ': LIQUIDITY'***

&#x20;  ***56 ': TRANSITIONAL PROVISIONS'***

&#x20;  ***53 ': Counterparty credit risk'***

&#x20;  ***52 ': THE NET STABLE FUNDING RATIO'***

&#x20;  ***50 ': Credit risk mitigation'***

&#x20;  ***49 ': Internal Ratings Based Approach'***

&#x20;  ***49 ': Alternative standardised approach'***

&#x20;  ***37 ': Standardised approach'***

&#x20;  ***37 ': DISCLOSURE BY INSTITUTIONS'***

&#x20;  ***35 ': Securitisation'***

&#x20;  ***32 ': Calculation of risk-weighted exposure amounts'***

&#x20;  ***32 ': OWN FUNDS REQUIREMENTS FOR CREDIT VALUATION ADJUSTMENT RISK'***

&#x20;  ***32 ': REPORTS AND REVIEWS'***

&#x20;  ***29 ': Common Equity Tier 1 capital'***

&#x20;  ***28 ': Funded credit protection'***

&#x20;  ***27 ': Risk weights'***

&#x20;  ***26 ': Large exposures, own funds requirements, leverage and the Basel I Floor'***

&#x20;  ***25 ': Own funds requirements for position risk'***

&#x20;  ***25 ': Required stable funding factors'***

&#x20;  ***23 ': GENERAL PROVISIONS'***

&#x20;  ***23 ': Requirements for the IRB approach'***

&#x20;  ***23 ': TECHNICAL CRITERIA ON TRANSPARENCY AND DISCLOSURE'***

&#x20;  ***22 ': Deductions from Common Equity Tier 1 items'***

&#x20;  ***21 ': Risk weights and correlations'***



***========================================================================================================================***

***DIFFERENCES REELLES***

***========================================================================================================================***

***Aucune diff├®rence r├®elle.***



***========================================================================================================================***

***FIN***

***========================================================================================================================***























***Le Test 10c permet de fermer la hiérarchie comme conforme. Les 2 747 niveaux sont préservés à 100 %, sur 769/769 articles, avec 0 différence réelle.***



***La prochaine zone utile, avant de revenir au corps textuel complet, est la fidélité des métadonnées propres à chaque article : numéro, intitulé, CELEX, source et référence OJ. Cela nous donnera une base propre pour les 769 objets.***



***Test 11a — identité et titres des 769 articles***



***Crée :***



***tests\_manual\\test\_11a\_article\_metadata\_audit.py***





***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11a\_article\_metadata\_audit.py > test\_11a\_output.txt 2>\&1***



***puis :***



***type test\_11a\_output.txt***



***Ce test doit notamment nous permettre de valider indépendamment les 769 Article\_number et les 769 Article\_Title. Une fois cette identité vérifiée, la prochaine étape logique sera le contrôle du corps textuel des 769 articles, en tenant explicitement hors anomalie toutes les catégories que tu as déclarées volontairement exclues.***









***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11a\_article\_metadata\_audit.py > test\_11a\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>type test\_11a\_output.txt***

***========================================================================================================================***

***AUDIT IDENTITE / TITRES DES ARTICLES FORMEX -> JSON***

***========================================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***

***JSON: C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\json\\02013R0575-20260626.json***



***ARTICLE XML brut : 790***

***Articles JSON : 769***



***------------------------------------------------------------------------------------------------------------------------***

***BALISES DE TITRE DIRECTES SOUS ARTICLE***

***------------------------------------------------------------------------------------------------------------------------***

***TI.ART                                   790***

***STI.ART                                  790***



***========================================================================================================================***

***APPARIEMENT***

***========================================================================================================================***

***Articles XML appari├®s : 769***

***Articles XML sans objet JSON : 21***

***Identifiants sans objet JSON :***

***\['012', '015', '016', '017', '095', '096', '097', '098', '155', '167', '202', '217', '225', '388', '430B', '467', '496', '050A', '050B', '050C', '050D']***



***========================================================================================================================***

***NUMEROS D'ARTICLE***

***========================================================================================================================***

***Num├®ros correctement appari├®s : 769 / 769***

***Probl├¿mes : 0***



***========================================================================================================================***

***TITRES***

***========================================================================================================================***

***EXACT                          766***

***SEMANTIC\_EXACT                 3***



***Titres consid├®r├®s pr├®serv├®s : 769 / 769***



***------------------------------------------------------------------------------------------------------------------------***

***EXEMPLES DE TITRES DIFFERENTS***

***------------------------------------------------------------------------------------------------------------------------***

***Aucun.***



***========================================================================================================================***

***CELEX***

***========================================================================================================================***

***OK                             769***



***========================================================================================================================***

***SOURCE***

***========================================================================================================================***

***OK                             769***



***========================================================================================================================***

***NO.OJ***

***========================================================================================================================***

***'176' 769***



***========================================================================================================================***

***EXEMPLES***

***========================================================================================================================***



***Article 1***

&#x20;***Article\_number : 001***

&#x20;***Article\_Title  : Article 1 : Scope***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 114***

&#x20;***Article\_number : 114***

&#x20;***Article\_Title  : Article 114 : Exposures to central governments or central banks***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 163***

&#x20;***Article\_number : 163***

&#x20;***Article\_Title  : Article 163 : Probability of default (PD)***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 259***

&#x20;***Article\_number : 259***

&#x20;***Article\_Title  : Article 259 : Calculation of risk-weighted exposure amounts under the SEC-IRBA***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 325O***

&#x20;***Article\_number : 325O***

&#x20;***Article\_Title  : Article 325o : Equity risk factors***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 428O***

&#x20;***Article\_number : 428O***

&#x20;***Article\_Title  : Article 428o : 100 % available stable funding factor***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 520***

&#x20;***Article\_number : 520***

&#x20;***Article\_Title  : Article 520 : Amendment of Regulation (EU) No 648/2012***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***Article 521***

&#x20;***Article\_number : 521***

&#x20;***Article\_Title  : Article 521 : Entry into force and date of application***

&#x20;***celex          : 32013R0575***

&#x20;***no.oj          : 176***

&#x20;***source         : CL2013R0575EN0210010.0001.xml***



***========================================================================================================================***

***RESUME***

***========================================================================================================================***

***ARTICLE XML brut : 790***

***Articles JSON : 769***

***Articles appari├®s : 769***

***Num├®ros corrects : 769***

***Titres pr├®serv├®s : 769***

***CELEX correct : 769***

***Source correcte : 769***



***========================================================================================================================***

***FIN***

***========================================================================================================================***





























***Le Test 11a valide complètement l’identité des articles. Sur les 769 objets autonomes, on obtient 769/769 numéros corrects, 769/769 titres préservés, 769/769 CELEX corrects et 769/769 sources correctes. Les titres se répartissent en 766 égalités exactes et 3 égalités sémantiques, sans aucune différence réelle.***



***Il confirme encore une fois les 21 exclusions déjà expliquées, sans nouveau cas :***



***790 ARTICLE XML***

***│***

***├── 769 articles autonomes JSON       → validés***

***├── 17 articles supprimés             → exclusion justifiée***

***└── 4 articles 050A–050D imbriqués    → conservés dans Article 520***



***On peut donc fermer identité + titres + CELEX + source + OJ comme conformes.***



***Test 11b — fidélité du corps textuel ordinaire***



***Maintenant, le test le plus important est de vérifier le texte normatif ordinaire des 769 articles.***



***Pour éviter de transformer volontairement les exclusions fonctionnelles en faux défauts, ce test ne jugera pas :***



***- FORMULA***

***- INCL.ELEMENT / TIF***

***- LIST***

***- notes / footnotes***

***- quotations / citations***

***- indices / exposants***

***- micro-structures de mise en forme***



***Je vais aussi sortir TBL de ce test, non pas parce que les tableaux sont hors périmètre, mais parce qu’ils ont déjà leur propre audit et que leur structure pose un problème distinct.***



***Autre point important : le test ignorera également les passages FORMEX marqués DELETED. Ainsi, nous ne reproduirons pas le faux problème que nous avions rencontré avec les 17 articles supprimés.***



***Crée :***



***tests\_manual\\test\_11b\_article\_plain\_text\_fidelity.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11b\_article\_plain\_text\_fidelity.py > test\_11b\_output.txt 2>\&1***



***puis :***



***powershell -Command "Get-Content test\_11b\_output.txt -Tail 200"***



***Si plusieurs articles échouent, upload directement test\_11b\_output.txt.***



***Ce que ce test nous dira***



***Il sera beaucoup plus fort qu’un simple contrôle de quelques phrases. Pour chacun des 769 articles, il vérifiera que tous les tokens du texte normatif qui reste dans notre périmètre sont présents dans le JSON et dans le bon ordre, tout en permettant au JSON de contenir entre eux des éléments que nous avons volontairement sortis de ce contrôle.***



***Si nous obtenons :***



***Articles appariés      : 769***

***Articles conformes     : 769***

***Articles non conformes : 0***



***nous aurons une preuve très forte de fidélité du corps textuel ordinaire des articles, indépendamment des annexes et tableaux déjà identifiés comme sujets distincts.***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11b\_article\_plain\_text\_fidelity.py > test\_11b\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_11b\_output.txt -Tail 200"***

***credit protection and of the exposure in the adjusted value of the collateral in accordance with the following formula where c va the volatility adjusted value of the collateral as specified in article 223 2 or the amount of the exposure whichever is lower t the number of years remaining to the maturity date of the credit protection calculated in***



***Fin du JSON :***

***protection adjusted for any currency mismatch tis the number of years remaining to the maturity date of the credit protection calculated in accordance with article 238 or the value of t whichever is lower tis the number of years remaining to the maturity date of the exposure calculated in accordance with article 238 or five years whichever is lower t 0 25 institutions shall use ga as the value of the protection for the purposes of articles 233 to 236***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 249***

***Tokens XML auditÃ©s : 529***

***Tokens JSON : 886***

***Tokens XML appariÃ©s avant premier Ã©chec : 444***

***Premier token XML non appariÃ© : k***



***Contexte XML :***

***if these had been issued as separate securitisation positions at the time of origination of the transaction the value of k irb or k sa respectively shall be calculated taking into account the original pool of exposures underlying the securitisation 9 institutions using the securitisation external ratings based approach sec erba under subsection 3 for the original securitisation position shall***



***Fin du JSON :***

***of the derived position where a rating may not be inferred the institution shall apply the higher of the risk weight resulting from either i applying the sec sa in accordance with paragraph 8 and subsection 3 or ii the risk weight of the original securitisation position under the sec erba 10 the derived position with the lower seniority shall be treated as a non senior securitisation position even if the original securitisation position prior to protection qualifies as senior***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 255***

***Tokens XML auditÃ©s : 691***

***Tokens JSON : 799***

***Tokens XML appariÃ©s avant premier Ã©chec : 15***

***Premier token XML non appariÃ© : k***



***Contexte XML :***

***1 where an institution applies the sec irba under subsection 3 the institution shall calculate k irb in accordance with paragraphs 2 to 5 2 institutions shall determine k irb by multiplying the risk weighted exposure amounts that would be calculated under chapter 3 in respect of the underlying exposures as if they had not***



***Fin du JSON :***

***of proxy data to estimate pd and lgd and c due diligence requirements to monitor the actions and policies of sellers of receivables or other originators the eba shall submit those draft regulatory technical standards to the commission by 18 january 2019 power is delegated to the commission to supplement this regulation by adopting the regulatory technical standards referred to in the second subparagraph of this paragraph in accordance with articles 10 to 14 of regulation eu no 1093 2010***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 257***

***Tokens XML auditÃ©s : 170***

***Tokens JSON : 244***

***Tokens XML appariÃ©s avant premier Ã©chec : 20***

***Premier token XML non appariÃ© : m***



***Contexte XML :***

***1 for the purposes of subsection 3 and subject to paragraph 2 institutions may measure the maturity of a tranche m t as either 2 for the purposes of paragraph 1 the determination of a tranche maturity m t shall be subject in all cases to a floor of 1 year and a cap of 5 years 3 where an***



***Fin du JSON :***

***maturity of the contract plus the longest maturity of such underlying exposures for revolving exposures the longest contractually possible remaining maturity of the exposure that might be added during the revolving period shall apply 4 the eba shall monitor the range of practices in this area with particular regard to the application of point a of paragraph 1 of this article and shall in accordance with article 16 of regulation eu no 1093 2010 issue guidelines by 31 december 2019***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 259***

***Tokens XML auditÃ©s : 731***

***Tokens JSON : 821***

***Tokens XML appariÃ©s avant premier Ã©chec : 49***

***Premier token XML non appariÃ© : k***



***Contexte XML :***

***article 248 by the applicable risk weight determined as follows in all cases subject to a floor of 15 where k irb is the capital charge of the pool of underlying exposures as defined in article 255 d is the detachment point as determined in accordance with article 256 a is the attachment point as determined in accordance with article***



***Fin du JSON :***

***a derivative to hedge market risks including interest rate or currency risks the institution may attribute to that derivative an inferred risk weight equivalent to the risk weight of the reference position calculated in accordance with this article for the purposes of the first subparagraph the reference position shall be the position that is pari passu in all respects to the derivative or in the absence of such pari passu position the position that is immediately subordinate to the derivative***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 261***

***Tokens XML auditÃ©s : 352***

***Tokens JSON : 422***

***Tokens XML appariÃ©s avant premier Ã©chec : 52***

***Premier token XML non appariÃ© : d***



***Contexte XML :***

***article 248 by the applicable risk weight determined as follows in all cases subject to a floor of 15 where d is the detachment point as determined in accordance with article 256 a is the attachment point as determined in accordance with article 256 k a is a parameter calculated in accordance with paragraph 2 where a 1 p k***



***Fin du JSON :***

***of a derivative to hedge market risks including interest rate or currency risks the institution may attribute to that derivative an inferred risk weight equivalent to the risk weight of the reference position calculated in accordance with this article for the purposes of this paragraph the reference position shall be the position that is pari passu in all respects to the derivative or in the absence of such pari passu position the position that is immediately subordinate to the derivative***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 263***

***Tokens XML auditÃ©s : 424***

***Tokens JSON : 653***

***Tokens XML appariÃ©s avant premier Ã©chec : 121***

***Premier token XML non appariÃ© : m***



***Contexte XML :***

***7 of this article the risk weights set out in table 2 shall apply adjusted as applicable for tranche maturity m t in accordance with article 257 and paragraph 4 of this article and for tranche thickness for non senior tranches in accordance with paragraph 5 of this article 4 in order to determine the risk weight for tranches with***



***Fin du JSON :***

***a derivative to hedge market risks including interest rate or currency risks the institution may attribute to that derivative an inferred risk weight equivalent to the risk weight of the reference position calculated in accordance with this article for the purposes of the first subparagraph the reference position shall be the position that is pari passu in all respects to the derivative or in the absence of such pari passu position the position that is immediately subordinate to the derivative***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 264***

***Tokens XML auditÃ©s : 133***

***Tokens JSON : 244***

***Tokens XML appariÃ©s avant premier Ã©chec : 108***

***Premier token XML non appariÃ© : m***



***Contexte XML :***

***in accordance with article 263 7 risk weights shall be determined in accordance with table 4 adjusted for tranche maturity m t in accordance with article 257 and article 263 4 and for tranche thickness for non senior tranches in accordance with article 263 5***



***Fin du JSON :***

***tranche maturity mt 1 year5 years1 year5 years110 10 15 40 210 15 15 55 315 20 15 70 415 25 25 80 520 30 35 95 630 40 60 135 735 40 95 170 845 55 150 225 955 65 180 255 1070 85 270 345 11120 135 405 500 12135 155 535 655 13170 195 645 740 14225 250 810 855 15280 305 945 945 16340 380 1015 1015 17415 455 1250 1250 all other1250 1250 1250 1250***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 269***

***Tokens XML auditÃ©s : 100***

***Tokens JSON : 136***

***Tokens XML appariÃ©s avant premier Ã©chec : 24***

***Premier token XML non appariÃ© : k***



***Contexte XML :***

***in a re securitisation institutions shall apply the sec sa in accordance with article 261 with the following changes 2 k sa for the underlying securitisation exposures shall be calculated in accordance with subsection 2 3 the maximum capital requirements set out in subsection 4 shall not be applied to re securitisation positions 4 where the pool of underlying exposures***



***Fin du JSON :***

***a risk weight floor of 100 2 ksa for the underlying securitisation exposures shall be calculated in accordance with subsection 2 3 the maximum capital requirements set out in subsection 4 shall not be applied to re securitisation positions 4 where the pool of underlying exposures consists of a mix of securitisation tranches and other types of assets the ka parameter shall be determined as the nominal exposure weighted average of the ka calculated individually for each subset of exposures***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 269A***

***Tokens XML auditÃ©s : 794***

***Tokens JSON : 913***

***Tokens XML appariÃ©s avant premier Ã©chec : 200***

***Premier token XML non appariÃ© : cr***



***Contexte XML :***

***where applicable any additional specific credit risk adjustments institutions shall perform the calculation in accordance with the following formula where cr max the maximum capital requirement in the case of a qualifying traditional npe securitisation rwea irb the sum of risk weighted exposure amounts of the underlying exposures subject to the irb approach el irb the sum of expected loss***



***Fin du JSON :***

***price discount shall be adjusted downwards taking into account the realised losses any reduction in the outstanding amount of the underlying exposures resulting from realised losses shall reduce the non refundable purchase price discount subject to a floor of zero where a discount is structured in such a way that it can be refunded in whole or in part to the originator such discount shall not count as a non refundable purchase price discount for the purposes of this article***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 275***

***Tokens XML auditÃ©s : 202***

***Tokens JSON : 282***

***Tokens XML appariÃ©s avant premier Ã©chec : 74***

***Premier token XML non appariÃ© : where***



***Contexte XML :***

***replacement cost for multiple netting sets that are subject to the same margin agreement in accordance with the following formula where rc the replacement cost i the index that denotes the netting sets that are subject to the single margin agreement cmv i the cmv of netting set i vm ma the sum of the volatility adjusted value of collateral***



***Fin du JSON :***

***as applicable to multiple netting sets on a regular basis to mitigate changes in their cmv andnicamathe sum of the volatility adjusted value of collateral received or posted as applicable to multiple netting sets other than vmma for the purposes of the first subparagraph nicama may be calculated at trade level at netting set level or at the level of all the netting sets to which the margin agreement applies depending on the level at which the margin agreement applies***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 276***

***Tokens XML auditÃ©s : 105***

***Tokens JSON : 367***

***Tokens XML appariÃ©s avant premier Ã©chec : 16***

***Premier token XML non appariÃ© : ma***



***Contexte XML :***

***1 for the purposes of this section institutions shall calculate the collateral amounts of vm vm ma nica and nica ma by applying all the following requirements 2 for the calculation of the volatility adjusted value of collateral posted referred to in point d of paragraph 1 of this article institutions shall replace the formula set***



***Fin du JSON :***

***for the purposes of point d of paragraph 1 institutions shall set the liquidation period relevant for the calculation of the volatility adjusted value of any collateral received or posted in accordance with one of the following time horizons a one year for the netting sets referred to in article 275 1 b the margin period of risk determined in accordance with point b of article 279c 1 for the netting sets referred to in article 275 2 and 3***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 278***

***Tokens XML auditÃ©s : 224***

***Tokens JSON : 276***

***Tokens XML appariÃ©s avant premier Ã©chec : 15***

***Premier token XML non appariÃ© : pfe***



***Contexte XML :***

***1 institutions shall calculate the potential future exposure of a netting set as follows where pfe the potential future exposure a the index that denotes the risk categories included in the calculation of the potential future exposure of the netting set addon a the add on for risk category a calculated in accordance with articles***



***Fin du JSON :***

***z0where floorm 5 y 2 1 floorm aaddon a z cmv nica for the netting sets referred to in article 275 1 cmv vm nica for the netting sets referred to in article 275 2 cmvi nicai for the netting sets referred to in article 275 3 nicaithe net independent collateral amount calculated only for transactions that are included in netting set i nicai shall be calculated at trade level or at netting set level depending on the margin agreement***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 280A***

***Tokens XML auditÃ©s : 264***

***Tokens JSON : 278***

***Tokens XML appariÃ©s avant premier Ã©chec : 25***

***Premier token XML non appariÃ© : addon***



***Contexte XML :***

***article 278 institutions shall calculate the interest rate risk category add on for a given netting set as follows where addon ir the interest rate risk category add on j the index that denotes all the interest rate risk hedging sets established in accordance with point a of article 277a 1 and with article 277a 2 for the netting set***



***Fin du JSON :***

***date of each transaction as determined under point a of article 279b 1 table 2 bucketend date in years 1 0 and 12 1 and 53 5 institutions shall then calculate the effective notional amount of hedging set j in accordance with the following formula where effnotirjthe effective notional amount of hedging set j anddj kthe effective notional amount of bucket k of hedging set j calculated as follows dj kl bucket kriskpositionlwhere lthe index that denotes the risk position***



***------------------------------------------------------------------------------------------------------------------------***

***Article : 280B***

***Tokens XML auditÃ©s : 154***

***Tokens JSON : 158***

***Tokens XML appariÃ©s avant premier Ã©chec : 24***

***Premier token XML non appariÃ© : where***



***Contexte XML :***

***of article 278 institutions shall calculate the foreign exchange risk category add on for a given netting set as follows where addon fx the foreign exchange risk category add on j the index that denotes the foreign exchange risk hedging sets established in accordance with point b of article 277a 1 and with article 277a 2 for the netting set***



***Fin du JSON :***

***set j calculated in accordance with paragraph 2 2 institutions shall calculate the foreign exchange risk category add on for hedging set j as follows addonfxj jsffxeffnotfxjwhere jthe hedging set supervisory factor coefficient of hedging set j determined in accordance with article 280 sffxthe supervisory factor for the foreign exchange risk category with a value equal to 4 effnotfxjthe effective notional amount of hedging set j calculated as follows effnotfxjl hedging set jriskpositionlwhere lthe index that denotes the risk position***



***========================================================================================================================***

***RESUME***

***========================================================================================================================***

***ARTICLE XML brut : 790***

***Articles JSON : 769***

***Articles appariÃ©s : 769***

***Articles conformes : 666***

***Articles non conformes : 103***

***Articles texte vide : 0***



***========================================================================================================================***

***FIN***

***========================================================================================================================***











***Le Test 11b est donc non concluant sur les 103 échecs. Il ne faut surtout pas inscrire « 103 articles perdent du texte ». Le fichier montre 666 passages conformes sur 769, mais une grande partie des échecs visibles se produit précisément sur des variables avec indices ou structures mathématiques volontairement hors périmètre : K\_IRB, M\_T, C\_VA, H\_C, etc.***



***Le second problème du test est plus important encore : notre fonction de filtrage des suppressions cherche CLG.MDFO/CLG.MDFC comme des éléments XML ordinaires. Or, lors de l’audit précédent, nous avions établi qu’il s’agit de processing instructions. Le Test 11b les ignore donc et peut comparer au JSON du texte FORMEX qui est en réalité supprimé. Les échecs sur des numéros de paragraphes comme 2, 3, 4, 6, 10, etc. peuvent venir de là.***



***Il faut refaire ce contrôle avec une méthode qui ne traverse jamais les frontières des éléments volontairement exclus.***



***Test 11c — fidélité par segments textuels sûrs***



***Le principe sera :***



***ARTICLE***

***│***

***├── texte ordinaire ───────────────► testé***

***│***

***├── FORMULA ───────────────────────► frontière / ignorée***

***│***

***├── IND / SUP / SUB ───────────────► frontière / ignorée***

***│***

***├── LIST / QUOT / NOTE ────────────► frontière / ignorée***

***│***

***├── TBL ───────────────────────────► frontière / audité séparément***

***│***

***├── CLG.MDFO ACTION=DELETED***

***│      contenu supprimé ───────────► ignoré***

***│   CLG.MDFC***

***│***

***└── texte ordinaire ───────────────► testé***



***Ainsi on ne demandera jamais à un token K de correspondre à KIRB.***



***Crée :***



***tests\_manual\\test\_11c\_safe\_text\_segments.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11c\_safe\_text\_segments.py > test\_11c\_output.txt 2>\&1***



***puis :***



***powershell -Command "Get-Content test\_11c\_output.txt -Tail 200"***



***et upload test\_11c\_output.txt.***



***Le résultat clé sera cette fois beaucoup plus interprétable. Si nous obtenons par exemple 769/769 articles conformes ou seulement quelques segments résiduels absents, nous pourrons analyser ces derniers individuellement sans être pollués par les formules, indices, listes, quotations ou suppressions consolidées.***









***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_11c\_safe\_text\_segments.py > test\_11c\_output.txt 2>\&1***



***(.venv) C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc>powershell -Command "Get-Content test\_11c\_output.txt -Tail 200"***

***========================================================================================================================***

***AUDIT DU TEXTE ORDINAIRE PAR SEGMENTS SURS***

***========================================================================================================================***

***XML : C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\xml\\CL2013R0575EN0210010.0001.xml***

***JSON: C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\data\\input\\02013R0575-20260626\\json\\02013R0575-20260626.json***



***ARTICLE XML brut : 790***

***Articles JSON : 769***



***========================================================================================================================***

***PROCESSING INSTRUCTIONS***

***========================================================================================================================***

***CLG.MDFO                       1096***

***CLG.MDFC                       1096***

***PAGE                           894***



***========================================================================================================================***

***RESULTATS***

***========================================================================================================================***

***Articles appariÃ©s : 769***

***Articles entiÃ¨rement conformes : 769***

***Articles avec au moins un segment absent : 0***

***Articles sans segment testable : 0***



***Segments/runs sÃ»rs : 2663***

***FenÃªtres testÃ©es : 9174***

***FenÃªtres retrouvÃ©es : 9174***

***FenÃªtres absentes : 0***

***Taux fenÃªtres retrouvÃ©es : 100.0000 %***



***Tokens testÃ©s : 168333***

***Tokens non testÃ©s car segment trop court : 1483***



***========================================================================================================================***

***DETAIL DES SEGMENTS ABSENTS***

***========================================================================================================================***

***Aucun segment absent.***



***========================================================================================================================***

***RESUME***

***========================================================================================================================***

***ARTICLE XML brut : 790***

***Articles JSON : 769***

***Articles appariÃ©s : 769***

***Articles conformes : 769***

***Articles non conformes : 0***

***FenÃªtres testÃ©es : 9174***

***FenÃªtres retrouvÃ©es : 9174***

***FenÃªtres absentes : 0***



***========================================================================================================================***

***FIN***

***========================================================================================================================***









***Le Test 11c est décisif : le corps textuel ordinaire des 769 articles est préservé à 100 % dans le périmètre fonctionnel retenu.***



***Les chiffres sont nets :***



***Articles appariés                : 769***

***Articles entièrement conformes   : 769***

***Articles non conformes           : 0***

***Segments sûrs                    : 2663***

***Fenêtres testées                 : 9174***

***Fenêtres retrouvées              : 9174***

***Fenêtres absentes                : 0***

***Taux de préservation             : 100.0000 %***

***Tokens testés                    : 168333***



***Le test gère aussi correctement les processing instructions de consolidation :***



***CLG.MDFO : 1096***

***CLG.MDFC : 1096***

***PAGE     : 894***



***Donc il évite précisément les faux positifs du Test 11b liés aux zones DELETED et aux structures volontairement exclues.***



***La conclusion à retenir est désormais :***



***Aucune perte de texte normatif ordinaire n’a été détectée dans les 769 articles autonomes du CRR consolidé, hors catégories volontairement exclues ou auditées séparément.***



***Le résultat précédent 666 conformes / 103 non conformes du Test 11b doit donc être classé comme artefact du harness de test, pas comme défaut EKB\_rpc.***



***À ce stade, le bilan du parser XML→JSON devient beaucoup plus clair :***



***VALIDÉ***

***├── 769 articles autonomes correctement réconciliés***

***├── numéros d'article : 100 %***

***├── titres d'article : 100 %***

***├── CELEX / source / OJ : 100 %***

***├── hiérarchie juridique : 100 %***

***└── texte normatif ordinaire : 100 %***





***EXPLIQUÉ / ACCEPTÉ***

***├── 17 articles supprimés → exclusion selon consolidation***

***├── 4 articles imbriqués → texte conservé dans Article 520***

***├── FORMULA → exclusion volontaire***

***├── INCL.ELEMENT / TIF → exclusion volontaire***

***├── listes / notes / quotations / indices / exposants → exclusion volontaire***

***└── considérants → absents du package FORMEX consolidé***





***PROBLÈMES RESTANTS***

***├── CONS.ANNEX → contenu substantiel absent du JSON***

***└── TBL dans les articles → texte présent mais structure tabulaire perdue***



***Les deux sujets encore réellement ouverts sont donc maintenant les annexes et les tableaux.***



***Je te propose de faire ensuite un test très ciblé sur les 77 tableaux situés dans des articles, pour mesurer non plus simplement quelques exemples, mais combien de tableaux conservent intégralement leur contenu lexical dans le JSON. Cela permettra de savoir si le problème des tableaux est uniquement structurel ou s’il existe aussi des pertes textuelles.***











***les tableaux sont aussi exclus***

***Memory updated***



***C’est noté : les tableaux sont eux aussi volontairement hors périmètre fonctionnel d’EKB\_rpc.***



***Je reclasserai donc les Tests 08a/08b ainsi :***



***TBL / ROW / CELL / ROWSPAN / COLSPAN***

***→ comportement observé : aplatissement***

***→ mais exclusion volontaire***

***→ donc pas une anomalie fonctionnelle à corriger***



***À ce stade, les exclusions volontaires couvrent désormais :***



***- tableaux***

***- formules***

***- images / TIF / INCL.ELEMENT***

***- listes***

***- notes / footnotes***

***- citations / quotations***

***- indices / exposants***

***- autres micro-structures de mise en forme***



***Le seul écart substantiel encore confirmé et non déclaré hors périmètre dans le parser XML→JSON est donc l’omission des CONS.ANNEX.***



***Si les annexes doivent bien être conservées, c’est maintenant le principal point restant du Stage 3.***









***"""""""""""***



***les annexes sont aussi exclus volontairement mais met cela dans les remarques. tout ce qui manquent, explique les conséquences potentielles pour le LLM***



***"""""""""""***







***Oui. Les annexes CONS.ANNEX sont désormais elles aussi classées comme exclusion volontaire, et non comme anomalie EKB\_rpc.***



***Je vais également faire évoluer les remarques : pour chaque contenu absent, aplati ou volontairement exclu, j’ajouterai systématiquement une section « Conséquences potentielles pour le LLM / RAG ». L’idée est importante : une exclusion peut être parfaitement conforme au besoin EKB\_rpc tout en créant un risque pour un LLM qui ne sait pas que son corpus est incomplet.***









***/!\\***



***Il y a surtout une conséquence architecturale importante pour ton futur RAG : le LLM ne doit jamais confondre “tout ce qui existe dans le JSON” avec “tout ce qui existe dans le règlement”.***



***Je vais donc également consigner dans les remarques une recommandation de gouvernance : exposer explicitement le contrat de corpus EKB\_rpc, par exemple avec des métadonnées conceptuellement proches de :***



***{***

&#x20; ***"content\_scope": "articles\_plain\_text",***

&#x20; ***"excluded\_structures": \[***

&#x20;   ***"annexes",***

&#x20;   ***"tables",***

&#x20;   ***"formulas",***

&#x20;   ***"images",***

&#x20;   ***"lists",***

&#x20;   ***"footnotes",***

&#x20;   ***"quotations",***

&#x20;   ***"subscripts\_superscripts"***

&#x20; ***],***

&#x20; ***"recitals\_available": false,***

&#x20; ***"historical\_versions\_included": false***

***}***



***Le nom exact des champs sera à arbitrer plus tard, mais le principe est puissant : quand le LLM reçoit un contexte EKB\_rpc, il peut savoir ce qu’il n’a pas.***



***Cela permettrait notamment au système de répondre :***



***« Sur la base des articles présents dans le corpus… »***



***plutôt que :***



***« Le règlement prévoit exhaustivement que… »***



***lorsqu’une réponse peut dépendre d’une annexe ou d’une autre structure volontairement absente.***

































***==============================================================================================================***



***/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\***



***Memories updated***



***Le Test 12c ferme très bien le périmètre : 52 zones DELETED, seulement 3 avec modification imbriquée, et exactement 2 contaminations JSON : 092A et 510.***



***Et nous avons maintenant la cause technique dans xml\_parser.py. GenericTag fait essentiellement :***



***is\_to\_delete = False***





***for tag in soup.contents:***

&#x20;   ***if isinstance(tag, ProcessingInstruction):***

&#x20;       ***is\_to\_delete = 'ACTION="DELETED"' in str(tag)***

&#x20;   ***elif not is\_to\_delete:***

&#x20;       ***self.tab\_tag.append(GenericTag(tag, self.level))***



***Le problème est que is\_to\_delete n’est pas un état imbriqué. Exemple réel :***



***DELETED parent***

&#x20;   ***↓ is\_to\_delete = True***





&#x20;   ***REPLACED imbriqué***

&#x20;       ***↓ is\_to\_delete = False   ❌***





&#x20;       ***ancien texte***

&#x20;       ***↓ est de nouveau ajouté au JSON***



***La fermeture du REPLACED maintient également False, alors que le parser est toujours physiquement dans le bloc DELETED extérieur. Article.\_\_init\_\_ emploie la même logique booléenne.***



***La cause est donc désormais confirmée au niveau du code, pas seulement supposée.***



***Pour verrouiller ce défaut avant toute modification, je te propose un dernier petit test unitaire de reproduction.***



***Test 12d — reproduction minimale de GenericTag***



***Crée :***



***tests\_manual\\test\_12d\_generictag\_deleted\_state.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_12d\_generictag\_deleted\_state.py > test\_12d\_output.txt 2>\&1***



***et :***



***type test\_12d\_output.txt***



***Je m’attends à ce que le cas 1 fonctionne correctement, mais que le cas 2 donne quelque chose conceptuellement proche de :***



***ACTIVE\_A***

***LEAK\_REPLACED***

***DELETED\_AFTER***

***ACTIVE\_B***



***Ce serait la reproduction minimale exacte du mécanisme observé sur 92A et 510.***



***Après 12d, nous aurons une chaîne de preuve particulièrement solide :***



***Test 12a***

&#x20;   ***→ détection statistique***





***Test 12b***

&#x20;   ***→ confirmation sur 92A / 510***





***Test 12c***

&#x20;   ***→ périmètre global : 2 articles***





***inspection xml\_parser.py***

&#x20;   ***→ cause technique identifiée***





***Test 12d***

&#x20;   ***→ reproduction unitaire minimale***



***Ensuite, sans encore modifier le code, nous pourrons définir le correctif minimal attendu : probablement remplacer le booléen par un état imbriqué/pile où un DELETED ancêtre reste prioritaire jusqu’à sa fermeture ID/IDREF correspondante. C’est ce comportement qu’il faudra ensuite protéger par un test de non-régression.***







***C’est simplement un problème d’import dans notre test 12d, pas un problème d’EKB\_rpc.***



***Le log s’arrête ici :***



***ModuleNotFoundError: No module named 'xml\_parser'***



***Dans ton projet, xml\_parser.py se trouve dans le package modules. Le main.py d’EKB\_rpc l’importe d’ailleurs ainsi :***



***import modules.xml\_parser as xml\_parser***



***Correction du Test 12d***



***Dans :***



***tests\_manual\\test\_12d\_generictag\_deleted\_state.py***



***Correction du Test 12d***



***Dans :***



***tests\_manual\\test\_12d\_generictag\_deleted\_state.py***



***remplace simplement :***



***import xml\_parser***



***par :***



***import modules.xml\_parser as xml\_parser***



***Le début du fichier doit donc être :***



***from pathlib import Path***

***import sys***





***from bs4 import BeautifulSoup, ProcessingInstruction***









***PROJECT\_ROOT = Path(\_\_file\_\_).resolve().parents\[1]***

***sys.path.insert(0, str(PROJECT\_ROOT))***





***import modules.xml\_parser as xml\_parser***







***Le Test 12d confirme définitivement le défaut de logique dans GenericTag.***



***Le contrôle positif fonctionne :***



***CAS 1 - DELETED simple***





***ACTIVE\_A   : présent***

***DELETED\_A  : absent***

***ACTIVE\_B   : présent***



***Mais les deux cas imbriqués reproduisent exactement le problème :***



***CAS 2 - DELETED > REPLACED***





***DELETED\_BEFORE : absent      ✅***

***LEAK\_REPLACED  : présent     ❌***

***DELETED\_AFTER  : présent     ❌***



***et :***



***CAS 3 - DELETED > INSERTED***





***DELETED\_BEFORE : absent      ✅***

***LEAK\_INSERTED  : présent     ❌***

***DELETED\_AFTER  : présent     ❌***



***Le point le plus révélateur est DELETED\_AFTER=True. Ce n’est pas uniquement le contenu du REPLACED/INSERTED imbriqué qui fuit : tout le reste du bloc parent DELETED recommence à être émis jusqu’à sa fermeture.***



***La séquence réelle est donc :***



***DELETED parent***

&#x20;   ***↓***

***is\_to\_delete = True***





***texte supprimé avant***

&#x20;   ***↓***

***correctement ignoré***





***REPLACED / INSERTED imbriqué***

&#x20;   ***↓***

***is\_to\_delete = False          ← BUG***





***texte imbriqué***

&#x20;   ***↓***

***émis ❌***





***fermeture du bloc imbriqué***

&#x20;   ***↓***

***is\_to\_delete reste False***





***texte restant du DELETED parent***

&#x20;   ***↓***

***émis ❌***





***fermeture du DELETED parent***



***Le modèle booléen n’est donc pas capable de représenter un état imbriqué.***



***Conclusion technique désormais établie***



***Nous avons maintenant cinq niveaux de preuve concordants :***



***12a  → détection de candidats dans le CRR***

***12b  → confirmation juridique sur 92A et 510***

***12c  → problème limité à 2 contaminations réelles sur ce CRR***

***code → booléen non imbriqué identifié comme cause***

***12d  → reproduction minimale indépendante du CRR***



***À ce stade, il n’y a plus de doute sur l’existence du bug.***



***Et son impact LLM/RAG est bien P0 : un texte supprimé peut être indexé comme s’il appartenait à la version consolidée courante.***



***Avant de modifier xml\_parser.py, je voudrais néanmoins faire une dernière vérification très utile : identifier le troisième DELETED > REPLACED réel du CRR qui, lui, ne fuit pas. C’est notre contrôle négatif.***



***Cela permettra de comprendre pourquoi :***



***3 DELETED avec modification imbriquée***

***├── 92A  → fuite***

***├── 510  → fuite***

***└── ???  → pas de fuite***

***Test 12e — identifier le troisième cas***



***Crée :***



***tests\_manual\\test\_12e\_nested\_deleted\_negative\_control.py***







***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_12e\_nested\_deleted\_negative\_control.py > test\_12e\_output.txt 2>\&1***



***et :***



***type test\_12e\_output.txt***



***Ce test devrait produire exactement trois cas et nous révéler le troisième.***



***Après 12e, on pourra arrêter l’investigation empirique de ce bug et passer à la conception du correctif minimal.***



***Le comportement cible sera alors très simple à formaliser :***



***tant qu'un DELETED ancêtre est ouvert***

&#x20;       ***↓***

***aucun texte descendant ne doit être émis***

&#x20;       ***↓***

***même si REPLACED ou INSERTED s'ouvre à l'intérieur***



***Autrement dit, l’état de suppression doit être une propriété de la pile des modifications ouvertes, et non de la dernière PI rencontrée.***









***Le Test 12e est très utile : il montre que le troisième cas n’est pas réellement un contre-exemple au bug.***



***Sur les trois DELETED > REPLACED du CRR, 92A fuit, 510 fuit, et 325AX ne ressort pas parce que son contenu imbriqué est Table 11, donc précisément une structure tabulaire que tu as déclarée hors périmètre.***



***Autrement dit, pour les cas portant du texte ordinaire dans le scope du LLM, nous avons actuellement :***



***DELETED > REPLACED***

***├── Article 92A  → fuite     ❌***

***├── Article 510  → fuite     ❌***

***└── Article 325AX → tableau hors scope***



***Donc, sur les 2 cas textuels observés, 2/2 fuient. Ce n’est pas une preuve statistique universelle, mais combiné au Test 12d qui reproduit indépendamment DELETED > REPLACED et DELETED > INSERTED, le mécanisme est suffisamment démontré.***



***Il y a maintenant un deuxième point dans Division qu’il faut absolument tester avant de concevoir le correctif. Le code actuel protège les articles directs avec :***



***elif tag.name == "article" and not is\_to\_delete:***

&#x20;   ***self.tab\_tag.append(Article(tag, level + 1))***



***mais les divisions enfants sont ajoutées sans vérifier is\_to\_delete :***



***elif tag.name == "division":***

&#x20;   ***self.tab\_tag.append(Division(tag, level + 1))***



***Donc un scénario comme :***



***DELETED***

***└── DIVISION***

&#x20;   ***└── ARTICLE***



***pourrait faire réapparaître un article entier alors même que la division parente est supprimée.***



***Test 12f — suppression d’une division complète***



***Crée :***



***tests\_manual\\test\_12f\_deleted\_division\_state.py***



***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_12f\_deleted\_division\_state.py > test\_12f\_output.txt 2>\&1***



***puis :***



***type test\_12f\_output.txt***



***Je m’attends particulièrement à ceci :***



***CAS 1***

***002 supprimé présent : False   ✅***





***CAS 2***

***011 division supprimée : True  ❌***





***CAS 3***

***020 division supprimée : True  ❌***

***021 article supprimé   : False ✅***

***022 actif présent      : True  ✅***



***Si c’est confirmé, nous aurons deux défauts complémentaires dans le même mécanisme de consolidation : le booléen is\_to\_delete ne gère pas les modifications imbriquées dans GenericTag/Article, et Division ne respecte même pas cet état lorsqu’il rencontre une sous-division.***











***Le Test 12f confirme exactement le deuxième bug que nous soupçonnions.***



***Le comportement est maintenant établi :***



***ARTICLE direct dans DELETED***

***→ correctement supprimé ✅***





***DIVISION dans DELETED***

***└── ARTICLE***

&#x20;   ***→ la DIVISION est quand même parsée***

&#x20;   ***→ l'ARTICLE réapparaît ❌***



***Le fichier le montre clairement : l’article 002 est bien absent dans le cas direct, mais 011 et 020, placés dans une sous-division supprimée, sont quand même dumpés.***



***On a donc désormais deux défauts distincts dans la gestion des suppressions FORMEX :***



***Défaut A — état imbriqué***

***DELETED***

***└── REPLACED / INSERTED***

&#x20;   ***→ réactivation prématurée du texte***

&#x20;   ***→ confirmé par 92A, 510 et Test 12d***





***Défaut B — Division***

***DELETED***

***└── DIVISION***

&#x20;   ***└── ARTICLE***

&#x20;       ***→ Division parsée malgré DELETED***

&#x20;       ***→ confirmé par Test 12f***



***Pour un LLM, le second est potentiellement encore plus dangereux : il peut faire réapparaître un article entier appartenant à une structure supprimée, avec son numéro, son titre, sa hiérarchie et son texte.***



***La prochaine étape doit donc mesurer si ce deuxième bug existe réellement dans le CRR, comme nous l’avons fait pour 92A et 510.***



***Test 12g — impact réel des DIVISION supprimées dans le CRR***



***Crée :***



***tests\_manual\\test\_12g\_deleted\_divisions\_real\_impact.py***



***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_12g\_deleted\_divisions\_real\_impact.py > test\_12g\_output.txt 2>\&1***



***puis :***



***type test\_12g\_output.txt***

***Interprétation***



***Deux résultats sont possibles.***



***Si nous obtenons :***



***Zones DELETED contenant une DIVISION : 0***



***alors le bug de Division est réel dans le code, mais il ne se matérialise pas dans ce CRR précis.***



***Si nous obtenons par exemple :***



***Zones DELETED contenant une DIVISION : X***

***Articles présents JSON : Y***



***avec Y > 0, alors nous aurons identifié d’autres contaminations réelles du corpus courant, potentiellement des articles entiers.***



***Après ce Test 12g, je pense que nous aurons suffisamment caractérisé la gestion des suppressions pour passer à la phase RED → correctif minimal → non-régression, sans continuer à multiplier les diagnostics.***





















***Le Test 12g change sensiblement notre bilan : nous avons découvert des articles entiers supprimés qui restent dans le JSON.***



***Le fichier affiche 15 cas parce que certaines zones sont rescannées depuis plusieurs DIVISION ancêtres, mais après déduplication il n’y a que 5 zones DELETED distinctes, contenant 25 articles uniques, et les 25 sont présents dans le JSON.***



***Ces cinq groupes sont :***



***32019R0876 / AR:1;PT:49***

***→ Articles 99, 100, 101***





***32024R1623 / AR:1;PT:91***

***→ Article 165***





***32024R1623 / AR:1;PT:108***

***→ Articles 186, 187, 188***





***32024R1623 / AR:1;PT:144***

***→ Articles 240, 241***





***32024R1623 / AR:1;PT:196***

***→ Articles 362 à 377***



***Et cette fois la vérification juridique officielle confirme que ces structures ont réellement été supprimées. Le règlement 2019/876 prévoit à son point 49 que le chapitre 2 du titre I de la troisième partie est supprimé. Le règlement 2024/1623 supprime explicitement la sous-section contenant l’article 165, celle contenant les articles 186–188, la section contenant 240–241 et le chapitre 5 contenant 362–377.***



***Donc le statut n’est plus :***



***CONTAMINATION POTENTIELLE***



***mais :***



***CONTAMINATION CONFIRMÉE***

***Il faut corriger une conclusion antérieure***



***Nous avions jusque-là :***



***790 ARTICLE XML***

***- 17 supprimés***

***- 4 imbriqués en quotation***

***= 769 articles autonomes***



***Ce calcul était incomplet, parce que les 17 correspondaient aux articles directement entourés par une suppression. Nous n’avions pas encore détecté les articles placés dans une DIVISION entière supprimée.***



***La nouvelle hypothèse, à vérifier mécaniquement, devient :***



***790 ARTICLE XML***

***- 17 supprimés directement***

***- 25 supprimés via DIVISION***

***- 4 articles imbriqués en quotation***

***= 744 articles autonomes actifs***



***Le JSON actuel contient :***



***769 objets article***

***=***

***744 articles actifs probables***

***+***

***25 articles entièrement supprimés qui ont fui***



***À cela s’ajoutent les deux contaminations partielles déjà prouvées :***



***Article 92A → §3 supprimé encore présent***

***Article 510 → §8 supprimé encore présent***



***Donc, pour le LLM, le problème réel est plus important que ce que nous pensions : au moins 25 articles obsolètes complets + 2 articles actifs contaminés par une ancienne rédaction.***



***Les Tests 10c, 11a et 11c ne deviennent pas faux. Ils prouvent toujours que le parser transforme fidèlement ce qu’il a sélectionné. En revanche, ils ne prouvent plus que les 769 éléments sélectionnés représentent exclusivement le droit en vigueur.***



***Autrement dit :***



***fidélité de transformation     ✅***

***sélection juridiquement active ❌***

***Test 12h — établir définitivement les 744 articles actifs***



***Avant de toucher au parser, faisons un comptage global indépendant qui tient compte de toutes les zones DELETED, qu’elles entourent directement un article ou une division.***



***Crée :***



***tests\_manual\\test\_12h\_global\_article\_legal\_state.py***







***/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\/!\\***





***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_12h\_global\_article\_legal\_state.py > test\_12h\_output.txt 2>\&1***



***puis :***



***type test\_12h\_output.txt***

***Ce que nous cherchons***



***Si nous obtenons exactement :***



***ARTICLE XML                      : 790***

***Articles autonomes actifs       : 744***

***Articles entièrement DELETED    : 42***

***Articles imbriqués               : 4***





***DELETED présents JSON            : 25***

***DELETED absents JSON             : 17***





***Actifs présents JSON             : 744***

***Actifs absents JSON              : 0***



***alors nous aurons enfin le vrai bilan juridique des articles du CRR.***



***Et ce sera une conclusion très importante pour les remarques LLM :***



***Le parser ne perd pas le texte actif sélectionné, mais sa logique de consolidation peut sélectionner et indexer des structures juridiquement supprimées. Pour un RAG réglementaire, la maîtrise de l’état juridique des fragments est donc aussi importante que la fidélité textuelle elle-même.***









***Le Test 12h nous donne maintenant le vrai bilan de référence pour ce CRR :***



***790 ARTICLE XML***

***├── 737 articles autonomes actifs***

***├── 49 articles entièrement DELETED***

***│   ├── 17 correctement absents du JSON***

***│   └── 32 présents à tort dans le JSON ❌***

***└── 4 articles imbriqués 50A–50D***





***JSON actuel = 769 articles***

&#x20;           ***= 737 actifs***

&#x20;           ***+ 32 DELETED/stale***



***Il n’y a aucun article actif manquant et aucun objet JSON non classé.***



***Les sept contaminations supplémentaires sont 404 à 410. Ce résultat est juridiquement cohérent : le règlement (UE) 2017/2401 supprime explicitement toute la Part Five du CRR et s’applique depuis le 1er janvier 2019.***



***Il faut donc remplacer définitivement notre ancienne hypothèse 744 actifs / 25 stale par :***



***737 actifs / 32 articles entièrement stale***



***À ces 32 articles entiers s’ajoutent les deux articles actifs déjà contaminés par des passages supprimés :***



***92A → paragraphe 3 supprimé présent***

***510 → paragraphe 8 supprimé présent***



***Donc pour le LLM, au moins 34 objets article du JSON présentent une contamination juridique : 32 entièrement obsolètes + 2 partiellement contaminés. C’est bien un P0 pour un RAG réglementaire.***



***À ce stade, je pense qu’on peut arrêter l’investigation exploratoire de cette famille de défauts. Nous avons suffisamment de preuves pour passer proprement à la phase RED.***



***Test 13a — tests RED de non-régression***



***On ne corrige toujours pas xml\_parser.py. On écrit d’abord le comportement attendu.***



***Crée :***



***tests\_manual\\test\_13a\_deleted\_state\_red.py***





***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_13a\_deleted\_state\_red.py > test\_13a\_output.txt 2>\&1***



***Puis :***



***type test\_13a\_output.txt***



***Sur le code actuel, je m’attends à plusieurs FAIL, notamment :***



***FAIL : REPLACED imbriqué reste supprimé***

***FAIL : suppression reste active après fermeture du REPLACED***

***FAIL : INSERTED imbriqué dans DELETED reste supprimé***

***FAIL : suppression reste active après fermeture du INSERTED***

***FAIL : article d'une DIVISION DELETED supprimé***





***STATUT GLOBAL : RED***



***Ce sera exactement ce que nous voulons : un test RED stable avant tout changement fonctionnel.***



***Ensuite seulement, on pourra examiner ensemble le correctif minimal — probablement une petite abstraction commune de gestion des PI avec une pile d’états ouverts — sans toucher au reste du comportement du parser.***





***Le Test 13a est parfaitement RED : les cinq échecs sont exactement ceux attendus, tandis que les garde-fous déjà corrects restent PASS.***



***Le code source confirme les deux causes : GenericTag et Article remplacent l’état courant par un simple booléen à chaque ProcessingInstruction, tandis que Division applique not is\_to\_delete aux articles mais pas aux sous-divisions.***



***Je ne modifierais toutefois pas encore xml\_parser.py. Il manque deux petits tests RED avant le patch, parce que le même mécanisme existe à deux endroits que 13a ne verrouille pas directement :***



***Article lui-même — c’est précisément le chemin qui a contaminé 92A et 510.***

***RegDocument — il parcourt directement ENACTING.TERMS et ajoute DIVISION/ARTICLE sans gérer les PI ; une suppression structurelle située à ce niveau pourrait donc aussi fuiter.***

***Test 13b — compléter le contrat RED***



***Crée :***



***tests\_manual\\test\_13b\_deleted\_state\_article\_document\_red.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_13b\_deleted\_state\_article\_document\_red.py > test\_13b\_output.txt 2>\&1***



***puis :***



***type test\_13b\_output.txt***

***Ce que j’attends***



***Nous devrions probablement obtenir quatre nouveaux échecs importants :***



***FAIL : Article ne réactive pas REPLACED dans DELETED***

***FAIL : Article reste supprimé après fermeture REPLACED***





***FAIL : PI PAGE ne doit pas désactiver DELETED***





***FAIL : RegDocument filtre article DELETED***

***FAIL : RegDocument filtre DIVISION DELETED***



***Donc possiblement 5 FAIL, selon exactement comment BeautifulSoup présente les PI au niveau RegDocument.***



***Le test PAGE est particulièrement intéressant : le code actuel exécute son affectation sur toute ProcessingInstruction, pas uniquement CLG.MDFO/CLG.MDFC. Or nous avons déjà vu dans le FORMEX réel des PI PAGE; si une telle PI apparaît au milieu d’un DELETED, elle peut potentiellement remettre le booléen à False.***



***Une fois 13b exécuté, nous aurons le contrat RED complet pour les quatre niveaux concernés :***



***GenericTag   → suppression imbriquée***

***Article      → suppression imbriquée***

***Division     → structure enfant supprimée***

***RegDocument  → suppression au niveau ENACTING.TERMS***



***Ensuite, je te donnerai le correctif minimal exact de modules\\xml\_parser.py, avec une seule petite mécanique commune d’état CLG.MDFO/CLG.MDFC, puis nous ferons dans cet ordre :***



***13a → doit devenir GREEN***

***13b → doit devenir GREEN***

***12h → JSON doit passer de 769 à 737 articles***

***12a/12b → 92A et 510 ne doivent plus contenir les passages supprimés***

***11c → les 737 articles actifs doivent rester fidèles***

***10c/11a → hiérarchie et métadonnées actives doivent rester conformes***



***C’est le bon point pour corriger : nous aurons alors un patch petit, explicable et entièrement couvert par des tests avant/après.***



***"""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""***









***ne corrige rien pour le moment, met tout dans les remarques avec le max de détails avec les exemples etc pour pouvoir illustrer facilment les choses et ensuite donne le correctif aussi dans les remarques.***



***C’est fait, et aucun correctif n’a été appliqué au code EKB\_rpc. J’ai uniquement consolidé les remarques et documenté le correctif proposé comme NON APPLIQUÉ.***



***J’ai intégré en détail les résultats jusqu’au Test 13b, qui confirme bien les 5 échecs RED supplémentaires au niveau Article, PI PAGE et RegDocument.***



***Le registre contient maintenant notamment : la réconciliation définitive 790 = 737 actifs + 49 DELETED + 4 imbriqués, les 32 articles entièrement supprimés encore présents, les contaminations partielles de 92A et 510, le total minimal de 34 objets juridiquement contaminés, les reproductions unitaires, les causes techniques GenericTag / Article / Division / RegDocument, les limites des anciens harnais, toutes les exclusions volontaires avec conséquences LLM/RAG, ainsi que le plan complet de validation après un éventuel correctif.***



***J’ai aussi ajouté R-070 — Correctif proposé pour la gestion DELETED — NON APPLIQUÉ, avec la logique proposée en code : pile CLG.MDFO/CLG.MDFC, appariement ID/IDREF, règle suppressed, neutralité des PI PAGE, et exemples de modification pour GenericTag, Article, Division et RegDocument. Les critères RED→GREEN et le plan de non-régression sont documentés en R-071/R-072.***



***Les anciennes remarques sur annexes, tableaux, formules, images, listes, notes, quotations, indices/exposants ont également été reclassées comme exclusions volontaires, et non comme bugs à corriger.***



***J’ai généré les deux versions mises à jour et vérifié visuellement le DOCX page par page après rendu :***



***REMARQUES\_EKB\_RPC\_MAJ\_2026-08-14.md***

***REMARQUES\_EKB\_RPC\_MAJ\_2026-08-14.docx***



***Le DOCX fait 27 pages et inclut également le correctif proposé sous forme de code lisible, tout en conservant explicitement la règle : ne pas appliquer avant accord.***



























***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*TESTS CHUNKING \*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****



***parfait, continuons***



***On continue donc avec le Stage 4 — chunking, toujours sans corriger le parser.***



***Le premier test va répondre à une question essentielle : qu’est-ce que le chunking fait exactement au JSON actuel ? Le code découpe chaque doc\["text"] avec RecursiveCharacterTextSplitter, chunk\_size=1000, chunk\_overlap=200, puis recopie toutes les métadonnées de l’article en ajoutant chunk\_index.***



***Comme le JSON actuel contient encore les contaminations DELETED, nous allons aussi mesurer combien de chunks RAG elles génèrent. C’est important : Stage 4 peut amplifier le défaut de Stage 3 en transformant 32 articles obsolètes en beaucoup plus de fragments indexables.***



***Test 14a — intégrité et profil du chunking réel***



***Crée :***



***tests\_manual\\test\_14a\_chunking\_integrity.py***



***Puis exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_14a\_chunking\_integrity.py > test\_14a\_output.txt 2>\&1***



***et :***



***type test\_14a\_output.txt***



***ou, si le résultat est long :***



***powershell -Command "Get-Content test\_14a\_output.txt -Tail 250"***



***Puis upload test\_14a\_output.txt.***



***Ce que ce test va nous permettre de trancher***



***Nous allons séparer plusieurs sujets qui ne doivent pas être confondus.***



***D’abord, la fidélité mécanique du chunking :***



***article JSON***

&#x20;  ***↓***

***chunk 0***

***chunk 1***

***chunk 2***

***...***



***Nous voulons idéalement :***



***0 chunk > 1000 caractères***

***0 erreur text\_length***

***0 perte de metadata***

***chunk\_index = 0..N-1***

***0 mutation du document source***

***0 fenêtre textuelle perdue***



***Ensuite, nous allons mesurer le recouvrement réel. chunk\_overlap=200 est un paramètre demandé au splitter, mais cela ne signifie pas nécessairement que chaque paire de chunks possède exactement 200 caractères identiques. Le test nous donnera la distribution empirique.***



***Enfin, le point le plus important pour le futur RAG : l’amplification du défaut Stage 3.***



***Par exemple, si les 32 articles entièrement DELETED produisent 100 chunks, le problème passe conceptuellement de :***



***32 articles stale***



***à :***



***100 unités de retrieval stale***



***et un moteur vectoriel peut remonter chacune d’elles indépendamment.***



***Même chose pour 92A et 510 : nous saurons dans quel chunk\_index exactement se trouve l’ancienne disposition supprimée.***



***On garde bien la règle actuelle : aucune correction de code. Les nouveaux résultats seront ajoutés aux remarques lors de notre prochaine consolidation.***













***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****



***Le Test 14a est exploitable, mais deux compteurs du harnais ne doivent pas encore être interprétés comme des bugs du chunker.***



***Le bilan fiable est le suivant : le JSON contient 769 vrais articles + 1 préambule synthétique vide. Le test a classé ce préambule comme article parce que son Article\_number vaut PREAMBLE:...; il produit naturellement 0 chunk. Les 769 articles produisent 3 133 chunks, tous ≤ 999 caractères, avec text\_length correct, chunk\_index correct, aucune mutation de la source et aucun chunk dont le texte serait étranger à l’article source. Le code confirme que chaque chunk est construit directement à partir de split\_text(doc\["text"]) et hérite des métadonnées via {\*\*doc\["metadata"], "chunk\_index": i}.***



***En revanche, deux résultats demandent un diagnostic avant conclusion : 3133 erreurs metadata est suspect puisque cela fait exactement une anomalie par chunk, alors que l’implémentation recopie littéralement les métadonnées ; cela ressemble fortement à un problème de comparaison du harnais, par exemple une valeur spéciale de type NaN. Et les 511 articles avec fenêtres lexicales manquantes ne signifient pas que 511 articles perdent du texte : le test exige qu’une fenêtre de 12 tokens soit entièrement contenue dans un chunk. Une fenêtre traversant une frontière entre deux chunks sera signalée même si chaque mot existe bien dans les chunks.***



***Le résultat réellement préoccupant pour le RAG est déjà confirmé : les 32 articles entièrement supprimés deviennent 102 unités de retrieval stale, soit 3,2557 % des chunks. De plus, 92A §3 supprimé se retrouve dans chunk\_index=2, et l’ancien §8 de l’article 510 dans chunk\_index=10. Autrement dit, Stage 4 n’est pas la cause de la contamination, mais il la multiplie et la rend directement récupérable par le moteur RAG.***



***Autre correction importante : l’affichage CELEX : None dans les exemples n’établit aucune absence de CELEX. Le JSON utilise la clé celex en minuscules ; le harnais cherchait CELEX. Les métadonnées observées précédemment contiennent bien celex sur les objets JSON.***



***Passons donc au Test 14b, uniquement diagnostic, toujours sans modification du code.***



***Crée :***



***tests\_manual\\test\_14b\_chunking\_boundaries\_metadata.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_14b\_chunking\_boundaries\_metadata.py > test\_14b\_output.txt 2>\&1***



***puis :***



***type test\_14b\_output.txt***



***ou, si nécessaire :***



***powershell -Command "Get-Content test\_14b\_output.txt -Tail 300"***



***Ce Test 14b devrait nous permettre de distinguer clairement trois notions :***



***1. Perte de contenu***

&#x20;  ***→ un token/source disparaît réellement***





***2. Fragmentation de contexte***

&#x20;  ***→ le texte existe, mais une phrase / séquence est coupée***

&#x20;    ***entre deux chunks***





***3. Recouvrement effectif***

&#x20;  ***→ quantité de contexte réellement répétée entre***

&#x20;    ***deux chunks adjacents***



***C’est particulièrement important pour le LLM : un corpus peut être textuellement exhaustif tout en étant mal chunké pour le retrieval. C’est maintenant cette deuxième dimension que nous allons mesurer.***







***Le Test 14b est beaucoup plus rassurant sur l’intégrité du chunking que le 14a : 0 perte de métadonnées et 0 perte lexicale détectée. Les 3 133 chunks conservent bien les métadonnées de leurs articles sources, et aucun des 769 articles ne présente de déficit de tokens.***



***En revanche, le point faible est maintenant clairement la fragmentation du contexte. Sur 2 364 frontières entre chunks, 1 910 — soit environ 80,8 % — n’ont aucun chevauchement lexical suffixe/préfixe. Cela entraîne 1 816 bigrammes coupés (\~0,57 %), 7 578 séquences de 5 tokens (\~2,41 %) et 21 140 séquences de 12 tokens (\~6,83 %) qui ne sont jamais visibles intégralement dans un même chunk.***



***Ce n’est donc pas :***



***source***

***↓***

***chunking***

***↓***

***perte de texte ❌***



***mais plutôt :***



***source complète***

***↓***

***chunk A | frontière | chunk B***

&#x20;                ***↑***

&#x20;       ***contexte parfois cassé***



***Les 7 chunks de moins de 50 caractères méritent aussi une attention particulière. Deux ne contiennent que :***



***where:***



***et plusieurs autres ne contiennent que le titre de l’article.***



***Pour un RAG, ils peuvent devenir des unités de retrieval pauvres ou inutiles. Le cas where: est en plus lié à une exclusion volontaire déjà documentée : si la formule qui suit est hors scope, le mot where: peut rester seul et perdre tout intérêt sémantique.***



***Je propose donc un dernier diagnostic ciblé du chunking avant de passer au niveau suivant.***



***Test 14c — qualité des frontières et chunks orphelins***



***Crée :***



***tests\_manual\\test\_14c\_chunk\_boundary\_quality.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_14c\_chunk\_boundary\_quality.py > test\_14c\_output.txt 2>\&1***



***puis :***



***type test\_14c\_output.txt***



***ou :***



***powershell -Command "Get-Content test\_14c\_output.txt -Tail 350"***



***Ce test va nous permettre de déterminer si le problème est simplement :***



***« beaucoup de frontières sans overlap, mais elles correspondent proprement à des paragraphes/listes »***



***ou plus sérieusement :***



***« des propositions normatives sont réellement coupées au milieu et aucun chunk ne contient les deux côtés de la relation ».***



***C’est cette distinction qui déterminera ensuite si chunk\_size=1000 / overlap=200 est acceptable pour le RAG ou s’il faudra inscrire dans les remarques une proposition de chunking juridique plus structurel, toujours sans l’appliquer pour le moment.***





















***Le Test 14c permet de fermer une partie du diagnostic du chunker.***



***La fragmentation existe, mais beaucoup des frontières observées sont structurellement naturelles : titre → premier paragraphe, définition (1) → (2), point (a) → (b), tableau → paragraphe, formule → where:. Il serait donc incorrect de transformer les 74 cas signalés en « 74 phrases juridiques cassées ».***



***En revanche, un nouveau point devient très intéressant dans l’usage réel d’EKB\_rpc. Le chunker produit des overlaps non nuls sur certaines frontières, tandis que confluencer.\_build\_article\_body() réinjecte chaque chunk intégralement dans un <p> distinct, sans suppression de l’overlap. \_group\_chunks\_by\_article() se contente de regrouper les chunks par Article\_number.***



***Donc nous devons vérifier si :***



***article source***

&#x20;       ***↓***

***chunk 0***

&#x20;       ***↘ overlap***

&#x20;         ***chunk 1***

&#x20;       ***↓***

***Confluence***

&#x20;       ***↓***

***texte répété ?***



***C’est plus directement pertinent pour EKB\_rpc que de continuer à mesurer des n-grammes.***



***Autre distinction importante : la récursion CELEX du Stage 4 ne lit pas les \_chunked.json; collect\_all\_references() parcourt les JSON originaux et exclut explicitement les fichiers \_chunked. La fragmentation des chunks n’affecte donc pas directement la découverte récursive des CELEX. Elle affecte surtout l’artefact chunké et ses usages aval — actuellement Confluence, et éventuellement plus tard un moteur RAG.***



***Test 14d — duplication introduite par les overlaps***



***Toujours aucune correction.***



***Crée :***



***tests\_manual\\test\_14d\_chunk\_overlap\_downstream.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_14d\_chunk\_overlap\_downstream.py > test\_14d\_output.txt 2>\&1***



***et :***



***type test\_14d\_output.txt***

***Pourquoi ce test est important***



***Selon le résultat, nous pourrons avoir une situation paradoxale :***



***chunking pour retrieval***

&#x20;   ***overlap = utile***





***mais***





***chunks concaténés tels quels dans Confluence***

&#x20;   ***overlap = texte dupliqué***



***Le même mécanisme peut donc être bénéfique pour un RAG et mauvais pour une reconstruction de document.***



***Le code actuel de Confluence place effectivement chaque chunk complet dans un paragraphe séparé, sans suppression explicite du chevauchement.***



***Il faut donc mesurer avant de qualifier cela de bug.***



***Enfin, les 2 364 chunks sans Article\_Title dans leur texte ne sont pas nécessairement problématiques pour EKB\_rpc actuel : leurs métadonnées sont intactes, et la publication Confluence les regroupe par article. Le risque est surtout pour un futur embedding chunk-par-chunk utilisant uniquement text, ce que la baseline EKB\_rpc actuelle ne fait pas.***



***On reste donc sur notre méthode : constat → mesure → remarque, aucune correction pour le moment.***









***Le Test 14d confirme définitivement le comportement aval : 275 articles sur 769 comportent de la duplication liée à l’overlap, pour 9 472 occurrences lexicales supplémentaires, sans aucune occurrence manquante. L’article 4 est le cas extrême avec +793 tokens ; 92A ajoute +15, 325W +65, 510 +30.***



***Comme \_build\_article\_body() publie chaque chunk\["text"] intégralement dans un <p> et que \_group\_chunks\_by\_article() ne fait qu’un regroupement sans tri ni déduplication, cette duplication est effectivement destinée à se retrouver dans Confluence.***



***Bilan du Stage 4 à ce stade***

***769 articles réels***

***→ 3 133 chunks***





***Intégrité :***

***✅ 0 perte de tokens***

***✅ 0 perte de metadata***

***✅ 0 chunk > 1000***

***✅ 0 erreur chunk\_index***

***✅ 0 mutation source***





***Qualité retrieval :***

***⚠ overlap effectif très variable***

***⚠ nombreuses frontières sans overlap***

***⚠ 31 chunks "titre seulement"***

***⚠ 2 chunks "where:" seulement***

***⚠ 2 364 chunks sans Article\_Title dans leur text***

&#x20;  ***(mais Article\_Title reste en metadata)***





***Contamination Stage 3 propagée :***

***❌ 32 articles DELETED → 102 chunks stale***

***❌ 92A §3 → chunk 2***

***❌ 510 §8 → chunk 10***





***Usage éditorial :***

***❌ 275 articles avec overlap dupliqué***

***❌ +9 472 tokens***

***❌ +2,9799 % de survolume si concaténation brute***



***Je passerais maintenant au Stage 5, en commençant par le rendu Confluence hors réseau.***



***Test 15a — intégrité réelle du body Confluence***



***Il va vérifier quatre choses :***



***la duplication réelle dans \_build\_article\_body();***

***les caractères < / \& susceptibles de produire du storage XML invalide ;***

***les headings Markdown ### Article... injectés littéralement dans <p>;***

***l’absence de tri explicite par chunk\_index.***



***Crée :***



***tests\_manual\\test\_15a\_confluence\_body\_integrity.py***



***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_15a\_confluence\_body\_integrity.py > test\_15a\_output.txt 2>\&1***



***puis :***



***type test\_15a\_output.txt***



***ou, s’il est volumineux :***



***powershell -Command "Get-Content test\_15a\_output.txt -Tail 400"***

***Les résultats les plus importants à regarder***



***Je m’attends notamment à retrouver environ :***



***Tokens source      : 317861***

***Tokens publication : 327333***

***Excédent            : 9472***



***Le résultat sur Bodies XML invalides est en revanche encore inconnu et potentiellement très important.***



***Nous avons déjà vu dans le corpus des expressions comme :***



***N < 25***

***P\&L***



***Si ces caractères arrivent littéralement dans :***



***<p>...</p>***



***sans échappement XML, le risque R-047 deviendra un défaut empiriquement matérialisé, et non plus seulement un risque théorique. Le code actuel ne fait effectivement qu’un nettoyage ciblé des entités puis une interpolation directe dans <p>.***



***Le test synthétique sur l’ordre distinguera aussi bien :***



***artefact actuel correctement ordonné       ✅***



***de :***



***Confluence garantit cet ordre lui-même      ?***



***Ce sont deux propriétés différentes.***







***Le résultat actuel ne permet aucune conclusion sur le body Confluence, car le harnais plante immédiatement sur :***



***AttributeError: module 'modules.confluencer' has no attribute 'clean\_html\_entities'***



***Or le snapshot de code EKB\_rpc que nous avons audité contient explicitement :***



***def clean\_html\_entities(text: str) -> str:***

&#x20;   ***...***



***et \_build\_article\_body() l’appelle directement :***



***text = clean\_html\_entities(chunk.get("text", ""))***



***Il y a donc une divergence entre le code snapshot et le module réellement chargé à l’exécution. Ne modifions rien avant de savoir laquelle.***



***Test 15a0 — identifier le confluencer.py réellement exécuté***



***Crée :***



***tests\_manual\\test\_15a0\_confluencer\_runtime.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_15a0\_confluencer\_runtime.py > test\_15a0\_output.txt 2>\&1***



***puis :***



***type test\_15a0\_output.txt***



***et envoie-moi test\_15a0\_output.txt.***



***Ce que nous cherchons***



***Trois situations sont possibles :***



***A. \_\_file\_\_ pointe bien vers***

&#x20;  ***...\\ekb rpc\\modules\\confluencer.py***

&#x20;  ***mais clean\_html\_entities n'existe réellement plus***

&#x20;  ***→ le code local a divergé du snapshot audité.***





***B. \_\_file\_\_ pointe vers un autre fichier***

&#x20;  ***→ collision/import d'une autre version du module.***





***C. la fonction a été renommée ou déplacée***

&#x20;  ***→ notre Test 15a doit simplement s'adapter au baseline réel.***



***Dans tous les cas, ce n’est pas encore un bug fonctionnel Confluence. C’est pour l’instant une erreur de notre harnais qui a révélé une divergence de version/import qu’il faut comprendre avant de poursuivre.***



***Et surtout : aucune correction n’est appliquée. Une fois 15a0 obtenu, j’adapterai le Test 15a à l’implémentation réellement exécutée.***







***Le Test 15a0 nous oblige à corriger deux hypothèses précédentes, mais il renforce le diagnostic sur la duplication.***



***Le runtime est bien le fichier local modules\\confluencer.py; il utilise html.escape() et trie les chunks par chunk\_index dans \_build\_article\_body(). Donc :***



***Risque caractères XML non échappés***

***→ NON matérialisé dans la baseline actuelle ✅***





***Risque ordre des chunks dépendant du JSON***

***→ NON matérialisé dans \_build\_article\_body ✅***





***Duplication des overlaps***

***→ toujours présente ❌***



***En effet, le tri remet les chunks dans le bon ordre, mais ne retire aucune partie répétée.***



***Il y a aussi un autre comportement visible dans le code actuel : le texte Markdown produit par Stage 3 est simplement échappé puis mis dans <p>. Ainsi :***



***### Article 1 : Scope***



***devient conceptuellement :***



***<p>### Article 1 : Scope<br/>...</p>***



***et non un vrai heading Confluence. La page possède déjà par ailleurs Article\_Title comme titre de page. Il faut donc mesurer le rendu réel généré.***



***Test 15b — rendu Confluence baseline réel***



***Crée :***



***tests\_manual\\test\_15b\_confluence\_runtime\_rendering.py***





***Lance :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_15b\_confluence\_runtime\_rendering.py > test\_15b\_output.txt 2>\&1***



***puis :***



***type test\_15b\_output.txt***



***ou :***



***powershell -Command "Get-Content test\_15b\_output.txt -Tail 400"***

***Ce que nous devrions désormais attendre***



***Pour le XML et l’ordre, j’attends plutôt :***



***Bodies XML invalides : 0***

***Tri robuste entrée inversée : True***



***car cela découle directement du runtime observé.***



***Pour les headings, je m’attends à un nombre élevé, probablement proche d’un par article :***



***<p>### Article 1 : Scope<br/>...</p>***



***Ce serait valide techniquement en Confluence Storage, mais le ### resterait du texte littéral, pas un heading natif.***



***Et pour la duplication, nous devons retrouver directement dans le body, par exemple pour l’article 2 :***



***paragraphe 3***

***...***

***paragraphe 3***



***Le Test 14d l’a déjà démontré dans la concaténation des chunks ; 15b nous permettra de le démontrer dans la sortie exacte de \_build\_article\_body().***



***Enfin, j’ai inclus un inventaire level 1 à level 5, car le runtime montre un autre choix architectural important : publish\_regulation() construit uniquement :***



***Règlement***

***└── level 1***

&#x20;   ***└── Article***



***alors que Stage 3 conserve jusqu’à cinq niveaux de hiérarchie.***



***Si 15b confirme que level 2..5 sont largement renseignés, nous aurons identifié une perte de hiérarchie lors de la publication Confluence, distincte de toute perte de texte.***

















***Le Test 15b permet maintenant de qualifier précisément le Stage 5 — Confluence.***



***Le bon côté : la baseline actuelle produit un storage XML propre. Les 769 bodies sont XML-valides, les caractères spéciaux sont correctement échappés, et \_build\_article\_body() remet bien les chunks dans l’ordre même si on lui fournit une entrée inversée.***



***En revanche, trois comportements sont maintenant confirmés.***



***D’abord, la duplication créée par l’overlap arrive réellement jusqu’au body Confluence. Dans l’article 2, le paragraphe 3 apparaît deux fois ; dans l’article 4, la définition (6) reinsurance undertaking apparaît deux fois. Cela confirme directement le Test 14d : les +9 472 occurrences lexicales ne sont pas seulement une propriété du JSON chunké, elles sont effectivement publiables.***



***Ensuite, les contaminations juridiques du Stage 3 arrivent elles aussi jusqu’à Confluence. La disposition supprimée de 92A et celle de 510 apparaissent chacune une fois dans leur body. La chaîne est donc maintenant empiriquement établie :***



***FORMEX***

&#x20;  ***↓***

***bug DELETED Stage 3***

&#x20;  ***↓***

***JSON contaminé***

&#x20;  ***↓***

***Stage 4***

&#x20;  ***↓***

***chunks stale***

&#x20;  ***↓***

***Stage 5***

&#x20;  ***↓***

***page Confluence contaminée***



***Enfin, la publication aplatit fortement la structure juridique. Le JSON possède :***



***level 1 : 769 articles***

***level 2 : 731***

***level 3 : 577***

***level 4 : 481***

***level 5 : 189***



***mais publish\_regulation() ne construit que :***



***Règlement***

***└── level 1***

&#x20;   ***└── Article***



***Ainsi, pour 731 articles sur 769 (\~95 %), au moins un niveau hiérarchique disponible n’est pas représenté dans l’arborescence Confluence. Ce n’est pas une perte du texte ni des métadonnées : c’est une perte de structure dans la projection éditoriale.***



***Il y a aussi un défaut de présentation moins critique : les 769 pages article ont déjà Article\_Title comme titre de page, mais leur body commence également par le même titre sous forme Markdown littérale :***



***<p>##### Article 92a : Requirements for own funds ...<br/>...</p>***



***Donc les ###/####/##### ne deviennent pas des headings Confluence natifs ; ils restent du texte, et l’identité de l’article est répétée.***



***Je propose maintenant un Test 15c pour terminer l’audit offline de la structure Confluence : collisions de titres, troncature à 240 caractères, profondeur réellement perdue et plan de pages projeté.***



***Crée :***



***tests\_manual\\test\_15c\_confluence\_page\_plan.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_15c\_confluence\_page\_plan.py > test\_15c\_output.txt 2>\&1***



***puis :***



***type test\_15c\_output.txt***



***Ce test va surtout nous permettre de distinguer deux questions :***



***Aplatissement volontaire / architectural***

***→ level 2..5 non représentés***





***Défaut technique plus grave***

***→ collisions de pages ou titres à cause***

&#x20; ***du regroupement / de la troncature***



***Si les collisions sont à zéro, nous pourrons dire que la projection Confluence est cohérente mais structurellement appauvrie.***



***Si nous trouvons des collisions, alors certaines pages pourront être mises à jour au lieu d’être créées séparément, ce qui serait beaucoup plus sérieux.***



***Toujours aucune modification du code : on continue uniquement l’audit et l’alimentation des remarques.***

















***Le Test 15c confirme que la publication Confluence est techniquement cohérente mais structurellement appauvrie.***



***Sur les 769 articles, 731 (95,06 %) perdent au moins un niveau de navigation, parce que la source peut aller jusqu’à level 5 alors que Confluence ne matérialise que level 1 → Article. Au total, 189 préfixes hiérarchiques distincts de niveaux 2 à 5 existent dans la source mais ne deviennent jamais des pages.***



***Exemple particulièrement parlant :***



***SOURCE — Article 36***





***PART TWO***

***└── TITLE I***

&#x20;   ***└── CHAPTER 2***

&#x20;       ***└── Section 3***

&#x20;           ***└── Sub-Section 1***

&#x20;               ***└── Article 36***



***devient :***



***CONFLUENCE***





***PART TWO***

***└── Article 36***



***Même phénomène pour 18, 92A, 224, 269A, 325W, etc.***



***Il n’y a toutefois aucune collision fonctionnelle détectée pour le CRR :***



***Collision Article\_Title exacte        : 0***

***Collision après troncature à 240      : 0***

***Article présent dans plusieurs level1 : 0***



***C’est important : nous sommes face à une perte de richesse structurelle, pas à une fusion accidentelle de pages.***



***Quatre articles ont cependant des titres > 240 caractères et sont tronqués pour le titre de page : 183, 235A, 236, 236A. Il n’y a pas de collision aujourd’hui, mais le titre visible dans l’arborescence Confluence n’est plus exhaustif.***



***Je note aussi un problème de présentation des niveaux, par exemple :***



***PART THREECAPITAL REQUIREMENTS : CAPITAL REQUIREMENTS***



***Il y a duplication du libellé et absence d’espace entre PART THREE et CAPITAL REQUIREMENTS. Ce n’est pas un défaut de rattachement, mais cela mérite une remarque séparée sur la qualité éditoriale.***



***Où nous en sommes sur Stage 5***

***Storage XML                         ✅***

***Échappement HTML/XML                ✅***

***Ordre chunk\_index                   ✅***

***Collisions de pages CRR             ✅ aucune***





***Overlap dans les pages              ❌ duplication confirmée***

***Heading Markdown littéral           ⚠ 769/769***

***Titre page également dans body      ⚠ 769/769***

***Hiérarchie level2..5                ❌ non matérialisée***

***Titres >240 caractères              ⚠ 4***

***Articles juridiquement stale        ❌ toujours publiables***



***Je ferais maintenant un dernier test Stage 5 très utile : exécuter le vrai publish\_regulation() avec un faux client Confluence, sans réseau. Cela nous permettra d’observer exactement le plan de publication produit par le code complet et pas seulement de le déduire.***



***Test 15d — dry-run du vrai publish\_regulation()***



***Crée :***



***tests\_manual\\test\_15d\_confluence\_publish\_dry\_run.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_15d\_confluence\_publish\_dry\_run.py > test\_15d\_output.txt 2>\&1***



***et :***



***type test\_15d\_output.txt***



***Ce test sera particulièrement intéressant parce qu’il passe par le véritable publish\_regulation() tout en ne contactant jamais Confluence.***



***J’attends approximativement :***



***1 page règlement***

***12 pages PART***

***769 pages articles***

***-----------------***

***782 pages créées***



***Le Test 15c donnait 781 sous le règlement ; il faut ajouter la page règlement elle-même.***



***Et surtout, nous aurons alors une preuve end-to-end offline :***



***JSON chunké***

***→ publish\_regulation()***

***→ faux client***

***→ arbre exact que recevrait Confluence***



***Après ce 15d, je considère qu’on pourra fermer Stage 5 et passer au prochain axe de l’audit sans toucher au code.***











***Le Test 15d permet de fermer Stage 5. Le vrai publish\_regulation() produit bien, sans réseau, 782 opérations réussies : 1 page règlement, 12 pages PART et 769 pages article, avec failed=0.***



***Il confirme surtout la contamination de bout en bout : les 32 articles entièrement DELETED deviennent effectivement 32 pages Confluence, et les passages supprimés de 92A et 510 sont eux aussi présents dans les bodies publiés.***



***Petite correction méthodologique : le 764 de « titre présent dans body » ne contredit pas le 769/769 du Test 15b. Dans 15d, la comparaison se fait entre titre brut et HTML échappé ; certains caractères sont donc différents. La référence reste 769/769 pour la duplication du titre.***



***Je propose maintenant de revenir sur la seconde moitié du Stage 4 : la récursion CELEX, que nous n’avons pas encore testée empiriquement. C’est important car le code ne recherche que des chaînes explicites comme 32019R0876 ou 32013L0036 dans doc\["text"]. Or il faut mesurer ce que le texte CRR contient réellement : CELEX explicites ou références juridiques naturelles du type Regulation (EU) 2019/876, Directive 2013/36/EU, etc.***



***Test 16a — efficacité réelle de l’extraction récursive CELEX***



***Crée :***



***tests\_manual\\test\_16a\_recursive\_reference\_discovery.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16a\_recursive\_reference\_discovery.py > test\_16a\_output.txt 2>\&1***



***puis :***



***type test\_16a\_output.txt***

***Pourquoi ce test peut être très important***



***Le code actuel fait bien :***



***\_CELEX\_REGEX = re.compile(***

&#x20;   ***r"(?:CELEX:)?(3\\d{4}(?:R|L)\\d{4})",***

&#x20;   ***re.IGNORECASE,***

***)***



***et scanne uniquement doc\["text"].***



***Donc si le texte contient principalement :***



***Regulation (EU) 2019/876***

***Directive 2013/36/EU***

***Regulation (EU) No 1093/2010***



***mais pas :***



***32019R0876***

***32013L0036***

***32010R1093***



***alors la récursion annoncée dans Stage 4 pourrait en pratique ne quasiment rien découvrir.***



***Cela changerait fortement l’interprétation des anciennes R-040/R-041 : le risque principal ne serait peut-être pas « explosion du graphe parce qu’on suit toutes les citations », mais au contraire sous-couverture massive parce que les citations juridiques normales ne sont pas reconnues.***



***C’est précisément ce que Test 16a va trancher empiriquement avant toute conclusion ou correction.***









***Le Test 16a met en évidence un défaut fonctionnel majeur du Stage 4.***



***Sur le CRR consolidé, la baseline analyse 769 articles et plus de 2 millions de caractères, mais extract\_external\_references() retourne 0 référence. Pourtant, le même texte contient au minimum 43 actes juridiques externes distincts, cités à 596 reprises sous leur forme juridique normale.***



***Les exemples sont très parlants :***



***Regulation (EU) No 1093/2010  → 32010R1093 → 158 occurrences***

***Directive 2013/36/EU          → 32013L0036 → 112***

***Regulation (EU) No 648/2012   → 32012R0648 → 39***

***Directive 2014/59/EU          → 32014L0059 → 36***

***Regulation (EU) 2017/2402     → 32017R2402 → 34***



***Et 223 articles contiennent au moins une de ces références. L’article 4, à lui seul, référence 19 actes distincts.***



***La cause correspond exactement au code : \_CELEX\_REGEX ne recherche que des identifiants déjà écrits sous la forme 3YYYYRNNNN ou 3YYYYLNNNN; elle ne transforme pas Directive 2013/36/EU ou Regulation (EU) 2019/2033 en CELEX.***



***Cela change R-041***



***L'ancienne formulation :***



***« toute référence CELEX textuelle devient candidate au téléchargement, avec risque d'explosion du graphe »***



***est techniquement vraie mais ne représente pas le comportement observé sur le CRR.***



***Le comportement réel est :***



***Citation juridique normale***

***"Directive 2013/36/EU"***

&#x20;          ***↓***

&#x20;      ***non reconnue***

&#x20;          ***↓***

&#x20;      ***0 récursion***



***Pour ce corpus :***



***Références naturelles distinctes      43 minimum***

***Références baseline                     0***

***Couverture observée                  0,0 %***



***Le risque principal doit donc être reclassé en sous-couverture massive du graphe réglementaire.***



***Pour un futur RAG, c'est significatif : il peut connaître le CRR mais ne pas charger automatiquement CRD IV, BRRD, EMIR, Securitisation Regulation, MiFID II, Solvency II, etc., alors même que le CRR les cite explicitement.***



***Attention toutefois : 43 est un minimum, pas nécessairement l'inventaire exhaustif des citations du CRR. Le harnais 16a reconnaît plusieurs formats Regulation/Directive/Decision, mais pas nécessairement toutes les variantes possibles.***



***Il reste maintenant un point important dans la récursion : le mécanisme lui-même fonctionne-t-il correctement lorsqu'on lui donne réellement un CELEX explicite ? Et surtout : comment reconnaît-il qu'un document a déjà été téléchargé ?***



***Le code compare :***



***\_tuple\_to\_reg\_id(("reg", 2013, 575))***



***qui produit :***



***reg\_2013\_575***



***avec les noms physiques des dossiers existants.***



***Or notre CRR réel se trouve actuellement dans :***



***02013R0575-20260626***



***Il faut donc vérifier empiriquement si nous avons une seconde anomalie d'identité dans la récursion.***



***Test 16b — contrat réel de la récursion et identité des dossiers***



***Crée :***



***tests\_manual\\test\_16b\_recursive\_runtime\_contract.py***





***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16b\_recursive\_runtime\_contract.py > test\_16b\_output.txt 2>\&1***



***puis :***



***type test\_16b\_output.txt***

***Ce que 16b va distinguer***



***Nous avons déjà prouvé :***



***citation naturelle → non détectée***



***16b va maintenant vérifier séparément :***



***CELEX explicite → détecté ?***



***puis :***



***CELEX détecté***

***→ document déjà présent ?***

***→ correctement reconnu comme déjà présent ?***



***et enfin :***



***run\_recursive\_references()***

***→ s'arrête-t-il réellement immédiatement***

&#x20; ***sur le corpus actuel ?***



***Il y a une possibilité intéressante à vérifier : si les dossiers initiaux/consolidés utilisent une identité comme :***



***02013R0575-20260626***



***alors que la récursion teste :***



***reg\_2013\_575***



***le système pourrait cumuler deux problèmes opposés :***



***citations naturelles***

***→ jamais suivies***





***CELEX explicite déjà présent sous une autre nomenclature***

***→ potentiellement considéré comme nouveau***



***Ce serait une incohérence d'identité importante, mais je ne la conclus pas avant le résultat de 16b.***



***Aucun correctif n'est appliqué ; les conclusions de 16a sont bien conservées pour la prochaine consolidation détaillée des remarques.***





***Le Test 16b s’arrête trop tôt pour conclure sur l’identité ou la récursion, mais il apporte déjà deux faits sûrs : le corpus réel ne contient qu’un dossier, 02013R0575-20260626, et \_known\_regulation\_ids() retourne exactement ce nom physique. Ensuite, le harnais échoue parce que le runtime actuel n’expose plus \_tuple\_to\_reg\_id mais suggère \_tuple\_to\_celex.***



***Cela confirme une nouvelle divergence entre le snapshot de code précédemment audité et le runtime actuel, comme nous l’avions déjà observé pour confluencer.py. Le snapshot ancien contenait bien \_tuple\_to\_reg\_id(...) -> "reg\_2013\_575", alors que le runtime actuel a visiblement évolué. Il serait donc prématuré de conclure que 02013R0575-20260626 n’est pas reconnu comme déjà connu.***



***Le bon prochain test est donc une introspection runtime, sans modifier quoi que ce soit.***



***Crée :***



***tests\_manual\\test\_16b0\_chunking\_runtime.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16b0\_chunking\_runtime.py > test\_16b0\_output.txt 2>\&1***



***et :***



***type test\_16b0\_output.txt***



***Avec ce résultat, nous pourrons reconstruire le vrai Test 16b selon la baseline actuelle, notamment vérifier :***



***citation explicite***

***→ tuple***

***→ CELEX cible***

***→ comparaison avec dossiers déjà présents***

***→ téléchargement ou non***



***Le point crucial à regarder sera la source exacte de run\_recursive\_references(). Si le runtime convertit désormais les tuples en CELEX via \_tuple\_to\_celex, il est possible que la logique d’identité ait déjà été améliorée depuis le snapshot ancien. Si elle compare ensuite intelligemment acte de base et consolidation, le problème que nous soupçonnions disparaît ; si elle compare encore directement 32013R0575 à 02013R0575-20260626, nous aurons alors un défaut distinct à démontrer.***



***Donc pour l’instant : Test 16a reste pleinement valide ; Test 16b est non concluant au-delà de l’inventaire des dossiers. Aucun correctif.***































***Le Test 16b0 nous donne maintenant une image fiable du runtime réel de Stage 4. Il faut corriger plusieurs éléments de notre audit précédent avant d’aller plus loin.***



***Le runtime supporte bien les trois types R, L et D :***



***\_CELEX\_REGEX = re.compile(***

&#x20;   ***r"(?:CELEX:)?(3\\d{4}(?:R|L|D)\\d+)",***

&#x20;   ***re.IGNORECASE,***

***)***



***et \_parse\_celex\_string() transforme par exemple 32013R0575 en :***



***("Regulation", 2013, 575)***



***puis \_tuple\_to\_celex() le retransforme en :***



***32013R0575***



***Donc les erreurs :***



***('reg', 2013, 575) -> KeyError('reg')***

***('dir', 2013, 36)  -> KeyError('dir')***



***sont un artefact de notre Test 16b0 : nous lui avons fourni "reg" et "dir", alors que le code produit "Regulation" et "Directive". Ce n’est pas un bug EKB\_rpc.***



***En revanche, une seconde anomalie est réellement visible dans le code.***



***Incohérence d’identité potentielle confirmée***



***Le corpus présent est :***



***data\\input\\***

***└── 02013R0575-20260626***



***et \_known\_regulation\_ids() retourne exactement :***



***02013R0575-20260626***



***Mais pour une référence au CRR, le mécanisme récursif construit :***



***32013R0575***



***puis décide si elle est nouvelle avec :***



***if \_tuple\_to\_celex(ref) not in known\_ids***



***Donc la comparaison devient :***



***32013R0575***

&#x20;      ***!=***

***02013R0575-20260626***



***Conceptuellement :***



***même acte juridique***

&#x20;     ***↓***

***deux identités physiques différentes***





***Acte de base***

***32013R0575***





***Version consolidée déjà présente***

***02013R0575-20260626***



***Le système ne possède ici aucune normalisation base CELEX ↔ consolidated CELEX dans \_known\_regulation\_ids().***



***Je le qualifierais pour l’instant ainsi :***



***défaut latent confirmé au niveau du code, mais effet opérationnel non encore reproduit, car le CRR actuel contient zéro CELEX explicite et run\_recursive\_references() ne démarre donc pas sur ce corpus.***



***Cela se combine assez mal avec le résultat 16a :***



***Citations juridiques naturelles***

&#x20;       ***↓***

***0 détectée***

&#x20;       ***↓***

***récursion ne démarre pas***





***mais si un CELEX explicite apparaît***

&#x20;       ***↓***

***détection possible***

&#x20;       ***↓***

***document consolidé déjà présent***

***peut être considéré comme nouveau***



***C’est donc potentiellement un système qui rate la majorité des références réelles, mais peut mal dédupliquer celles qu’il reconnaît.***



***Il y a en plus une deuxième question dans le code :***



***new\_ids = \[***

&#x20;   ***\_tuple\_to\_celex(ref)***

&#x20;   ***for ref in new\_refs***

&#x20;   ***if (data\_path / \_tuple\_to\_celex(ref)).is\_dir()***

***]***



***Même après téléchargement, Stage 4 attend donc physiquement :***



***data\\input\\32013L0036\\***



***et non :***



***data\\input\\02013L0036-YYYYMMDD\\***



***Si eli\_scraper.scrape\_from\_tuple() crée effectivement des dossiers consolidés 0...-date, il pourrait y avoir une seconde rupture :***



***référence détectée***

&#x20;   ***↓***

***téléchargement réussi***

&#x20;   ***↓***

***dossier consolidé créé***

&#x20;   ***↓***

***new\_ids ne le voit pas***

&#x20;   ***↓***

***pas de parsing***

&#x20;   ***↓***

***pas de chunking***



***Mais je ne veux pas conclure cela sans regarder le runtime réel de eli\_scraper.scrape\_from\_tuple().***



***Test 16c — contrat réel entre récursion et eli\_scraper***



***Toujours aucune correction.***



***Crée :***



***tests\_manual\\test\_16c\_recursive\_eli\_contract.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16c\_recursive\_eli\_contract.py > test\_16c\_output.txt 2>\&1***



***et :***



***type test\_16c\_output.txt***

***Ce que je veux déterminer avec 16c***



***La question est très précise :***



***scrape\_from\_tuple(***

&#x20;   ***("Directive", 2013, 36)***

***)***



***crée-t-il :***



***32013L0036***



***ou :***



***02013L0036-<date>***



***ou encore une autre identité ?***



***Selon la réponse, nous saurons si le contrat :***



***run\_recursive\_references***

&#x20;       ***↕***

***eli\_scraper***

&#x20;       ***↕***

***xml\_parser***



***est cohérent ou cassé.***



***Il y a enfin un petit point à conserver pour plus tard : run\_recursive\_references() utilise :***



***for depth in range(1, max\_depth):***



***Donc avec :***



***MAX\_DEPTH = 4***



***la boucle exécute au maximum :***



***depth\_2***

***depth\_3***

***depth\_4***



***soit 3 itérations récursives, pas 4.***



***Ce n’est pas forcément un bug : cela dépend de la définition choisie de « profondeur » — si le document initial est considéré comme profondeur 1, c’est parfaitement cohérent. Nous ne le classerons qu’après avoir vérifié la sémantique prévue dans la configuration/documentation.***



***Pour l’instant, le diagnostic Stage 4 devient donc :***



***Extraction citations naturelles          ❌ 0/43***

***CELEX explicites R/L/D                   ✅ supportés***

***Déduplication base/consolidé             ⚠ incohérence code confirmée***

***Contrat dossier après téléchargement     ? Test 16c***

***Profondeur                               ? sémantique à arbitrer***



***Et toujours aucune modification du code.***



***Le Test 16c confirme que le nom physique du dossier téléchargé dépend du CELEX renvoyé par la page ELI, pas directement du tuple initial. scrape\_eli\_content() fait exactement :***



***celex\_id = \_extract\_celex\_from\_eli\_page(soup)***

***doc\_path = Path(output\_path) / celex\_id***



***puis crée ce dossier.***



***C’est important parce que le chunker, lui, attend après téléchargement un dossier nommé avec le CELEX de base :***



***(data\_path / \_tuple\_to\_celex(ref)).is\_dir()***



***soit par exemple :***



***32013L0036***



***Alors que \_extract\_celex\_from\_eli\_page() peut conserver une valeur eli:id\_local consolidée si elle ne correspond pas à son motif 3....***



***Nous avons donc maintenant un contrat potentiellement incohérent entre les deux modules :***



***chunking***

***("Directive", 2013, 36)***

&#x20;       ***↓***

***attend 32013L0036***

&#x20;       ***↓***

***eli\_scraper***

***résout l'ELI***

&#x20;       ***↓***

***peut créer 02013L0036-YYYYMMDD***

&#x20;       ***↓***

***chunking cherche encore 32013L0036***

&#x20;       ***↓***

***document téléchargé potentiellement invisible***

***pour parsing/chunking récursif***



***Je garde encore le mot potentiellement, car 16c prouve la possibilité au niveau du code mais pas encore son effet d’exécution.***



***Le prochain test doit précisément reproduire cela sans réseau.***



***Test 16d — preuve opérationnelle du conflit base/consolidé***



***Ce test compare trois situations :***



***A. dossier base déjà présent***

&#x20;  ***→ aucune tentative***





***B. dossier consolidé déjà présent***

&#x20;  ***→ est-il reconnu comme connu ?***





***C. téléchargement crée seulement un dossier consolidé***

&#x20;  ***→ parsing effectué ?***

&#x20;  ***→ nouvelle tentative à la profondeur suivante ?***



***Crée :***



***tests\_manual\\test\_16d\_recursive\_folder\_identity.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16d\_recursive\_folder\_identity.py > test\_16d\_output.txt 2>\&1***



***puis :***



***type test\_16d\_output.txt***

***Les quatre résultats décisifs***



***Je regarderai particulièrement :***



***B — dossier consolidé évite téléchargement***



***Si False, nous aurons la preuve que :***



***02013L0036-...***



***n’est pas reconnu comme l’acte :***



***32013L0036***



***Ensuite :***



***C — cible base jamais transmise au parser***



***Si True, cela démontrera que le téléchargement peut être compté comme réussi mais rester non intégré à Stage 3/4.***



***Encore plus important :***



***C — référence retentée plusieurs fois***



***Si True, le défaut devient double :***



***document consolidé téléchargé***

&#x20;       ***↓***

***non reconnu comme cible intégrée***

&#x20;       ***↓***

***toujours considéré "nouveau"***

&#x20;       ***↓***

***nouvelle tentative à depth suivant***



***Enfin, le cas D sert de contrôle positif : si le faux scraper crée exactement 32013L0036, le parser doit recevoir ce CELEX et la référence ne doit plus être retentée.***



***À ce stade, le diagnostic de récursion est déjà assez révélateur :***



***Citations naturelles                    ❌ 0/43 détectées***

***CELEX explicite R/L/D                   ✅ reconnu***

***Base ↔ consolidé dans known\_ids         ⚠ comparaison littérale***

***Nom de dossier créé par eli\_scraper     dépend de eli:id\_local***

***Effet opérationnel de l'incohérence     → Test 16d***



***On ne modifie toujours rien ; le Test 16d doit maintenant transformer cette anomalie de contrat en conclusion empirique — ou l’infirmer.***





***Le Test 16d confirme désormais de façon opérationnelle le défaut d’identité base/consolidé dans la récursion Stage 4.***



***Le contraste entre les quatre cas est très net :***



***CAS A — dossier base 32013L0036 déjà présent***

***→ 0 téléchargement***

***→ 0 parsing***

***→ comportement correct***





***CAS B — dossier consolidé 02013L0036-20260101 déjà présent***

***→ considéré comme NOUVEAU***

***→ 3 appels scraper***

***→ parser appelé 3 fois avec \[]***

***→ 0 chunk***





***CAS C — le scraper crée 02013L0036-20260101***

***→ téléchargement considéré réussi***

***→ dossier consolidé présent***

***→ toujours considéré comme NOUVEAU***

***→ 3 tentatives***

***→ 0 parsing***

***→ 0 chunk***





***CAS D — le scraper crée 32013L0036***

***→ 1 seul téléchargement***

***→ parser reçoit \['32013L0036']***

***→ parsed=1***

***→ arrêt correct ensuite***



***La causalité est donc maintenant prouvée :***



***référence explicite***

***32013L0036***

&#x20;     ***↓***

***\_tuple\_to\_celex()***

***32013L0036***

&#x20;     ***↓***

***scraper crée éventuellement***

***02013L0036-20260101***

&#x20;     ***↓***

***known\_ids contient***

***02013L0036-20260101***

&#x20;     ***↓***

***comparaison littérale***

***32013L0036 != 02013L0036-20260101***

&#x20;     ***↓***

***référence encore "nouvelle"***

&#x20;     ***↓***

***new\_ids=\[]***

&#x20;     ***↓***

***pas de parsing***

***pas de chunking***

&#x20;     ***↓***

***nouvelle tentative profondeur suivante***



***Le résultat du cas C est particulièrement important : avec max\_depth=4, la même référence est tentée aux trois vagues depth\_2, depth\_3 et depth\_4.***



***Il y a donc deux défauts différents dans la récursion***



***Le premier, démontré par 16a :***



***citations juridiques naturelles***

***596 occurrences / 43 actes minimum***

***→ 0 détecté***



***Le second, démontré par 16d :***



***CELEX explicite détecté***

***→ si manifestation consolidée sous nom 0...-date***

***→ téléchargement possible***

***→ mais document non intégré***

***→ retries***



***Cela donne un comportement assez paradoxal :***



***La majorité des références juridiques***

***→ ne déclenchent jamais la récursion***





***Les rares références CELEX explicites reconnues***

***→ peuvent être redemandées plusieurs fois***

&#x20; ***si le dossier est consolidé***



***Pour le RAG, le résultat commun est le même : les documents liés risquent de ne pas entrer dans le corpus exploitable.***



***Je note également un problème de métrique : dans le cas C, le résumé annonce à chaque niveau :***



***{***

&#x20;   ***"new\_references": 1,***

&#x20;   ***"downloaded": 1,***

&#x20;   ***"parsed": 0,***

&#x20;   ***"chunks": 0***

***}***



***downloaded=1 signifie seulement ici que scrape\_from\_tuple() a retourné True. Cela ne signifie pas « document intégré avec succès au knowledge corpus ». Dans une supervision automatique, cela pourrait être trompeur.***



***Je documenterais donc le futur correctif — sans l'appliquer maintenant — autour d'une séparation claire :***



***Acte canonique***

***32013L0036***

&#x20;   ***↕***

***Manifestation/version***

***02013L0036-20260101***

&#x20;   ***↕***

***Dossier physique réellement créé***



***et le scraper devrait idéalement retourner l'identité/le chemin réellement créé, plutôt qu'un simple booléen.***



***Il nous reste maintenant un dernier point de la récursion à trancher avant de fermer Stage 4 : la sémantique exacte de MAX\_DEPTH.***



***Le Test 16d confirme déjà :***



***max\_depth = 4***





***→ depth\_2***

***→ depth\_3***

***→ depth\_4***



***Donc trois vagues récursives. Cela peut être parfaitement correct si le document initial est considéré comme depth 1.***



***Je propose un petit Test 16e avec une chaîne contrôlée :***



***SOURCE***

&#x20; ***↓***

***B***

&#x20; ***↓***

***C***

&#x20; ***↓***

***D***

&#x20; ***↓***

***E***

&#x20; ***↓***

***F***



***pour voir exactement jusqu'où chaque valeur de max\_depth descend.***



***Test 16e — sémantique de MAX\_DEPTH***



***Crée :***



***tests\_manual\\test\_16e\_recursive\_depth\_semantics.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_16e\_recursive\_depth\_semantics.py > test\_16e\_output.txt 2>\&1***



***et :***



***type test\_16e\_output.txt***



***Si nous obtenons :***



***MAX\_DEPTH 1 → \[]***

***MAX\_DEPTH 2 → \[B]***

***MAX\_DEPTH 3 → \[B,C]***

***MAX\_DEPTH 4 → \[B,C,D]***

***MAX\_DEPTH 5 → \[B,C,D,E]***



***alors la logique sera cohérente avec :***



***le document initial = profondeur 1***



***et je ne classerai pas range(1, max\_depth) comme bug.***



***Après 16e, on pourra réellement fermer l’audit Stage 4, avec une distinction claire entre les défauts confirmés, les choix de conception et les artefacts de nos harnais***







***Le Test 16e confirme parfaitement la convention de profondeur : la racine compte comme profondeur 1. Avec MAX\_DEPTH=N, EKB\_rpc exécute donc au maximum N-1 vagues récursives.***



***Ainsi :***



***MAX\_DEPTH=1 → source uniquement***

***MAX\_DEPTH=2 → source + références directes***

***MAX\_DEPTH=3 → + références des références***

***MAX\_DEPTH=4 → depth\_2 + depth\_3 + depth\_4***



***Pour MAX\_DEPTH=4, le test télécharge exactement 32020R0002, 32020R0003 et 32020R0004, puis s’arrête.***



***Je ne classe donc pas range(1, max\_depth) comme bug. La seule amélioration future serait documentaire : expliciter que MAX\_DEPTH désigne la profondeur totale du graphe en comptant les sources initiales comme niveau 1.***



***Stage 4 — bilan désormais fermé***



***Nous avons maintenant une vision assez complète :***



***CHUNKING***

***✅ 0 perte lexicale détectée***

***✅ metadata conservées***

***✅ chunk\_index correct***

***✅ limite 1000 caractères respectée***





***⚠ fragmentation contextuelle***

***⚠ overlap effectif très variable***

***⚠ 31 chunks titre-seul***

***⚠ 2 chunks "where:" seuls***

***⚠ 2364/3133 chunks sans Article\_Title dans text***





***❌ 9472 occurrences lexicales dupliquées***

***❌ +2,9799 % de survolume***

***❌ duplication propagée jusqu'à Confluence***





***PROPAGATION DU BUG DELETED***

***❌ 32 articles stale → 102 chunks***

***❌ passage stale de 92A conservé***

***❌ passage stale de 510 conservé***





***RECURSION***

***❌ 0/43 références juridiques naturelles détectées***

***❌ 596 occurrences de citations naturelles non exploitées***

***✅ CELEX explicites Regulation / Directive / Decision supportés***





***IDENTITE DOCUMENTAIRE***

***❌ CELEX base 32013L0036***

&#x20;  ***!=***

&#x20;  ***consolidation 02013L0036-YYYYMMDD***





***❌ consolidation déjà présente → redownload***

***❌ consolidation téléchargée → peut ne pas être parsée***

***❌ même référence retentée aux profondeurs suivantes***

***⚠ downloaded=1 peut masquer parsed=0/chunks=0***





***PROFONDEUR***

***✅ comportement cohérent***

&#x20;  ***racine = depth 1***



***Les deux problèmes les plus structurants de Stage 4 sont donc la sous-détection massive des références juridiques naturelles et l’absence d’identité canonique entre acte de base et version consolidée.***



***Je passerais maintenant à l’orchestration globale main.py***



***Nous avons déjà deux soupçons importants qu’il faut maintenant transformer, comme pour Stage 4, en tests empiriques :***



***1. --from-step > 1***

&#x20;  ***semble repartir du fichier Excel initial***

&#x20;  ***au lieu du RTS\_links.xlsx produit par Stage 1.***





***2. --depth***

&#x20;  ***semble piloter MAX\_DEPTH de la récursion Stage 4***

&#x20;  ***mais pas RTS\_DOWNLOAD\_DEPTH du Stage 1.***



***Ces deux points peuvent être très importants parce qu’ils touchent la reproductibilité du pipeline entier.***



***Je propose donc le Test 17a — contrat d’orchestration main.py, toujours sans réseau et sans modifier le code fonctionnel.***



***Crée :***



***tests\_manual\\test\_17a\_main\_orchestration.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17a\_main\_orchestration.py > test\_17a\_output.txt 2>\&1***



***et :***



***type test\_17a\_output.txt***



***Ce premier test est volontairement purement introspectif. Il permettra de repartir, comme nous venons de le faire avec chunking.py et confluencer.py, du runtime réellement présent aujourd’hui, et non d’un ancien snapshot.***



***Ensuite seulement, si 17a confirme les deux comportements, nous ferons un 17b avec modules mockés pour démontrer exactement quel DataFrame circule lorsque l’on reprend à --from-step 2, 3, 4 ou 5, et quel paramètre --depth modifie réellement.***



***À ce stade, Stage 4 peut être considéré clos, sans aucune modification du code.***







***Le Test 17a met à jour de façon importante notre audit de l’orchestration.***



***Le runtime actuel corrige déjà un ancien problème : \_load\_step1\_result() privilégie bien RTS\_LINKS\_FILE et ne retombe sur TEXTS\_EURLEX.xlsx que si cet artefact Stage 1 n’existe pas. L’ancienne remarque disant que toute reprise rechargeait systématiquement l’Excel source doit donc être classée obsolète pour la baseline actuelle.***



***En revanche, le code révèle une autre anomalie de reprise :***



***if from\_step <= 1:***

&#x20;   ***df\_links = rts\_download.run()***

***else:***

&#x20;   ***df\_links = \_load\_step1\_result()***



***Cette branche est exécutée avant de savoir si Stage 2 sera utilisé. Donc :***



***--from-step 2***

***→ charge Stage1***

***→ utile pour Stage2 ✅***





***--from-step 3***

***→ charge Stage1***

***→ df\_links jamais utilisé ⚠***





***--from-step 4***

***→ charge Stage1***

***→ df\_links jamais utilisé ⚠***





***--from-step 5***

***→ charge Stage1***

***→ df\_links jamais utilisé ⚠***



***Cela crée potentiellement une dépendance artificielle : une reprise à Stage 4 pourrait échouer parce que RTS\_LINKS\_FILE et l’Excel source ne sont pas disponibles, alors que Stage 4 n’en a aucun besoin.***



***Il y a également un fait nouveau et net : --depth n’existe pas dans le CLI actuel. Les seuls paramètres sont --from-step, --max-documents et --with-confluence. MAX\_DEPTH=4 et RTS\_DOWNLOAD\_DEPTH=4 existent bien dans config, mais main.py ne permet pas de les modifier depuis la ligne de commande.***



***Autre cas à vérifier : --from-step 5 n’active pas automatiquement Stage 5. Sans --with-confluence, le code saute Stage 1–4 puis ne lance rien, avant de retourner True.***



***Je propose donc de reproduire toute la matrice d’exécution.***



***Test 17b — matrice réelle de from\_step***



***Aucun réseau, aucun fichier modifié par le pipeline, tous les modules fonctionnels sont mockés.***



***Crée :***



***tests\_manual\\test\_17b\_main\_execution\_matrix.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17b\_main\_execution\_matrix.py > test\_17b\_output.txt 2>\&1***



***puis :***



***type test\_17b\_output.txt***

***Ce que 17b doit trancher***



***La matrice attendue d’après le runtime actuel est approximativement :***



***from\_step 1***

***→ Stage1 → Stage2 → Stage3 → Stage4***





***from\_step 2***

***→ load Stage1 → Stage2 → Stage3 → Stage4***





***from\_step 3***

***→ load Stage1 inutilement → Stage3 → Stage4***





***from\_step 4***

***→ load Stage1 inutilement → Stage4***





***from\_step 5 + Confluence***

***→ load Stage1 inutilement → Stage5***





***from\_step 5 sans Confluence***

***→ load Stage1 inutilement → aucun stage → SUCCESS ?***



***Le cas le plus important sera ensuite :***



***RTS\_LINKS\_FILE absent***

***+***

***from\_step=4***



***Si le mock \_load\_step1\_result qui lève une exception fait effectivement échouer run\_pipeline, nous aurons la preuve empirique que Stage 4 dépend artificiellement d’un artefact Stage 1 dont il n’a pas besoin.***



***Après 17b, je regarderais séparément config.validate\_config() : il y a peut-être également une précondition inutile pour from\_step=2, car require\_excel=True est passé même lorsque RTS\_LINKS\_FILE est déjà disponible. Mais il faut lire/tester le runtime de validate\_config avant de conclure.***



***Aucun correctif n’est appliqué.***





***Le Test 17b confirme les comportements attendus de la matrice et fait apparaître deux défauts d’orchestration distincts.***



***Pour from\_step=3, 4 et 5, \_load\_step1\_result() est appelé alors que df\_links ne sera jamais utilisé. Ce n’est donc plus une hypothèse :***



***from\_step=3***

***→ load Stage1 ❌ inutile***

***→ Stage3***

***→ Stage4***





***from\_step=4***

***→ load Stage1 ❌ inutile***

***→ Stage4***





***from\_step=5 + Confluence***

***→ load Stage1 ❌ inutile***

***→ Stage5***



***Et le test d’absence d’artefact démontre l’impact : une reprise directe en Stage 3, 4 ou 5 retourne False si \_load\_step1\_result() échoue, alors que ces étapes n’ont aucune dépendance fonctionnelle à df\_links.***



***Le second défaut est encore plus clair :***



***from\_step=5***

***with\_confluence=False***



***produit :***



***validate\_config***

***ensure\_directories***

***\_load\_step1\_result***



***puis :***



***Pipeline terminée en 0s***

***result = True***



***sans exécuter aucune étape métier.***



***Donc nous avons bien :***



***succès vide possible avec --from-step 5 sans --with-confluence.***



***Les quatre tracebacks placés au début du fichier ne sont pas un nouveau problème : ce sont les FileNotFoundError volontairement injectés par notre harnais ; run\_pipeline() les attrape et retourne bien False.***



***État de l’orchestration après 17b***

***from\_step=1    ✅ cohérent***

***from\_step=2    ✅ chargement Stage1 nécessaire***

***from\_step=3    ❌ dépendance Stage1 artificielle***

***from\_step=4    ❌ dépendance Stage1 artificielle***

***from\_step=5    ❌ dépendance Stage1 artificielle***





***from\_step=5 sans Confluence***

&#x20;              ***❌ aucun travail mais succès=True***





***max\_documents → Stage2***

&#x20;              ***✅ correctement transmis***



***Le futur correctif, uniquement à documenter pour l’instant, sera probablement très simple conceptuellement :***



***if from\_step <= 1:***

&#x20;   ***df\_links = rts\_download.run()***

***elif from\_step == 2:***

&#x20;   ***df\_links = \_load\_step1\_result()***







***Ainsi, Stages 3–5 ne chargeraient plus le Stage 1.***



***Mais nous ne touchons toujours pas au code.***



***Il faut maintenant vérifier une dernière incohérence potentielle autour de :***



***config.validate\_config(require\_excel=from\_step <= 2)***



***Le Test 17b confirme :***



***from\_step 1 → require\_excel=True***

***from\_step 2 → require\_excel=True***

***from\_step 3 → False***

***from\_step 4 → False***

***from\_step 5 → False***



***Or pour from\_step=2, si RTS\_LINKS\_FILE existe déjà, l’Excel source initial n’est théoriquement plus nécessaire. Avant de conclure que la validation l’exige à tort, lisons le runtime réel.***



***Test 17c — préconditions runtime de validate\_config***



***Crée :***



***tests\_manual\\test\_17c\_validate\_config\_runtime.py***





***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17c\_validate\_config\_runtime.py > test\_17c\_output.txt 2>\&1***



***puis :***



***type test\_17c\_output.txt***

***Ce que nous voulons trancher***



***Principalement ceci :***



***from\_step=2***

***+***

***RTS\_LINKS\_FILE existe***

***+***

***REF\_FILE\_PATH absent***

2. Exécute le test
set PYTHONIOENCODING=utf-8 && python tests_manual\test_19h_notice_into_xml_parser.py > test_19h_output.txt 2>&1

Puis :

type test_19h_output.txt

Envoie-moi test_19h_output.txt.

Le point le plus important sera la combinaison :

Parser considère l'opération réussie : ?
JSON produit : ?
Marqueur NOTICE propagé dans JSON : ?
Marqueur NOTICE propagé dans TXT : ?

On l’ajoutera ensuite aux REMARQUES EKB_rpc avec tout le détail convenu, en distinguant bien comportement confirmé, impact Stage 3, conséquence RAG et correctif futur non appliqué.





Le Test 19h confirme exactement le scénario B envisagé.

Le vrai xml_parser.from_xml_to_json_safe() reçoit une notice XML non-FORMEX, affiche :

[xml_parser] 32013R0575 -> 0 élément(s)

mais retourne malgré tout :

True

et crée trois artefacts de sortie :

json\32013R0575.json          → []
txt\32013R0575_long.txt       → vide
txt\32013R0575_short.txt      → vide

Le point positif est important : le texte de la notice n’est pas injecté dans le corpus. Le marqueur THIS_IS_A_NOTICE_NOT_FORMEX n’apparaît ni dans le JSON ni dans les TXT.

Mais le défaut reste réel :

XML non-FORMEX
      ↓
Stage3 ne le rejette pas explicitement
      ↓
0 élément extrait
      ↓
JSON vide créé
TXT vides créés
      ↓
Stage3=True

Donc :

True dans Stage 3 ne garantit pas qu’un contenu réglementaire ait réellement été extrait.

Cela complète directement le Test 19g :

19g
Notice EUR-Lex
→ sauvée à tort sous xml\<CELEX>.xml
→ Stage2 succès


19h
ce faux XML arrive au parser
→ 0 élément
→ JSON/TXT vides
→ Stage3 succès

On a donc un faux succès en cascade, mais pas de contamination textuelle directe dans ce scénario.

Le warning est également confirmé dans Stage 3 :

XMLParsedAsHTMLWarning
BeautifulSoup(xml_content, "lxml")

Cela prouve que le parser traite encore l’XML avec le mode HTML de BeautifulSoup. Je le conserve comme fragilité confirmée, mais pas comme preuve de perte de structure : ce point demanderait un test comparatif dédié.

Toutes ces informations ont été ajoutées aux REMARQUES avec le niveau de détail convenu, y compris impact RAG, nuance méthodologique et correctifs futurs non appliqués.

Test 19i — que fait Stage 4 du JSON vide ?

Il faut maintenant fermer la chaîne :

faux XML
→ JSON []
→ Stage4 ?

L’objectif est de savoir si Stage 4 crée à son tour un _chunked.json vide et considère l’opération comme normale.

Crée :

notepad tests_manual\test_19i_empty_json_into_chunking.py


Puis :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19i_empty_json_into_chunking.py > test_19i_output.txt 2>&1

et :

type test_19i_output.txt

Le résultat décisif sera :

_chunked.json créé                         ?
_chunked.json contient liste vide          ?
0 chunk produit                            ?
Stage4 retourne une structure normale      ?
Récursion appelée après JSON vide          ?

Si tout est True, nous aurons fermé la chaîne complète :

notice non-FORMEX
    ↓
Stage2 succès
    ↓
faux XML
    ↓
Stage3 succès
    ↓
JSON []
    ↓
Stage4 succès structurel
    ↓
0 chunk

Ce serait un cas très clair de succès technique de pipeline avec couverture sémantique nulle pour le document.




Le Test 19i confirme le dernier maillon de la chaîne : Stage 4 considère un JSON vide comme une entrée normale.

Le runtime réel produit :

[chunking] 0 élément(s) -> 0 chunk(s) -> ...\32013R0575_chunked.json

puis retourne normalement :

{
    "initial_chunks": {
        "32013R0575": 0
    },
    "recursive": {
        "disabled_for_test": True
    }
}

Le fichier _chunked.json est effectivement créé et contient simplement []. Toutes les assertions sont positives, y compris le fait que la récursion est ensuite appelée.

Finding 19i — confirmé

Il faut distinguer deux choses :

Observabilité quantitative
✅ Stage4 indique bien 0 chunk


Politique de succès
❌ Stage4 ne considère pas 0 chunk comme un échec

Donc :

La présence d’un _chunked.json et l’exécution normale de chunking.run() ne garantissent pas qu’un document contribue réellement au corpus RAG.

La chaîne 19g → 19h → 19i est maintenant entièrement démontrée module par module :

STAGE 2 — Test 19g


Notice EUR-Lex non-FORMEX
        ↓
aucune manifestation détectée
        ↓
fallback rappelle la même URL notice
        ↓
xml\32013R0575.xml
= notice, pas FORMEX
        ↓
Stage2 considère néanmoins l'opération réussie




STAGE 3 — Test 19h


faux XML notice
        ↓
0 élément extrait
        ↓
json\32013R0575.json = []
TXT = vides
        ↓
from_xml_to_json_safe() = True




STAGE 4 — Test 19i


JSON []
        ↓
0 chunk
        ↓
32013R0575_chunked.json = []
        ↓
structure de retour normale
        ↓
récursion encore appelée

Il n’y a pas de contamination textuelle directe dans cette chaîne : la notice n’est pas injectée dans les chunks. Le problème est différent et plus silencieux : succès technique apparent avec couverture sémantique nulle.

J’ai ajouté tout le Test 19i aux REMARQUES avec les détails, nuances, impacts RAG et correctifs futurs non appliqués.

Test 19j — faux succès intégré Stage 2 → 3 → 4 → main.py

Nous avons maintenant démontré chaque maillon séparément. Le test suivant doit reproduire toute la chaîne dans un seul appel main.run_pipeline().

Objectif :

main.run_pipeline(from_step=2)
        ↓
Stage2 réel
notice → faux XML
        ↓
Stage3 réel
0 élément → JSON []
        ↓
Stage4 réel
0 chunk → _chunked.json []
        ↓
Pipeline terminée
        ↓
True ?

Aucun réseau réel et aucune écriture dans tes vraies données.

Crée :

notepad tests_manual\test_19j_end_to_end_zero_semantic_content.py



Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19j_end_to_end_zero_semantic_content.py > test_19j_output.txt 2>&1

puis :

type test_19j_output.txt

Le résultat décisif sera :

Pipeline retourne True                         ?
Notice XML stockée comme document             ?
JSON vide produit                             ?
_chunked.json vide produit                    ?
0 chunk dans le corpus                        ?
Notice appelée deux fois                      ?
Pipeline=True avec 0 contenu sémantique       ?

Si tout est True, nous aurons une preuve intégrée, dans un seul run, que le pipeline peut terminer avec succès alors qu’un CELEX traverse Stage 2, Stage 3 et Stage 4 en contribuant exactement zéro contenu sémantique au corpus RAG. Aucun correctif n’est appliqué.


Le Test 19j confirme la chaîne complète de bout en bout dans un seul run :

Stage 2
notice non-FORMEX
→ fallback XML = notice
→ succès apparent


Stage 3
faux XML
→ 0 élément
→ JSON []
→ TXT vides
→ succès apparent


Stage 4
JSON []
→ 0 chunk
→ _chunked.json []
→ structure de retour normale


main.py
→ "Pipeline terminée"
→ True

Toutes les assertions déterminantes sont True, notamment Pipeline=True avec 0 contenu sémantique.

Conclusion consolidée

Nous pouvons désormais affirmer expérimentalement :

Pipeline=True ne garantit ni qu’un CELEX ait été correctement téléchargé, ni qu’un XML réglementaire valide ait été obtenu, ni qu’un article ait été extrait, ni qu’un seul chunk ait été produit.

Dans ce test, le CELEX 32013R0575 possède pourtant toute une chaîne physique d’artefacts :

32013R0575\
├── eli_url.txt
├── xml\
│   └── 32013R0575.xml
├── json\
│   ├── 32013R0575.json
│   └── 32013R0575_chunked.json
└── txt\
    ├── 32013R0575_long.txt
    └── 32013R0575_short.txt

mais la couverture sémantique réelle est :

Articles extraits : 0
Chunks produits   : 0

C’est donc aussi une démonstration qu’une métrique du type :

dossier CELEX existe
XML existe
JSON existe
_chunked.json existe

serait insuffisante et trompeuse pour mesurer la couverture RAG.

Point méthodologique sur le log xml_parser

Le message :

[xml_parser] 32013R0575 -> 0 élément(s)

apparaît à la fin du fichier, après FIN, alors que Stage 4 avait déjà utilisé le JSON produit. Ce n’est pas un problème d’ordre métier : le test montre que joblib utilisait LokyBackend avec 16 workers, et la sortie stdout du worker a simplement été restituée tardivement.

Les deux warnings sont également confirmés dans le même run :

eli_scraper.py
BeautifulSoup(notice_response.content, "lxml")


xml_parser.py
BeautifulSoup(xml_content, "lxml")

avec XMLParsedAsHTMLWarning.

Je conserve bien la nuance dans REMARQUES :

XML parsé en mode HTML                 ✅ confirmé
warning runtime                        ✅ confirmé
perte effective de données à cause de cela
                                        ❓ non encore démontrée

Toutes les observations 19j, impacts RAG, nuances méthodologiques et correctifs futurs NON APPLIQUÉS ont été consignés dans les REMARQUES EKB_rpc.

Test 19k — paramètres de récursion ELI réellement actifs ou vestiges ?

Nous avions identifié en 19b0 que :

find_eli(
    ...,
    max_recursion=config.ELI_MAX_RECURSION,
    recursion_depth=0,
    ...
)

expose deux paramètres de récursion, mais aucun usage n’était visible dans le corps de la fonction.

Vérifions comportementalement qu’ils n’influencent effectivement pas la résolution actuelle.

Crée :

notepad tests_manual\test_19k_eli_recursion_parameters.py

Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19k_eli_recursion_parameters.py > test_19k_output.txt 2>&1

puis :

type test_19k_output.txt

Le résultat décisif sera notamment :

max_recursion=0 ne bloque pas la recherche       ?
recursion_depth=999 ne bloque pas la recherche   ?
Tous les scénarios essaient les mêmes URLs       ?

Si tout est True, nous pourrons reclasser les deux paramètres comme API/configuration inactive dans le runtime actuel, et vérifier ensuite si EKB_ELI_MAX_RECURSION donne aujourd’hui à l’utilisateur l’impression erronée qu’une profondeur de résolution ELI est réellement configurable. Aucun correctif ne sera appliqué.











Le Test 19k est confirmé et consigné dans les REMARQUES avec tous les détails utiles.

Les quatre scénarios, y compris les valeurs extrêmes :

max_recursion=0
recursion_depth=999

produisent exactement les mêmes trois appels :

/eli/reg/2013/575/2026-08-14
/eli/reg_del/2013/575/2026-08-14
/eli/reg_impl/2013/575/2026-08-14

et retournent tous None.

Cela permet maintenant de classer précisément :

max_recursion et recursion_depth sont des paramètres inactifs dans le runtime actuel de find_eli().

Les trois essais observés ne sont pas une récursion : ce sont trois variantes ELI successives (reg, reg_del, reg_impl). Le test confirme également que max_recursion=0 ne les désactive pas.

Le prochain test intéressant : 19l

Le résultat 19k fait apparaître une question plus importante pour ton objectif « dernière version disponible » :

find_eli()
   ↓
essaie uniquement des URLs datées
.../2026-08-14
   ↓
toutes 404
   ↓
None

Dans le test 19k, aucune URL ELI non datée n’a été tentée.

Il faut donc vérifier si, lorsqu’une URL datée échoue mais qu’une URL ELI de base serait disponible, find_eli() sait faire un fallback.

Test 19l — absence éventuelle de fallback ELI non daté

Crée :

notepad tests_manual\test_19l_eli_undated_fallback.py

Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19l_eli_undated_fallback.py > test_19l_output.txt 2>&1

puis :

type test_19l_output.txt

Le résultat déterminant sera :

Fallback non daté atteint                              ?
Fallback ELI non daté absent                           ?
find_eli retourne None malgré fallback disponible      ?

Si les deux dernières lignes sont True, cela démontrera un autre comportement important : l’échec de la résolution à une date précise provoque None sans tentative d’ELI de base, même lorsqu’un ELI non daté pourrait être disponible.

On devra ensuite examiner séparément si ce comportement est intentionnel pour obtenir la version applicable à une date donnée ou s’il nuit à l’objectif EKB_rpc de récupérer la version réglementaire disponible. Aucun correctif ne sera appliqué avant cet arbitrage.

Le Test 19l est confirmé et ajouté aux REMARQUES avec toute la nuance nécessaire.

Le comportement observé est exactement :

reference_date = 2026-08-14
        ↓
/eli/reg/2013/575/2026-08-14       → 404
/eli/reg_del/2013/575/2026-08-14   → 404
/eli/reg_impl/2013/575/2026-08-14  → 404
        ↓
aucun appel non daté
        ↓
find_eli() = None

Les URLs non datées n’ont jamais été tentées :

Nombre URLs non datées essayées : 0
Fallback non daté atteint : False

La nuance est importante : le test démontre l’absence du fallback dans le code exécuté, mais pas que l’URL EUR-Lex réelle non datée aurait effectivement répondu 200. Dans le test, cette disponibilité était simulée.

Je ne classe donc pas encore cela comme bug produit. Tout dépend du contrat attendu de reference_date :

si elle signifie « uniquement la version applicable exactement à cette date », l’absence de fallback peut être volontaire ;
si elle signifie plutôt « essaie cette date mais récupère au moins une version exploitable si possible », alors on a un risque de sous-couverture.
Test 19m — que fait find_eli() quand reference_date=None ?

Il faut maintenant savoir si le mode non daté existe déjà lorsque la date n’est pas fournie.

Crée :

notepad tests_manual\test_19m_eli_reference_date_none.py

Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19m_eli_reference_date_none.py > test_19m_output.txt 2>&1

puis :

type test_19m_output.txt

Ce test permettra de distinguer trois comportements possibles :

1. reference_date=None
   → URLs non datées
   => le runtime possède bien deux modes distincts.


2. reference_date=None
   → date ajoutée automatiquement
   => il n'existe peut-être pas réellement de mode non daté.


3. reference_date=None
   → comportement encore différent
   => on documentera exactement la logique réelle.

Ce point est important pour décider ensuite si 19l est un vrai défaut, une politique temporelle volontaire, ou simplement un manque de fallback entre deux modes déjà existants. Aucun correctif n’est appliqué.

Le Test 19m est confirmé comportementalement, et on peut maintenant le renforcer avec la lecture du runtime.

Le test montre que reference_date="2026-08-14" et reference_date=None produisent strictement les mêmes trois URLs datées. Aucun mode non daté n’est activé.

La raison apparaît directement dans le runtime actuel de find_eli() :

reference_date = reference_date or config.REFERENCE_DATE or _today()

Et la configuration historique fournie documente explicitement :

REFERENCE_DATE = None

avec le commentaire « None = date du jour ».

On peut donc désormais distinguer clairement les niveaux de preuve.

Finding 19m — désormais confirmé comportementalement + code-level

La logique effective est :

reference_date explicite
        │
        ├── valeur non vide
        │       ↓
        │   utilise cette date
        │
        └── None / vide
                ↓
        config.REFERENCE_DATE
                │
                ├── valeur configurée
                │       ↓
                │   utilise cette date
                │
                └── None / vide
                        ↓
                     _today()

Donc :

find_eli(..., reference_date=None)

ne signifie pas :

résoudre sans date

mais :

utiliser config.REFERENCE_DATE,
sinon la date du jour

Dans le run du 14 août 2026, cela explique exactement les URLs en /2026-08-14.

Autre élément important : scrape_from_tuple() appelle actuellement find_eli() sans lui passer de reference_date :

eli_url = find_eli(
    doc_type,
    int(year),
    int(number),
    proxies=proxies,
    session=session,
)

Cela signifie que le chemin normal Stage 2 dépend lui aussi de :

config.REFERENCE_DATE
ou
date du jour

et non d’une date explicitement transmise par le pipeline.

Conséquence supplémentaire pour la reproductibilité

Ce point est important pour EKB_rpc.

Si :

config.REFERENCE_DATE = None

alors deux exécutions identiques :

run du 14/08/2026
→ /2026-08-14


run du 15/08/2026
→ /2026-08-15

peuvent interroger des ressources ELI différentes sans que les données métier d’entrée aient changé.

Cela ne constitue pas nécessairement un bug : le commentaire de configuration indique que c’est volontairement le comportement « date du jour ». Mais il faut le considérer comme une propriété importante du pipeline pour :

la reproductibilité ;
l’audit réglementaire ;
la provenance des chunks ;
la capacité à expliquer quelle date juridique a servi à construire le corpus ;
le rejeu historique d’un run.

Tout cela est ajouté aux REMARQUES, sans correction.

Test 19n — priorité réelle de la date et évaluation de _today()

Le prochain test peut fermer complètement ce sujet avant de passer à une autre partie de Stage 2.

Nous allons vérifier les quatre contrats :

1. date explicite > config
2. config > _today()
3. None + config None → _today()
4. _today() est évalué à chaque appel de find_eli()

Ce dernier point permet de déterminer si la date est figée une fois pour tout le run ou calculée individuellement pour chaque document.

Crée :

notepad tests_manual\test_19n_eli_reference_date_precedence.py

Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19n_eli_reference_date_precedence.py > test_19n_output.txt 2>&1

puis :

type test_19n_output.txt

Le résultat le plus important sera :

Priorité explicit > config                 ?
Priorité config > today                    ?
None + config None appelle _today          ?
_today est évalué par appel find_eli       ?

Si la dernière ligne est True, nous saurons que la date par défaut n’est pas figée au lancement du pipeline : elle est recalculée dans chaque invocation de find_eli(). En pratique, cela ne change presque rien pour un run ordinaire de quelques minutes, mais c’est pertinent pour les runs très longs qui traverseraient minuit, ainsi que pour la reproductibilité/audit.

Aucun correctif n’est appliqué.


Le Test 19n est entièrement concluant. Les quatre assertions sont True, et la hiérarchie réelle de résolution de date est désormais confirmée comportementalement.

1. reference_date explicite
          ↓ priorité
2. config.REFERENCE_DATE
          ↓ priorité
3. _today()

Les scénarios A et B le démontrent directement : 2030-03-03 écrase 2040-04-04, tandis que 2040-04-04 est utilisée lorsque la date explicite vaut None.

Le résultat le plus intéressant concerne les scénarios C et D :

Premier appel  → 2099-01-01
Deuxième appel → 2099-01-02
Nombre appels à _today() : 2
_today est évalué par appel find_eli : True

On peut donc conclure :

Lorsque ni l’appelant ni la configuration ne fixent de date, EKB_rpc ne possède pas une date de référence unique figée pour le run : la date est déterminée individuellement à chaque appel de find_eli().

Ce n’est pas nécessairement un bug isolément, mais c’est une propriété importante pour la reproductibilité réglementaire. Un run suffisamment long pour traverser minuit pourrait théoriquement faire :

Document A
→ résolution au 2026-08-14


              minuit


Document B
→ résolution au 2026-08-15

et les deux documents appartiendraient pourtant au même run/corpus.

Pour un RAG réglementaire, cela concerne surtout la provenance temporelle : il faut pouvoir savoir à quelle date chaque ressource a été résolue, et idéalement pouvoir reproduire exactement un corpus historique.

J’ai consigné ce résultat avec tous les détails dans les REMARQUES, sans appliquer de correction.

Test 19o — plusieurs documents d’un même Stage 2 peuvent-ils utiliser des dates différentes ?

19n le démontre au niveau de find_eli(). Je propose maintenant de confirmer le comportement au niveau d’un même eli_scraper.run(), avec deux documents.

Nous allons simuler un changement de jour entre deux appels, tout en exécutant Stage 2 de manière synchrone pour rendre le test parfaitement déterministe.

Crée :

notepad tests_manual\test_19o_stage2_reference_date_per_document.py

Puis exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19o_stage2_reference_date_per_document.py > test_19o_output.txt 2>&1

et :

type test_19o_output.txt

Le résultat décisif sera :

_today appelé au moins une fois par document       ?
Premier document utilise première date             ?
Deuxième document utilise seconde date             ?
Un même Stage2 peut utiliser plusieurs dates        ?

Si la dernière assertion est True, on aura transformé le risque théorique de 19n en preuve comportementale au niveau d’un même Stage 2 : un seul run peut effectivement avoir plusieurs dates de référence lorsque REFERENCE_DATE=None.

Aucun correctif n’est appliqué.


Memory updated

Le Test 19o corrigé est pleinement concluant. Cette fois, le vrai eli_scraper.run() a bien traité deux documents dans le même Stage 2, avec uniquement le parallélisme rendu synchrone pour rendre le changement de date déterministe.

Les résultats sont exactement ceux recherchés :

Retour Stage2 : [False, False]
Nombre appels _today : 2


Regulation 2013/575
→ 3 URLs avec 2099-12-31


Directive 2013/36
→ 3 URLs avec 2100-01-01

et toutes les assertions sont True :

_today appelé exactement une fois par document : True
Premier document utilise première date : True
Deuxième document utilise seconde date : True
Un même Stage2 peut utiliser plusieurs dates : True
Les deux documents ont été tentés : True

Conclusion consolidée 19m → 19n → 19o

On peut maintenant écrire dans les REMARQUES avec un niveau de preuve fort :

Lorsque config.REFERENCE_DATE=None, la date de référence ELI n'est pas figée au niveau du run ou du Stage 2. Elle est évaluée individuellement lors de chaque appel à find_eli(). Par conséquent, un même Stage 2 peut utiliser plusieurs dates de référence si la date système change entre deux documents.

La chaîne de preuve est désormais complète :

19m
None ne signifie pas "sans date"
→ None devient la date du jour


19n
_today() est réévalué à chaque find_eli()
→ propriété confirmée au niveau fonction


19o
deux documents dans le même eli_scraper.run()
→ document A = date 1
→ document B = date 2

Le [False, False] de 19o est attendu : toutes les réponses HTTP étaient synthétiquement en 404. Il ne remet pas en cause le finding temporel.

Le premier 19o qui échouait sur output_path reste bien conservé dans les REMARQUES comme tentative invalide du harnais, et le résultat corrigé le remplace comme référence pour ce finding.

Je considère maintenant le sous-sujet date de référence Stage 2 suffisamment audité pour avancer.

Test 19p — sélection d'une LegalResource et statut in_force

Le prochain point est plus important juridiquement.

Le runtime actuel fait ceci lorsqu'il trouve des ressources ELI :

if len(resources) == 1:
    return resources[0]

Donc une ressource unique est retournée sans appel à is_in_force_eli(). En revanche, avec plusieurs ressources, elles sont examinées en ordre inverse et le premier statut jugé True est retourné. Si aucune n'est jugée en vigueur, le code finit néanmoins par :

return resources[-1]

Le comportement code-level est visible dans le runtime audité.

Il faut maintenant le confirmer comportementalement.

Crée :

notepad tests_manual\test_19p_eli_resource_selection.py

Exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19p_eli_resource_selection.py > test_19p_output.txt 2>&1

puis :

type test_19p_output.txt

Les deux résultats les plus importants seront :

Resource unique retournée sans contrôle statut                    ?
Toutes FALSE mais une resource est quand même retournée           ?

Si les deux sont True, nous aurons un finding beaucoup plus important pour un corpus réglementaire : find_eli() peut sélectionner une ressource sans avoir établi qu'elle est en vigueur, voire après avoir explicitement établi que toutes les candidates testées ne le sont pas.

Ce point aurait un impact direct sur la fraîcheur et la validité juridique du contenu remis au RAG. Aucun correctif n’est appliqué.

Le Test 19p est pleinement concluant et il confirme un problème de contrat juridique dans find_eli().

Les six assertions sont True. En particulier, une ressource unique est retournée sans aucun appel à is_in_force_eli(), et lorsque deux ressources sont toutes les deux déclarées False, la fonction retourne néanmoins R2, c’est-à-dire la dernière ressource de la liste.

Le comportement confirmé est donc :

1 seule LegalResource
        ↓
aucun contrôle in_force
        ↓
ressource retournée




plusieurs LegalResource
        ↓
test en ordre inverse
        ↓
une True trouvée ?
   ├─ oui → retourne cette ressource
   └─ non → retourne quand même resources[-1]

Cela correspond également au runtime capturé précédemment : find_eli() retourne immédiatement resources[0] lorsqu’il n’y en a qu’une, puis, pour plusieurs ressources, teste is_in_force_eli() en ordre inverse avant de finir par return resources[-1] si aucun test positif n’aboutit.

Conséquence pour EKB_rpc

Il faut désormais éviter une formulation telle que :

find_eli() a réussi
= la version en vigueur a été trouvée

Ce n’est pas ce que garantit la fonction.

Le contrat réel est plutôt :

find_eli() a réussi
= une ressource ELI a été sélectionnée

Son statut juridique peut être :

IN_FORCE vérifié       → possible
NOT_IN_FORCE vérifié   → possible malgré tout
statut non vérifié     → possible

C’est particulièrement important puisque le commentaire du runtime parle de « préférence à la dernière ressource déclarée comme en vigueur », mais le fallback final reste une ressource qui peut avoir échoué à ce critère.

Pour un corpus RAG censé représenter le droit actuellement applicable, le risque est direct : une ressource hors vigueur peut théoriquement devenir la source des articles et des chunks. En revanche, si EKB_rpc vise une collecte historique/exhaustive, récupérer cette ressource peut être légitime — mais il faut alors impérativement distinguer « trouvée », « sélectionnée » et « en vigueur ».

J’ai consigné 19p dans les REMARQUES avec cette nuance, les quatre scénarios, les implications RAG et les correctifs futurs non appliqués.

Test 19q — que signifie réellement is_in_force_eli() ?

L’ancien registre de remarques indiquait déjà une hypothèse importante : l’absence de eli:in_force serait considérée comme True.

Mais conformément à notre méthode, nous allons maintenant le confirmer sur le runtime actuel, et vérifier aussi les erreurs HTTP et les pages ELI invalides.

Crée :

notepad tests_manual\test_19q_is_in_force_contract.py

Puis exécute :

set PYTHONIOENCODING=utf-8 && python tests_manual\test_19q_is_in_force_contract.py > test_19q_output.txt 2>&1

et :

type test_19q_output.txt

Le résultat le plus critique sera :

Statut explicite IN_FORCE -> True       ?
Statut explicite différent -> False     ?
Statut absent -> True                   ?
Page sans LegalResource ...             ?
HTTP 500 lève RequestException          ?

Si Statut absent -> True est confirmé, le problème de 19p devient encore plus précis : True ne voudrait pas nécessairement dire « EUR-Lex indique que la ressource est en vigueur », mais pourrait aussi vouloir dire « aucune information eli:in_force n’a été trouvée ».

Ce serait une confusion entre :

TRUE / IN_FORCE

et :

UNKNOWN / STATUS_ABSENT

qui est particulièrement risquée pour le filtrage d’un corpus réglementaire destiné à un LLM/RAG.

Aucun correctif n’est appliqué.

Le Test 19q est concluant et il renforce nettement le finding 19p.

Le runtime réel de is_in_force_eli() montre explicitement cette logique :

in_force_meta = soup.find("meta", attrs={"property": "eli:in_force"})
if in_force_meta is None:
    return True

Donc l’absence totale de métadonnée eli:in_force est assimilée à True.

Les résultats confirment la matrice suivante :

LegalResource + IN_FORCE explicite       → True
LegalResource + NOT_IN_FORCE             → False
LegalResource + statut absent            → True
Pas de LegalResource                     → False
Erreur HTTP                              → exception HTTPError

Le résultat le plus important est :

Statut explicite IN_FORCE -> True : True
Statut absent -> True : True
Statut absent est distingué de IN_FORCE : False

Autrement dit :

True ne signifie pas nécessairement « EUR-Lex indique explicitement que cette ressource est en vigueur ». Il peut aussi signifier « aucune information eli:in_force n’a été trouvée ».

C’est une confusion entre :

IN_FORCE

et :

UNKNOWN
Lien avec le Test 19p

Cela rend le comportement 19p plus problématique.

Avec plusieurs ressources :

find_eli()
    ↓
is_in_force_eli(candidate)

et désormais :

statut explicitement IN_FORCE
        → True


statut absent / inconnu
        → True aussi

Donc une ressource dont le statut est simplement inconnu peut être sélectionnée comme si elle avait passé positivement le contrôle « in force ».

En ajoutant le fallback 19p :

ressource unique
→ aucun contrôle


plusieurs ressources
→ UNKNOWN peut être considéré True


toutes explicitement False
→ une ressource est quand même retournée

Le contrat actuel de find_eli() ne peut donc absolument pas être interprété comme :

"me retourne une ressource juridiquement en vigueur"
Impact RAG

Pour un corpus destiné à représenter le droit courant, il faut idéalement conserver au moins quatre états distincts :

IN_FORCE
NOT_IN_FORCE
UNKNOWN
ERROR

Le booléen actuel compresse ces états de façon trop agressive.

Toutes ces conclusions, ainsi que les nuances et correctifs futurs non appliqués, sont maintenant consignées dans les REMARQUES EKB_rpc.

Test 19r — erreur de contrôle in_force dans find_eli()

Le Test 19q montre aussi que is_in_force_eli() laisse remonter les erreurs HTTP :

HTTP 500
→ HTTPError

La question suivante est donc :

Que fait find_eli() lorsqu’une des ressources existe, mais que la vérification de son statut provoque une exception réseau ?

Il faut tester si l’erreur :

1. arrête complètement find_eli()
2. est ignorée et la ressource suivante est testée
3. aboutit malgré tout au fallback resources[-1]

Crée :

notepad tests_manual\test_19r_find_eli_in_force_errors.py







***Est-ce que :***



***validate\_config(require\_excel=True)***



***refuse quand même la reprise ?***



***Si oui, nous aurions une deuxième dépendance artificielle :***



***Stage2 a besoin de RTS\_LINKS\_FILE***

&#x20;       ***↓***

***RTS\_LINKS\_FILE existe***

&#x20;       ***↓***

***mais validation exige encore TEXTS\_EURLEX.xlsx***

&#x20;       ***↓***

***reprise bloquée inutilement***



***Si validate\_config() ne vérifie l’Excel que de façon suffisamment intelligente, alors aucune anomalie supplémentaire.***



***Après 17c, nous pourrons décider s’il faut un petit test comportemental 17d ou considérer l’orchestration globale suffisamment auditée. Aucun correctif n’est appliqué.***







***Le Test 17c confirme l’incohérence de reprise du Stage 2, mais avec une nuance importante sur l’état actuel du projet.***






***Aujourd’hui, dans ton environnement :***



***TEXTS\_EURLEX.xlsx        existe ✅***

***data\\RTS\_links.xlsx      n'existe pas ❌***



***Donc la configuration réelle passe correctement :***



***require\_excel=True  -> problems=\[]***

***require\_excel=False -> problems=\[]***



***Le défaut apparaît dans un scénario de reprise parfaitement légitime : RTS\_links.xlsx existe déjà mais l’Excel source n’est plus disponible.***



***Le runtime fait en effet deux choses contradictoires.***



***main.py sait reprendre Stage 2 à partir du résultat Stage 1 :***



***def \_load\_step1\_result():***

&#x20;   ***if config.RTS\_LINKS\_FILE.is\_file():***

&#x20;       ***return pd.read\_excel(config.RTS\_LINKS\_FILE, ...)***

&#x20;   ***return rts\_download.load\_reference\_excel(config.REF\_FILE\_PATH)***



***Mais avant cela :***



***config.validate\_config(***

&#x20;   ***require\_excel=from\_step <= 2***

***)***



***et validate\_config(True) ne vérifie que :***



***if require\_excel and not REF\_FILE\_PATH.is\_file():***

&#x20;   ***problems.append(...)***



***Il ne regarde jamais RTS\_LINKS\_FILE.***



***On obtient donc potentiellement :***



***--from-step 2***

&#x20;      ***↓***

***RTS\_links.xlsx disponible ✅***

&#x20;      ***↓***

***TEXTS\_EURLEX.xlsx absent***

&#x20;      ***↓***

***validate\_config refuse ❌***

&#x20;      ***↓***

***\_load\_step1\_result()***

***n'est même jamais atteint***



***C’est bien une précondition artificielle de reprise.***



***Deux autres précisions issues de 17c***



***L’ancienne mention CONFLUENCE\_BASE\_URL était une hypothèse de notre harnais. Dans le runtime, le vrai paramètre est :***



***CONFLUENCE\_URL***



***Donc l’affichage :***



***CONFLUENCE\_BASE\_URL = '<ABSENT>'***



***n’est pas un bug produit.***



***Par ailleurs, MAX\_DEPTH et RTS\_DOWNLOAD\_DEPTH sont tous deux configurables par variables d’environnement :***



***EKB\_MAX\_DEPTH***

***EKB\_RTS\_DOWNLOAD\_DEPTH***



***avec valeur par défaut 4.***



***Ils ne sont simplement pas exposés comme arguments de main.py.***



***Test 17d — reproduction comportementale de la reprise Stage 2***



***Je propose un dernier test ciblé pour transformer l’incohérence de code en preuve d’exécution.***



***Il ne touche pas aux vrais fichiers.***



***Crée :***



***tests\_manual\\test\_17d\_stage2\_resume\_precondition.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17d\_stage2\_resume\_precondition.py > test\_17d\_output.txt 2>\&1***



***et :***



***type test\_17d\_output.txt***



***Le résultat décisif sera le CAS B :***



***REF absent***

***RTS présent***



***Si nous obtenons :***



***validate\_config(True) -> erreur Excel***

***run\_pipeline -> False***

***Stage2 jamais appelé***



***alors la dépendance artificielle sera empiriquement démontrée.***



***Après ce test, il restera un sujet d’orchestration qui mérite probablement un contrôle séparé : --with-confluence=True peut demander l’exécution de Confluence alors que validate\_config() ne valide les paramètres Confluence que lorsque CONFLUENCE\_ENABLED=True. Mais je préfère ne pas mélanger ce sujet avec la reprise Stage 2.***







***Le Test 17d confirme sans ambiguïté le défaut de reprise Stage 2. Dans le cas B, RTS\_LINKS\_FILE existe bien, mais l’absence de REF\_FILE\_PATH fait échouer validate\_config(True) ; run\_pipeline() retourne False et Stage 2 n’est jamais appelé.***



***Le contrat réel est donc incohérent :***



***\_load\_step1\_result()***

&#x20;   ***accepte :***

&#x20;   ***RTS\_links.xlsx OU TEXTS\_EURLEX.xlsx***





***validate\_config(from\_step=2)***

&#x20;   ***exige :***

&#x20;   ***TEXTS\_EURLEX.xlsx***



***Le cas A confirme en même temps que, lorsque les deux existent, RTS\_links.xlsx est bien prioritaire ; le cas C confirme que le fallback vers l’Excel source fonctionne ; le cas D échoue correctement lorsque les deux sources sont absentes.***



***Finding à conserver***



***Je classerais cela comme un défaut d’orchestration confirmé, et non comme un défaut des modules métiers :***



***Stage 2 resume***

***RTS présent + REF absent***

&#x20;       ***↓***

***artefact suffisant disponible***

&#x20;       ***↓***

***validation refuse***

&#x20;       ***↓***

***reprise impossible***



***Le correctif futur, toujours non appliqué, devrait conceptuellement valider :***



***RTS\_LINKS\_FILE.is\_file() or REF\_FILE\_PATH.is\_file()***



***pour une reprise Stage 2, plutôt qu’exiger systématiquement REF\_FILE\_PATH.***



***À ce stade les défauts de reprise confirmés sont :***



***from\_step=2***

***❌ REF\_FILE exigé même si RTS\_LINKS\_FILE suffit***





***from\_step=3***

***❌ chargement Stage1 inutile et bloquant***





***from\_step=4***

***❌ chargement Stage1 inutile et bloquant***





***from\_step=5***

***❌ chargement Stage1 inutile et bloquant***





***from\_step=5 sans --with-confluence***

***❌ aucun stage métier exécuté mais succès=True***



***Il reste un dernier point d’orchestration que je vérifierais avant de fermer main.py : la relation entre --with-confluence et CONFLUENCE\_ENABLED.***



***Nous avons observé que main.py fait :***



***if with\_confluence:***

&#x20;   ***confluencer.run()***



***alors que validate\_config() ne vérifie les paramètres Confluence que lorsque :***



***CONFLUENCE\_ENABLED == True***



***Mais avant d’appeler cela un bug, il faut vérifier si confluencer.run() possède lui-même une garde.***



***Test 17e — contrat --with-confluence / CONFLUENCE\_ENABLED***



***Crée :***



***tests\_manual\\test\_17e\_confluence\_activation\_contract.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17e\_confluence\_activation\_contract.py > test\_17e\_output.txt 2>\&1***



***et :***



***type test\_17e\_output.txt***



***Ce test doit nous dire si nous avons réellement :***



***CONFLUENCE\_ENABLED=False***

***+***

***--with-confluence***

&#x20;       ***↓***

***main appelle quand même confluencer.run()***

&#x20;       ***↓***

***et confluencer.run() tente éventuellement***

***une connexion non validée***



***ou si confluencer.run() possède sa propre protection.***



***Après 17e, nous devrions pouvoir fermer l’audit de l’orchestrateur main.py proprement, avec les remarques obsolètes séparées des défauts réellement observés dans le runtime actuel.***

















***Le Test 17e permet de corriger notre hypothèse précédente : Confluence possède bien sa propre garde de sécurité. confluencer.run() lève immédiatement une RuntimeError si CONFLUENCE\_ENABLED=False, avant même de construire ConfluenceClient. Le client lui-même répète cette garde puis vérifie URL, espace, utilisateur et mot de passe.***



***Donc ce scénario :***



***--with-confluence***

***+***

***CONFLUENCE\_ENABLED=False***



***ne peut pas conduire à une connexion réseau non validée.***



***En revanche, il existe bien une incohérence de contrat entre les trois niveaux :***



***main.py***

&#x20;   ***--with-confluence=True***

&#x20;   ***→ décide d'appeler Stage 5***





***validate\_config()***

&#x20;   ***→ ne valide Confluence que si***

&#x20;     ***CONFLUENCE\_ENABLED=True***





***confluencer.run()***

&#x20;   ***→ refuse l'exécution si***

&#x20;     ***CONFLUENCE\_ENABLED=False***



***Un point méthodologique important : le sous-test MAIN / with\_confluence de 17e remplace confluencer.run() par un fake. Par conséquent :***



***CONFLUENCE\_ENABLED=False***

***with\_confluence=True***

***result=True***



***ne signifie pas que le pipeline réel réussirait. Cela prouve seulement que main.py appelle bien Stage 5 indépendamment de CONFLUENCE\_ENABLED.***



***Avec le vrai confluencer.run(), le comportement attendu est plutôt :***



***validate\_config***

***→ aucune erreur Confluence***

&#x20;  ***car CONFLUENCE\_ENABLED=False***





***main***

***→ voit --with-confluence***





***Stage 5***

***→ confluencer.run()***





***confluencer.run()***

***→ RuntimeError :***

&#x20; ***"Publication Confluence désactivée..."***





***run\_pipeline***

***→ capture l'exception***

***→ False***



***Donc je classerais cela comme incohérence d’activation / UX, pas comme faille de validation réseau.***



***Le futur contrat devrait probablement choisir une seule source de vérité :***



***Option A***

***--with-confluence***

***→ exige CONFLUENCE\_ENABLED=True***

***→ validation explicite avant exécution***





***ou***





***Option B***

***--with-confluence***

***→ devient lui-même le déclencheur***

***→ validate\_config vérifie alors***

&#x20; ***les paramètres Confluence à partir du flag CLI***



***Aucun changement pour l’instant.***



***Test 17f — comportement réel sans réseau***



***On peut confirmer le dernier maillon sans aucun accès Confluence, puisque la garde CONFLUENCE\_ENABLED=False intervient avant toute session réseau.***



***Crée :***



***tests\_manual\\test\_17f\_confluence\_real\_guard.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_17f\_confluence\_real\_guard.py > test\_17f\_output.txt 2>\&1***



***et :***



***type test\_17f\_output.txt***



***J’attends :***



***CAS A***

***from\_step=5***

***with\_confluence=False***

***→ True***

***→ aucun travail***





***CAS B***

***from\_step=5***

***with\_confluence=True***

***CONFLUENCE\_ENABLED=False***

***→ RuntimeError capturée***

***→ False***



***Si c’est confirmé, nous pourrons fermer l’audit de main.py avec une distinction propre entre : défauts de reprise confirmés, incohérences d’activation, comportements corrects, et anciennes remarques devenues obsolètes.***





















***Le Test 17f ferme proprement le sujet Confluence dans l’orchestrateur. Le traceback affiché en tête du fichier est attendu : confluencer.run() lève bien RuntimeError: Publication Confluence désactivée dans la configuration, puis run\_pipeline() capture cette exception et retourne False. Il ne s’agit donc pas d’un crash non géré.***



***Les deux comportements sont maintenant prouvés :***



***from\_step=5***

***with\_confluence=False***

***→ aucun stage métier***

***→ "Pipeline terminée"***

***→ True                       ❌ succès vide***





***from\_step=5***

***with\_confluence=True***

***CONFLUENCE\_ENABLED=False***

***→ Stage 5 appelé***

***→ garde confluencer.run()***

***→ RuntimeError capturée***

***→ False                      ✅ protection correcte***



***Audit main.py : je le considère fermé***



***Le bilan actuel est :***



***from\_step=1***

***✅ exécution Stage1 → Stage4 cohérente***





***from\_step=2***

***✅ utilise RTS\_LINKS\_FILE en priorité s'il existe***

***❌ validation exige quand même REF\_FILE\_PATH***

&#x20;  ***même lorsque RTS\_LINKS\_FILE suffirait***





***from\_step=3***

***❌ charge inutilement Stage1***

***❌ peut échouer si artefact Stage1 absent***





***from\_step=4***

***❌ même dépendance artificielle***





***from\_step=5***

***❌ même dépendance artificielle***

***❌ sans --with-confluence : succès sans travail***





***Confluence***

***✅ vraie garde réseau/config présente***

***⚠ --with-confluence et CONFLUENCE\_ENABLED***

&#x20;  ***constituent deux mécanismes d'activation distincts***





***Depth***

***✅ MAX\_DEPTH et RTS\_DOWNLOAD\_DEPTH existent***

***⚠ pas d'option CLI --depth dans le runtime actuel***



***Aucun correctif n’a été appliqué.***



***Il y a cependant une vérification d’intégration très importante à faire avant de quitter complètement l’orchestration.***



***Le Test 17c nous a montré que, dans ton état actuel :***



***config.RTS\_LINKS\_FILE***

***= data\\RTS\_links.xlsx***





***mais :***





***exists = False***



***Or \_load\_step1\_result() compte précisément sur ce fichier pour reprendre Stage 2.***



***Il faut donc vérifier le contrat suivant :***



***rts\_download.run()***

&#x20;      ***↓***

***produit-il réellement***

***config.RTS\_LINKS\_FILE ?***

&#x20;      ***↓***

***data\\RTS\_links.xlsx***



***Si Stage 1 enregistre son résultat ailleurs, ou seulement le retourne en mémoire, alors le mécanisme de reprise serait théoriquement correct dans main.py mais non alimenté par Stage 1.***



***Test 18a — contrat de persistance Stage 1 → reprise Stage 2***



***Crée :***



***tests\_manual\\test\_18a\_stage1\_persistence\_contract.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18a\_stage1\_persistence\_contract.py > test\_18a\_output.txt 2>\&1***



***et :***



***type test\_18a\_output.txt***

***Pourquoi ce test est important***



***Nous voulons distinguer trois possibilités :***



***A. Stage1 écrit bien data\\RTS\_links.xlsx***

&#x20;  ***→ contrat de reprise cohérent ✅***





***B. Stage1 écrit un XLSX, mais ailleurs***

&#x20;  ***→ main cherche le mauvais artefact ❌***





***C. Stage1 retourne seulement le DataFrame***

&#x20;  ***→ exécution complète fonctionne en mémoire***

&#x20;  ***→ reprise ultérieure Stage2 impossible sans artefact ❌***



***Il permettra aussi de comprendre pourquoi data\\RTS\_links.xlsx est actuellement absent : simple état du poste, ou problème du contrat Stage 1 → orchestrateur.***



***Après ce test, nous pourrons réellement quitter l’orchestration et passer au prochain axe global de robustesse.***











***Le Test 18a permet de reclasser favorablement le contrat Stage 1 → Stage 2 : au niveau du runtime, Stage 1 est bien conçu pour persister son résultat exactement à l’endroit attendu par main.\_load\_step1\_result().***



***Le point décisif est :***



***output\_excel = data\_path / Path(config.RTS\_LINKS\_FILE).name***

***df\_final.to\_excel(***

&#x20;   ***output\_excel,***

&#x20;   ***sheet\_name="RTS\_links",***

&#x20;   ***index=False,***

***)***



***et rts\_download.run() appelle process\_rts\_documents(..., data\_path=config.DATA\_PATH, ...). Avec la configuration actuelle :***



***DATA\_PATH      = ...\\data***

***RTS\_LINKS\_FILE = ...\\data\\RTS\_links.xlsx***



***le fichier produit est donc bien :***



***...\\data\\RTS\_links.xlsx***



***Ce que nous pouvons conclure***



***Les scénarios que nous envisagions se reclassent ainsi :***



***A. Stage1 écrit data\\RTS\_links.xlsx***

&#x20;  ***✅ supporté par le runtime***





***B. Stage1 écrit l'Excel ailleurs***

&#x20;  ***❌ non supporté par le code observé***





***C. Stage1 retourne seulement le DataFrame***

&#x20;  ***❌ faux : une persistance Excel existe bien***



***Il y a donc cohérence de chemin entre :***



***rts\_download***

&#x20;     ***↓***

***data\\RTS\_links.xlsx***

&#x20;     ***↓***

***main.\_load\_step1\_result()***



***Le fait que le fichier soit actuellement absent — et qu’aucun .xlsx ne soit présent sous data — ne permet pas de conclure à un défaut. Cela signifie simplement qu’à l’état actuel du répertoire, aucun résultat Stage 1 persistant n’est présent. Il peut avoir été nettoyé, ne pas avoir encore été régénéré dans cette baseline, ou une exécution précédente ne pas être arrivée jusqu’à l’écriture.***



***Je conserverais donc dans les REMARQUES :***



***Contrat de persistance Stage1→Stage2 cohérent au niveau code ; absence actuelle de RTS\_links.xlsx constatée mais non attribuable à un bug sur la seule base du Test 18a.***



***Il reste néanmoins intéressant de transformer cela en preuve comportementale, exactement comme nous l’avons fait pour les autres modules.***



***Test 18b — persistance réelle + relecture Stage 2***



***Avant d’écrire un harnais qui appelle réellement process\_rts\_documents(), je préfère inspecter cette fonction complète, car c’est elle qui contient les téléchargements récursifs et l’écriture finale. Cela évite de fabriquer un mock basé sur une ancienne hypothèse.***



***Crée :***



***tests\_manual\\test\_18b0\_process\_rts\_runtime.py***



***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18b0\_process\_rts\_runtime.py > test\_18b0\_output.txt 2>\&1***



***puis :***



***type test\_18b0\_output.txt***



***Avec ce résultat, je construirai le 18b comportemental sans réseau pour prouver exactement :***



***DataFrame source***

&#x20;  ***↓***

***process\_rts\_documents réel***

&#x20;  ***↓***

***RTS\_links.xlsx réellement créé***

&#x20;  ***↓***

***colonnes réellement persistées***

&#x20;  ***↓***

***main.\_load\_step1\_result()***

&#x20;  ***↓***

***DataFrame relu identique / pertes éventuelles***



***Ce dernier point est intéressant aussi pour vérifier que les colonnes de relations Related\_to\_\* survivent réellement au cycle mémoire → Excel → reprise, ce qui est plus important pour ton objectif réglementaire que la simple présence physique du fichier. Aucun correctif n’est appliqué.***

















***Le résultat est simple : le Test 18b0 n’a pas été exécuté, car Windows ne trouve pas le script :***



***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc\\tests\_manual\\test\_18b0\_process\_rts\_runtime.py***



***L’erreur est explicitement :***



***\[Errno 2] No such file or directory***



***Donc ce n’est ni un défaut EKB\_rpc, ni un échec de rts\_download. Le fichier de test n’a simplement pas encore été créé à cet emplacement.***



***Depuis :***



***C:\\Users\\amine\\Documents\\EURLEX-1008\\ekb rpc***



***vérifie d’abord :***



***dir tests\_manual***



***Puis crée le fichier :***



***notepad tests\_manual\\test\_18b0\_process\_rts\_runtime.py***





***Enregistre, ferme Notepad, puis vérifie :***



***dir tests\_manual\\test\_18b0\_process\_rts\_runtime.py***



***Tu dois voir le fichier dans le résultat.***



***Ensuite seulement :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18b0\_process\_rts\_runtime.py > test\_18b0\_output.txt 2>\&1***



***puis :***



***type test\_18b0\_output.txt***



***Il n’y a donc aucune nouvelle remarque produit à ajouter à REMARQUES pour l’instant ; seulement une note méthodologique éventuelle : Test 18b0 non exécuté lors de la première tentative — script absent.***



















***Le Test 18b0 confirme le contrat de persistance, mais révèle surtout un point structurel important dans le Stage 1.***



***process\_rts\_documents() n’alimente df\_final qu’avec les liens extraits des PDF sources :***



***extracted\_links.append(***

&#x20;   ***extract\_links(result, pdf\_dir)***

***)***



***Puis :***



***all\_links = pd.concat(extracted\_links, ignore\_index=True)***

***df\_final = pd.merge(df, all\_links, on="filename", how="left")***



***En revanche, download\_related\_rts\_recursive() télécharge les descendants et construit l’arbre du manifeste, mais ne retourne que :***



***{***

&#x20;   ***"attempted": ...,***

&#x20;   ***"downloaded": ...,***

&#x20;   ***"visited\_files": ...***

***}***



***Il ne renvoie aucune relation à fusionner dans df\_final.***



***Autrement dit, le comportement apparent est :***



***PDF seed***

***├── lien vers B  ─────────────→ RTS\_links.xlsx ✅***

***│***

***└── récursion***

&#x20;   ***└── PDF B***

&#x20;       ***└── lien vers C ──────→ PDF téléchargé ✅***

&#x20;                                ***manifest ✅***

&#x20;                                ***RTS\_links.xlsx ? NON***



***Et cela peut avoir une conséquence directe sur Stage 2 : eli\_scraper construit ses documents liés à partir des colonnes Related\_to\_Type, Related\_to\_Year et Related\_to\_Number du DataFrame reçu. Un acte découvert uniquement à profondeur 2 ou plus dans les PDF risque donc d’être téléchargé comme PDF par Stage 1 sans entrer dans la chaîne ELI → FORMEX/XML → JSON → chunks.***



***Je ne classe pas encore cela définitivement comme défaut produit avant la reproduction comportementale. Le Test 18b suivant va précisément le démontrer ou l’infirmer.***



***Test 18b — round-trip Stage 1 + relations récursives***



***Il utilise le vrai process\_rts\_documents() et le vrai BFS récursif, mais remplace uniquement le réseau et la lecture physique des liens PDF.***



***Crée :***



***notepad tests\_manual\\test\_18b\_stage1\_roundtrip\_recursive\_links.py***









***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18b\_stage1\_roundtrip\_recursive\_links.py > test\_18b\_output.txt 2>\&1***



***et :***



***type test\_18b\_output.txt***

***Ce que j’attends de ce test***



***Le contrôle positif devrait donner :***



***RTS\_links.xlsx créé                         True***

***B relation directe présente mémoire        True***

***B relation directe présente Excel          True***

***B présente après \_load\_step1\_result        True***



***Cela validera complètement le round-trip :***



***Stage1 mémoire***

***→ XLSX***

***→ reprise main.py***



***La partie décisive sera ensuite :***



***C téléchargé récursivement                  True***

***C présent dans manifest                     True***





***C présent dans RTS\_links mémoire             ?***

***C présent dans RTS\_links Excel               ?***

***C présent après reprise Stage2               ?***



***Si les trois dernières valeurs sont False, nous aurons démontré empiriquement que :***



***RTS\_DOWNLOAD\_DEPTH > 1 étend le téléchargement des PDF, mais n’étend pas le graphe de relations transmis aux étapes ELI/XML/JSON.***



***Ce serait un finding important pour le moteur réglementaire et pour le futur RAG : le disque pourrait contenir des documents réglementaires récursivement découverts que le knowledge corpus ne connaît pas réellement.***



***Enfin, D non téléchargé à recursive\_depth=3=True vérifiera aussi la sémantique de profondeur Stage 1 : source = profondeur 1, B = 2, C = 3. Aucun correctif n’est appliqué.***











***Le Test 18b confirme définitivement un défaut fonctionnel important du Stage 1.***



***Avec le graphe synthétique :***



***SOURCE 32013L0036***

***└── B = 32014R0530***

&#x20;   ***└── C = 32017R1486***

&#x20;       ***└── D = 32018R0688***



***et recursive\_depth=3, le comportement réel est :***



***SOURCE depth 1  ✅***

***B      depth 2  ✅ téléchargé***

***C      depth 3  ✅ téléchargé***

***D      depth 4  ✅ non téléchargé***



***La sémantique de profondeur Stage 1 est donc cohérente : la racine compte comme niveau 1.***



***Mais le problème majeur est ailleurs.***



***La récursion PDF n’alimente pas le graphe transmis à Stage 2***



***Le manifeste contient correctement :***



***32013L0036***

***└── 32014R0530***

&#x20;   ***└── 32017R1486***



***et les trois PDF sont physiquement présents :***



***in\_RTS\\32013L0036.pdf***

***in\_RTS\\32014R0530.pdf***

***in\_RTS\\32017R1486.pdf***



***Pourtant, le DataFrame final ne contient que :***



***32013L0036 → 32014R0530***



***Et les résultats sont exactement :***



***C téléchargé récursivement          True***

***C présent dans manifest             True***





***C présent dans RTS\_links mémoire    False***

***C présent dans RTS\_links Excel      False***

***C présent après reprise Stage2      False***



***Nous pouvons donc maintenant conclure :***



***RTS\_DOWNLOAD\_DEPTH > 1 étend le téléchargement physique des PDF et le manifeste, mais n’étend pas le graphe de relations transmis au Stage 2.***



***C’est un défaut produit confirmé, pas une simple hypothèse de code.***



***Ce qui fonctionne correctement***



***Le round-trip de persistance est en revanche solide :***



***DataFrame mémoire***

***→ RTS\_links.xlsx***

***→ main.\_load\_step1\_result()***



***La relation directe B=32014R0530 est conservée à chaque étape, et même la colonne métier synthétique Business\_column=KEEP\_ME survit au cycle Excel.***



***Donc il faut bien distinguer :***



***Persistance des données présentes dans df\_final      ✅***

***Construction exhaustive de df\_final récursif         ❌***

***Conséquence pour le futur RAG***



***C’est particulièrement problématique pour ton objectif de knowledge base réglementaire :***



***PDF descendant découvert***

&#x20;       ***↓***

***téléchargé sur disque***

&#x20;       ***↓***

***présent dans download\_manifest.json***

&#x20;       ***↓***

***absent de RTS\_links.xlsx***

&#x20;       ***↓***

***Stage2 ne le voit potentiellement pas***

&#x20;       ***↓***

***pas d'ELI***

***pas de FORMEX/XML***

***pas de JSON***

***pas de chunks***

&#x20;       ***↓***

***document absent du corpus RAG***



***Autrement dit, la présence physique d’un PDF dans in\_RTS ne garantit absolument pas que le règlement correspondant entre dans le knowledge corpus.***



***C’est une distinction importante à inscrire dans REMARQUES.***



***Test 18c — prouver l’omission directement à l’entrée de Stage 2***



***Le dernier maillon à démontrer est maintenant simple : vérifier que eli\_scraper.\_related\_documents() transforme bien la relation directe B en document ELI à traiter, mais ne peut évidemment pas produire C puisqu’il n’est pas présent dans RTS\_links.xlsx.***



***Crée :***



***notepad tests\_manual\\test\_18c\_stage2\_related\_documents.py***







***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18c\_stage2\_related\_documents.py > test\_18c\_output.txt 2>\&1***



***et :***



***type test\_18c\_output.txt***



***Si nous obtenons :***



***SOURCE transmis à Stage2                  True***

***B relation directe transmis à Stage2      True***

***C descendant récursif transmis à Stage2   False***



***alors nous aurons la preuve complète de bout en bout :***



***récursion Stage1***

***→ PDF C téléchargé***

***→ manifest C présent***

***→ RTS\_links C absent***

***→ Stage2 C absent***



***À ce moment-là, le défaut pourra être considéré entièrement démontré jusqu’à l’entrée ELI, sans avoir modifié le moindre code fonctionnel.***





***Le Test 18c confirme exactement le dernier maillon manquant. À partir de RTS\_links, Stage 2 prépare uniquement deux documents : la source 32013L0036 et sa relation directe 32014R0530. Le descendant récursif 32017R1486 n’est pas transmis.***



***On a donc désormais une preuve complète :***



***Stage 1***

***32013L0036***

***└── 32014R0530***

&#x20;   ***└── 32017R1486***





***PDF téléchargés***

***✅ source***

***✅ 32014R0530***

***✅ 32017R1486***





***download\_manifest.json***

***✅ source → B → C***





***RTS\_links.xlsx***

***✅ source → B***

***❌ B → C***





***\_load\_step1\_result()***

***✅ B***

***❌ C***





***eli\_scraper.\_related\_documents()***

***✅ B***

***❌ C***





***Stage 2 ELI***

***✅ source***

***✅ B***

***❌ C***



***La conclusion peut donc être formulée sans réserve :***



***RTS\_DOWNLOAD\_DEPTH > 1 étend le téléchargement physique des PDF et le manifeste, mais pas le corpus réglementaire réellement propagé vers ELI/XML/JSON/chunking.***



***C’est particulièrement important pour le RAG : voir un PDF dans data\\in\_RTS ou dans download\_manifest.json ne signifie pas que son acte est réellement intégré à la knowledge base.***



***Je classerais ce finding comme majeur, car il crée un écart entre deux notions de couverture :***



***Couverture téléchargement PDF***

***≠***

***Couverture knowledge corpus***



***Le futur correctif, toujours non appliqué, devrait faire remonter les relations trouvées à chaque profondeur, par exemple sous une forme conceptuelle :***



***source\_celex***

***parent\_celex***

***target\_celex***

***depth***

***source\_url***

***target\_url***

***discovery\_source***



***puis transmettre cet ensemble complet à Stage 2.***



***Il reste un point Stage 1 qui mérite d’être vérifié avant de le fermer : process\_rts\_documents() utilise un shared\_related\_urls commun à tous les documents sources. Le code saute immédiatement une URL déjà visitée :***



***if download\_link in visited\_urls:***

&#x20;   ***continue***



***Cela peut dédupliquer correctement les téléchargements, mais potentiellement supprimer une relation/provenance supplémentaire dans le manifeste lorsque deux parents distincts pointent vers le même acte.***



***Exemple :***



***A ──→ X***

***B ──→ X***



***Le bon comportement serait idéalement :***



***télécharger X une seule fois ✅***

***mais conserver :***

***A → X ✅***

***B → X ✅***



***Or le code pourrait actuellement conserver uniquement la première arête rencontrée dans le manifeste.***



***Je propose donc le Test 18d — déduplication vs perte de provenance multi-parent avant de considérer Stage 1 totalement clos.***







***On poursuit avec le Test 18d — déduplication globale vs perte de provenance multi-parent.***



***L’objectif est de vérifier ce cas :***



***A ──→ X***

***B ──→ X***



***avec shared\_related\_urls commun aux deux seeds.***



***Nous voulons distinguer :***



***Téléchargement de X***

***→ 1 seule fois ✅ souhaitable***





***Relations conservées***

***→ A → X ?***

***→ B → X ?***



***Si une seule des deux relations apparaît dans le manifeste, alors la déduplication réseau détruit de la provenance réglementaire.***



***Crée :***



***notepad tests\_manual\\test\_18d\_shared\_url\_provenance.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18d\_shared\_url\_provenance.py > test\_18d\_output.txt 2>\&1***



***et :***



***type test\_18d\_output.txt***



***Le résultat le plus intéressant sera probablement cette combinaison :***



***X téléchargé exactement une fois             True***

***Manifest conserve A -> X                     True***

***Manifest conserve B -> X                     False***

***RTS\_links conserve les deux relations        True***



***Si c’est ce qu’on obtient, la conclusion sera subtile mais importante :***



***la déduplication globale évite correctement un second téléchargement, mais le manifeste de récursion perd une provenance multi-parent, tandis que RTS\_links.xlsx peut conserver les deux relations directes parce que extract\_links() est exécuté séparément pour chaque seed.***



***Cela signifierait que download\_manifest.json n’est pas un graphe réglementaire exhaustif : c’est avant tout une trace d’exécution/téléchargement, dont la structure dépend de l’ordre dans lequel les sources sont traitées.***



***On vérifiera précisément cela avec ton résultat avant de fermer Stage 1.***









***Le Test 18d confirme un point important : download\_manifest.json n’est pas un graphe réglementaire exhaustif. C’est essentiellement une trace de téléchargement récursif, influencée par l’ordre de traitement.***



***Avec :***



***A = 32013L0036 ──→ X = 32014R0530***

***B = 32013R0575 ──→ X = 32014R0530***



***on obtient bien :***



***X téléchargé exactement une fois       ✅***





***Manifest :***

***A → X                                  ✅***

***B → X                                  ❌***





***RTS\_links.xlsx :***

***A → X                                  ✅***

***B → X                                  ✅***



***La cause est désormais très claire :***



***if download\_link in visited\_urls:***

&#x20;   ***continue***



***visited\_urls étant partagé entre tous les seeds, lorsque A traite X en premier, B ne crée ensuite aucune arête vers X dans le manifeste.***



***Les statistiques deviennent elles aussi dépendantes de l’ordre :***



***A : attempted=1, downloaded=1, visited\_files=2***

***B : attempted=0, downloaded=0, visited\_files=1***



***alors que les deux sources citent réellement X.***



***Interprétation correcte des deux artefacts***



***Il faut désormais documenter :***



***RTS\_links.xlsx***

***→ représentation des relations directes***

&#x20; ***extraites des PDF seeds***

***→ conserve A→X et B→X***





***download\_manifest.json***

***→ arbre des téléchargements effectivement déclenchés***

***→ déduplique les URLs globalement***

***→ ne conserve pas nécessairement toutes les provenances***



***Donc :***



***Le manifeste ne doit pas être utilisé comme graphe juridique de référence sans transformation supplémentaire.***



***Pour un RAG ou un knowledge graph, c’est important : utiliser le manifeste tel quel ferait perdre des relations du type « plusieurs actes citent le même acte X ».***



***Le futur design devrait séparer :***



***NODES***

***X téléchargé une seule fois***





***EDGES***

***A → X***

***B → X***



***Autrement dit :***



***déduplication réseau       ✅***

***déduplication des arêtes   ❌ à éviter***



***Je ferais un dernier petit test pour fermer définitivement le Stage 1 : vérifier que cette perte est effectivement dépendante de l’ordre des seeds.***



***Test 18e — ordre des seeds et manifeste***



***Crée :***



***notepad tests\_manual\\test\_18e\_manifest\_order\_dependence.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_18e\_manifest\_order\_dependence.py > test\_18e\_output.txt 2>\&1***



***et :***



***type test\_18e\_output.txt***



***J’attends :***



***Ordre A,B :***

***A → X  True***

***B → X  False***





***Ordre B,A :***

***A → X  False***

***B → X  True***





***Manifest change avec l'ordre : True***



***Si c’est confirmé, nous pourrons fermer le Stage 1 avec une conclusion très nette :***



***RTS\_links.xlsx est l’artefact relationnel direct ; download\_manifest.json est un artefact d’exécution non déterministe vis-à-vis de l’ordre des seeds et ne doit pas être assimilé à un graphe exhaustif.***





***Le Test 18e confirme définitivement la dépendance du manifeste à l’ordre des seeds. Avec l’ordre A puis B, seul A → X apparaît ; avec B puis A, seul B → X apparaît, tandis que X n’est téléchargé qu’une fois dans les deux cas.***



***La formulation exacte à retenir est importante : le manifeste n’est pas aléatoire. Pour un ordre d’entrée donné, son comportement est déterministe. En revanche, la provenance qu’il représente dépend de l’ordre des seeds.***



***Ordre A,B                    Ordre B,A***





***A                            B***

***└── X                        └── X***





***B                            A***

***└── \[rien]                   └── \[rien]***



***Donc download\_manifest.json est bien une trace/arbre d’exécution du téléchargement, et non un graphe juridique exhaustif.***



***Stage 1 : audit fermé***



***Nous pouvons désormais considérer rts\_download clos pour le périmètre actuel :***



***Lecture / normalisation Excel                 ✅***





***Extraction des relations directes seed        ✅***





***Persistance RTS\_links.xlsx                    ✅***





***Round-trip :***

***mémoire → XLSX → \_load\_step1\_result            ✅***





***Récursion PDF                                  ✅***

***racine=depth1, enfant=depth2, etc.***





***Déduplication réseau                           ✅***

***une même URL n'est téléchargée qu'une fois***





***Propagation des relations depth>1             ❌***

***les descendants sont téléchargés,***

***mais non ajoutés à RTS\_links.xlsx***





***Propagation vers Stage2                       ❌***

***les descendants depth>1 n'arrivent pas à ELI***





***Manifest multi-parent                         ❌***

***une seule provenance conservée***





***Manifest indépendant de l'ordre               ❌***

***la provenance retenue dépend du seed***

***traité en premier***



***Les Tests 18b, 18c, 18d et 18e transforment donc les anciennes remarques purement statiques sur cette zone en findings comportementaux confirmés.***



***Il faut aussi corriger une ancienne remarque dans REMARQUES : la partie de R-033 disant qu’une reprise --from-step 2 « recharge le fichier source et perd les Related\_to\_\* » est devenue obsolète dans le runtime actuel. \_load\_step1\_result() relit maintenant RTS\_links.xlsx lorsqu’il existe. Le vrai défaut restant est celui que nous venons de prouver : les relations depth>1 n’entrent jamais dans RTS\_links.xlsx en premier lieu.***











***On passe au Stage 2 — premier point à tester : --max-documents***



***Le runtime actuel construit :***



***all\_docs = pd.concat(\[main, related], ...)***



***donc les documents sources sont placés avant les documents liés. Ensuite scrape\_documents\_parallel() applique :***



***doc\_tuples = doc\_tuples\[:limit]***



***Cela soulève une question précise : si tu lances par exemple :***



***python main.py --max-documents 5***



***et que tu as 19 documents sources, les cinq places pourraient toutes être consommées par les sources, avec zéro document lié testé.***



***Ce n’est pas nécessairement un bug puisque l’option est décrite comme une limite « utile pendant les tests ELI », mais il faut connaître exactement sa sémantique.***



***Test 19a — sémantique de limit***



***Crée :***



***notepad tests\_manual\\test\_19a\_eli\_limit\_semantics.py***





***Le Test 19a confirme exactement la sémantique actuelle de --max-documents.***



***Dans le dataset synthétique, l’ordre réel est :***



***S1***

***S2***

***S3***

***R1***

***R2***

***R3***



***et la limite est appliquée directement sur cette liste. Ainsi limit=3 traite les trois sources et aucune relation ; la première relation n’arrive qu’à limit=4.***



***Finding 19a***



***Je le classerais comme comportement confirmé / risque de couverture de test, pas comme bug fonctionnel certain :***



***--max-documents=N***

***≠ N documents sources + leurs relations***





***--max-documents=N***

***= les N premiers documents de all\_docs***

&#x20; ***après concaténation/dédoublonnage***

&#x20; ***avec les sources avant les relations***



***Les résultats le montrent sans ambiguïté : limit=1/2/3/4/6/None donnent respectivement 1, 2, 3, 4, 6 et 6 documents, dans cet ordre strict.***



***Conséquence : sur un run limité où le nombre de sources est supérieur ou égal à la limite, aucun acte lié n’est exercé. Pour les tests, cela peut donner l’impression que Stage 2 fonctionne alors que le chemin « relation → ELI » n’a jamais été testé. Pour un corpus RAG réellement produit avec une telle limite, cela créerait une sous-couverture systématique des actes liés.***



***Aucun correctif à appliquer pour l’instant ; il faut surtout documenter la sémantique.***



***Prochain test : 19b0 — contrat de succès/échec du Stage 2***



***Le point le plus important maintenant est de savoir comment eli\_scraper.run() réagit lorsqu’un ou plusieurs documents échouent : est-ce que Stage 2 remonte l’échec au pipeline, ou continue-t-il avec un résultat partiel en donnant une impression de succès ?***



***Crée :***



***notepad tests\_manual\\test\_19b0\_eli\_runtime\_contract.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19b0\_eli\_runtime\_contract.py > test\_19b0\_output.txt 2>\&1***



***et :***



***type test\_19b0\_output.txt***



***Avec ce test, on pourra ensuite construire un 19b comportemental sans réseau avec, par exemple :***



***doc A → succès***

***doc B → échec***

***doc C → succès***



***et vérifier si Stage 2 rapporte réellement :***



***2 succès / 1 échec***



***ou s’il retourne malgré tout un succès global. C’est important pour la fiabilité du pipeline et pour éviter qu’un corpus RAG partiellement téléchargé soit considéré comme complet. Aucun correctif n’est appliqué.***





***Le Test 19b0 confirme que le Stage 2 possède un contrat de retour par document, mais aucun contrat de succès global.***



***eli\_scraper.run() retourne directement :***



***return scrape\_documents\_parallel(...)***



***donc un List\[bool]. scrape\_from\_tuple() retourne False lorsque l’ELI est introuvable, et True uniquement lorsque scrape\_eli\_content() retourne un chemin. Mais run() ne compte pas les False, ne lève pas d’exception en cas d’échec partiel ou total et n’émet pas de synthèse globale.***



***On a donc potentiellement :***



***\[True, True, True]    → 3 succès***

***\[True, False, True]   → succès partiel***

***\[False, False]        → échec total***

***\[]                    → aucun document traité***



***sans différence de contrôle au niveau de eli\_scraper.run() lui-même.***



***Autre remarque code-level à conserver : find\_eli() expose max\_recursion et recursion\_depth, mais le corps de fonction affiché dans ce runtime ne les utilise pas. Je le garde comme paramètres de récursion apparemment inactifs, à qualifier séparément si nécessaire.***



***Le point critique maintenant est de vérifier ce que fait l’orchestrateur avec ces quatre situations.***



***Test 19b — propagation du statut Stage 2 vers main.py***



***Crée :***



***notepad tests\_manual\\test\_19b\_eli\_failure\_propagation.py***





***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19b\_eli\_failure\_propagation.py > test\_19b\_output.txt 2>\&1***



***puis :***



***type test\_19b\_output.txt***



***Le résultat décisif sera de comparer :***



***ALL\_SUCCESS***

***PARTIAL\_FAILURE***

***ALL\_FAILURE***

***EMPTY***



***Si les quatre donnent tous :***



***pipeline=True***

***Stage3 exécuté=True***

***Stage4 exécuté=True***



***alors que seule une exception donne pipeline=False, nous aurons démontré un défaut important :***



***pour main.py, un False Stage 2 n’est pas un échec ; seul un événement exceptionnel interrompant l’appel l’est.***



***Cela signifierait qu’un corpus ELI totalement vide ou partiellement incomplet pourrait être suivi d’un Stage 3/4 et d’un message final « Pipeline terminée », ce qui serait particulièrement dangereux pour interpréter la couverture du corpus RAG. Aucun correctif n’est appliqué.***









***Le Test 19b confirme un défaut d’orchestration majeur.***



***eli\_scraper.run() distingue correctement les résultats au niveau document :***



***ALL\_SUCCESS      \[True, True, True]***

***PARTIAL\_FAILURE  \[True, False, True]***

***ALL\_FAILURE      \[False, False, False]***

***EMPTY            \[]***



***Mais main.run\_pipeline() traite ces quatre cas exactement de la même manière : Stage 3 est exécuté, puis Stage 4, puis le pipeline retourne True.***



***Le comportement réel démontré est donc :***



***Stage 2 retourne \[True, True, True]***

&#x20;   ***→ Stage3***

&#x20;   ***→ Stage4***

&#x20;   ***→ Pipeline terminée***

&#x20;   ***→ True***





***Stage 2 retourne \[True, False, True]***

&#x20;   ***→ Stage3***

&#x20;   ***→ Stage4***

&#x20;   ***→ Pipeline terminée***

&#x20;   ***→ True***





***Stage 2 retourne \[False, False, False]***

&#x20;   ***→ Stage3***

&#x20;   ***→ Stage4***

&#x20;   ***→ Pipeline terminée***

&#x20;   ***→ True***





***Stage 2 retourne \[]***

&#x20;   ***→ Stage3***

&#x20;   ***→ Stage4***

&#x20;   ***→ Pipeline terminée***

&#x20;   ***→ True***



***Seule une exception change le flux :***



***Stage2 lève RuntimeError***

&#x20;   ***→ run\_pipeline capture***

&#x20;   ***→ False***

&#x20;   ***→ Stage3 non exécuté***

&#x20;   ***→ Stage4 non exécuté***



***Le traceback placé au début du fichier est donc attendu : il correspond à notre exception synthétique et elle est correctement capturée par run\_pipeline().***



***Finding 19b***



***La formulation à conserver dans REMARQUES serait :***



***Le contrat de résultat de Stage 2 (List\[bool]) n’est pas consommé par l’orchestrateur. Pour main.py, un échec fonctionnel signalé par False n’est pas un échec de pipeline ; seule une exception interrompt l’exécution.***



***C’est plus grave que la simple absence d’un compteur d’erreurs.***



***Le cas le plus extrême est :***



***3 documents demandés***

***↓***

***0 téléchargement ELI réussi***

***↓***

***\[False, False, False]***

***↓***

***Stage3 exécuté***

***↓***

***Stage4 exécuté***

***↓***

***"Pipeline terminée"***

***↓***

***True***



***Donc le statut global peut annoncer un succès alors que 100 % du Stage 2 courant a échoué.***



***Conséquence particulière pour le RAG***



***Le risque n’est pas seulement d’avoir un corpus incomplet.***



***Il y a potentiellement un risque encore plus problématique :***



***Run précédent***

***data/input contient des documents valides***

&#x20;       ***↓***

***nouveau Run***

***Stage2 échoue totalement***

&#x20;       ***↓***

***main continue***

&#x20;       ***↓***

***Stage3/4 scannent data/input***

&#x20;       ***↓***

***anciens artefacts éventuellement retraités***

&#x20;       ***↓***

***Pipeline=True***



***Dans ce cas, le résultat pourrait mélanger :***



***l’état du disque d’un ancien run ;***

***l’échec du run courant ;***

***un statut final de succès.***



***On aurait alors un problème de run lineage / fraîcheur, pas seulement de couverture.***



***Ce point n’est pas encore démontré comportementalement. C’est précisément ce que je testerais maintenant.***



***Test 19c — artefacts anciens après échec total Stage 2***



***L’objectif est de répondre à cette question :***



***Si Stage 2 échoue complètement, Stage 3 et Stage 4 peuvent-ils quand même travailler sur des artefacts déjà présents dans data\\input ?***



***Pour éviter tout réseau et ne rien toucher à tes vraies données, on utilise un répertoire temporaire.***



***Avant d’écrire le test comportemental, je préfère vérifier les chemins exacts parcourus par les run() actuels de Stage 3 et Stage 4.***



***Crée :***



***notepad tests\_manual\\test\_19c0\_downstream\_input\_contract.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19c0\_downstream\_input\_contract.py > test\_19c0\_output.txt 2>\&1***



***et :***



***type test\_19c0\_output.txt***



***Avec ce résultat, nous pourrons construire le 19c comportemental exactement adapté au runtime, sans fabriquer une structure de fichiers approximative.***



***L’objectif final sera de tester :***



***artefact OLD préexistant***

***+***

***Stage2 = \[False, False, False]***

&#x20;       ***↓***

***Stage3 voit OLD ?***

&#x20;       ***↓***

***Stage4 voit/produit à partir de OLD ?***

&#x20;       ***↓***

***pipeline=True ?***



***Si oui, nous aurons démontré un défaut encore plus important :***



***l’absence de séparation entre les artefacts d’un run courant et ceux des runs précédents permet à un pipeline ELI en échec de continuer sur des données anciennes tout en annonçant un succès.***



***Aucun correctif n’est appliqué à ce stade.***













***Le Test 19c0 confirme la précondition du scénario « données anciennes retraitées ». Les deux modules aval travaillent bien sur l’état persistant global de data\\input et non sur une liste d’artefacts produits par le Stage 2 du run courant.***



***Concrètement :***



***xml\_parser.run()***

***→ data\\input***

***→ tous les sous-répertoires***





***chunking.run()***

***→ data\\input***

***→ tous les sous-répertoires***

***→ tous les JSON non \*\_chunked.json***



***Stage 4 lance en plus sa récursion de références après ce scan initial.***



***Combiné au Test 19b, nous avons déjà au niveau code :***



***Stage2 = \[False, False, False]***

&#x20;       ***↓***

***main ne bloque pas***

&#x20;       ***↓***

***Stage3 scanne tout data\\input***

&#x20;       ***↓***

***Stage4 scanne tout data\\input***



***Il reste maintenant à prouver qu’un JSON préexistant avant le run est réellement rechunké pendant ce run en échec.***



***Test 19c — réutilisation d’un artefact ancien après échec Stage 2***



***Ce test :***



***n’utilise aucun réseau ;***

***n’écrit rien dans ton vrai data\\input ;***

***utilise un dossier temporaire ;***

***fait retourner \[False, False, False] au vrai point d’appel Stage 2 ;***

***utilise le vrai scan Stage 3 en neutralisant seulement la conversion XML ;***

***utilise le vrai chunking initial Stage 4 ;***

***neutralise uniquement la récursion réseau de Stage 4.***



***Crée :***



***notepad tests\_manual\\test\_19c\_stale\_artifact\_reprocessing.py***







***Exécute :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19c\_stale\_artifact\_reprocessing.py > test\_19c\_output.txt 2>\&1***



***puis :***



***type test\_19c\_output.txt***

***Le résultat décisif***



***Si nous obtenons :***



***Stage2 = échec total                         True***

***Ancien dossier vu par Stage3                True***

***Ancien JSON chunké par Stage4               True***

***Contenu stale présent dans chunks           True***

***Pipeline retourne succès ...                True***



***alors la chaîne sera complètement démontrée :***



***artefact d'un ancien run***

&#x20;       ***↓***

***nouveau Stage2 = 0 succès***

&#x20;       ***↓***

***main ignore l'échec***

&#x20;       ***↓***

***Stage3 rescane l'ancien dossier***

&#x20;       ***↓***

***Stage4 produit de nouveaux chunks***

***à partir de l'ancien JSON***

&#x20;       ***↓***

***Pipeline=True***



***Ce serait un P0/P1 de fiabilité du corpus selon la politique de production retenue, car le pipeline ne permettrait plus de distinguer clairement « données générées pendant ce run » et « données héritées d’un run précédent ».***



***Aucun correctif n’est appliqué.***





***Le Test 19c confirme un défaut majeur de fraîcheur et d’isolation des runs.***



***Le scénario reproduit est exactement celui que nous redoutions :***



***Ancien JSON présent avant le run***

&#x20;       ***↓***

***Stage 2 courant = \[False, False, False]***

&#x20;       ***↓***

***main.py ignore l'échec fonctionnel***

&#x20;       ***↓***

***Stage 3 parcourt quand même l'ancien dossier***

&#x20;       ***↓***

***Stage 4 trouve l'ancien JSON***

&#x20;       ***↓***

***3 nouveaux chunks sont générés***

&#x20;       ***↓***

***OLD\_STALE\_ARTIFACT apparaît dans les chunks***

&#x20;       ***↓***

***Pipeline terminée***

&#x20;       ***↓***

***True***



***Tout cela est confirmé dans le résultat.***



***Le point le plus probant est :***



***Stage2 = échec total : True***

***Ancien dossier vu par Stage3 : True***

***Ancien JSON chunké par Stage4 : True***

***Contenu stale présent dans chunks : True***

***Pipeline retourne succès malgré Stage2 totalement en échec : True***



***Nuance méthodologique***



***Dans ce test, le scan Stage 3 est réel, mais la conversion XML→JSON elle-même est neutralisée. En revanche, le chunking Stage 4 du JSON ancien est réel.***



***Nous pouvons donc affirmer sans extrapolation :***



***Un artefact JSON hérité d’un ancien run peut être rechunké pendant un nouveau run dont Stage 2 a totalement échoué, et ce nouveau run peut néanmoins retourner True.***



***C’est suffisant pour établir le problème de fraîcheur.***



***Impact RAG***



***C’est plus grave qu’un simple document manquant :***



***Corpus incomplet***

&#x20;   ***→ on manque une information***





***Corpus stale présenté comme succès***

&#x20;   ***→ on peut répondre avec une ancienne version***

&#x20;     ***tout en croyant traiter le run courant***



***Pour un corpus réglementaire, le deuxième cas est particulièrement dangereux : une ancienne version d’un règlement peut rester active dans le pipeline sans signal clair que l’enrichissement courant a échoué.***



***Je classerais donc :***



***Run isolation        ❌***

***Freshness guarantee  ❌***

***Stage lineage        ❌***

***Global success       ❌***

***Stale-data blocking  ❌***



***Le correctif futur reste uniquement documenté : staging/run ID, manifeste des artefacts réellement produits pendant le run, validation avant promotion, et interdiction aux stages aval de scanner aveuglément tout data\\input.***



***Prochaine vérification Stage 2 : un True signifie-t-il réellement qu’un contenu a été téléchargé ?***



***Il reste un contrat potentiellement encore plus important dans eli\_scraper.***



***Aujourd’hui :***



***scrape\_from\_tuple(...)***

&#x20;   ***return scrape\_eli\_content(...) is not None***



***Mais scrape\_eli\_content() peut appeler :***



***\_download\_manifestations(...)***



***ou :***



***\_fallback\_direct\_formats(...)***



***puis écrire eli\_url.txt et retourner le chemin.***



***Il faut vérifier si ces helpers peuvent échouer sur tous les XML/PDF/HTML mais laisser scrape\_eli\_content() retourner quand même un chemin, donc :***



***aucune manifestation utile téléchargée***

***mais***

***scrape\_from\_tuple() == True***



***Ce serait très important pour la métrique de couverture.***



***Test 19d0 — contrat des téléchargements internes ELI***



***Crée :***



***notepad tests\_manual\\test\_19d0\_eli\_download\_contract.py***





***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19d0\_eli\_download\_contract.py > test\_19d0\_output.txt 2>\&1***



***et :***



***type test\_19d0\_output.txt***



***L’objectif est de déterminer si le contrat actuel est :***



***True = au moins une manifestation réellement récupérée***



***ou seulement :***



***True = scrape\_eli\_content a terminé et créé un dossier***



***Si c’est le second cas, le List\[bool] du Stage 2 surestime encore davantage la couverture réelle. Aucun correctif n’est appliqué.***



***Le Test 19d0 confirme au niveau du runtime que le booléen Stage 2 ne signifie pas “une manifestation réglementaire a été récupérée”.***



***\_download\_manifestations() compte bien les succès par format et peut parfaitement retourner :***



***{"xml": 0, "pdf": 0, "html": 0}***



***car chaque échec de téléchargement est capturé individuellement. Mais scrape\_eli\_content() n’utilise pas ces statistiques : après l’appel, il écrit eli\_url.txt et retourne str(doc\_path).***



***Le fallback présente la même faiblesse contractuelle : \_fallback\_direct\_formats() tente PDF/HTML/XML, absorbe les erreurs HTTP, mais retourne None et aucune statistique permettant à l’appelant de savoir qu’aucun fichier n’a été obtenu.***



***Le contrat réel est donc potentiellement :***



***Page ELI trouvée                     ✅***

***CELEX identifié                      ✅***

***Notice XML EUR-Lex accessible        ✅***





***FORMEX/XML téléchargé                ❌***

***PDF téléchargé                       ❌***

***HTML téléchargé                      ❌***





***eli\_url.txt écrit                    ✅***

***scrape\_eli\_content() != None         ✅***

***scrape\_from\_tuple()                  True***



***C’est une surestimation potentielle de la couverture Stage 2.***



***Et elle se combine avec le défaut 19b :***



***"True" Stage2***

&#x20;   ***peut ne pas garantir de contenu utile***





***puis***





***main.py***

&#x20;   ***n'analyse même pas les True/False***



***Il faut maintenant le démontrer comportementalement.***



***Test 19d — True avec zéro manifestation téléchargée***



***Crée :***



***notepad tests\_manual\\test\_19d\_false\_positive\_success.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19d\_false\_positive\_success.py > test\_19d\_output.txt 2>\&1***



***et :***



***type test\_19d\_output.txt***



***Le résultat décisif sera :***



***scrape\_eli\_content retourne un chemin                  True***

***0 manifestation utile après scrape\_eli\_content        True***

***scrape\_from\_tuple retourne True                        True***

***scrape\_from\_tuple=True avec 0 manifestation utile     True***



***Si c’est confirmé, nous pourrons formuler précisément :***



***Un succès Stage 2 signifie actuellement “le workflow ELI/notice est allé assez loin pour créer le dossier”, et non “au moins une manifestation exploitable a été téléchargée”.***



***Ce finding serait majeur pour toute future métrique de couverture du corpus. Aucun correctif n’est appliqué.***





***Le Test 19d confirme définitivement un faux positif de succès dans Stage 2.***



***Les trois manifestations annoncées par la notice échouent explicitement :***



***FORMEX ZIP → HTTP 500***

***PDF        → HTTP 500***

***XHTML      → HTTP 500***



***et le dossier final contient uniquement :***



***32013R0575\\***

***└── eli\_url.txt***



***Il y a donc 0 manifestation utile, mais malgré cela :***



***scrape\_eli\_content(...) → chemin du dossier***

***scrape\_from\_tuple(...)  → True***



***C’est exactement ce que montrent les assertions du test.***



***Finding 19d — confirmé comportementalement***



***Le contrat réel n’est donc pas :***



***True = document réglementaire téléchargé avec succès***



***mais plutôt :***



***True =***

***ELI résolu***

***+ CELEX identifié***

***+ notice accessible***

***+ dossier créé***

***+ eli\_url.txt écrit***



***même si aucun XML, FORMEX, PDF ou HTML n’a été récupéré.***



***Pour ton objectif RAG, c’est majeur : un compteur basé sur les True Stage 2 peut afficher une couverture qui n’existe pas réellement.***



***Et les findings 19b–19d se cumulent :***



***1. Stage2 peut retourner True avec 0 manifestation       ❌ 19d***





***2. Stage2 peut retourner False sans bloquer main.py      ❌ 19b***





***3. Même \[False, False, False] poursuit Stage3/4          ❌ 19b***





***4. Les stages aval peuvent alors retraiter du stale      ❌ 19c***





***5. Le pipeline peut finalement retourner True            ❌ 19c***



***On a donc actuellement aucune garantie fiable entre “Pipeline=True” et “corpus réglementaire frais et exploitable”.***



***Il reste un second problème très proche, visible dans le code de 19d0, que je testerais immédiatement avant de fermer cette zone : un téléchargement HTTP 200 non vide est compté comme succès sans validation réelle de son contenu.***



***Dans \_download\_file() :***



***response.raise\_for\_status()***





***# écrit les octets***





***if tmp\_path.stat().st\_size == 0:***

&#x20;   ***raise ValueError(...)***





***tmp\_path.replace(filepath)***



***Il n’y a pas de contrôle :***



***PDF   → commence bien par %PDF- ?***

***XML   → XML réellement parsable ?***

***HTML  → HTML réellement attendu ?***

***ZIP   → archive réellement valide ?***



***Pour le ZIP, BadZipFile est même absorbé :***



***except zipfile.BadZipFile:***

&#x20;   ***pass***





***return filepath***



***Donc un HTTP 200 contenant par exemple une page HTML d’erreur pourrait potentiellement être compté comme une manifestation téléchargée.***



***Test 19e — payload invalide compté comme succès***



***Crée :***



***notepad tests\_manual\\test\_19e\_invalid\_manifestation\_payloads.py***



***Le Test 19e confirme pleinement le deuxième faux positif de Stage 2.***



***Les trois téléchargements retournent HTTP 200 avec un Content-Type: text/html et exactement le même payload HTML. Pourtant \_download\_manifestations() retourne :***



***{'xml': 1, 'pdf': 1, 'html': 1}***



***et crée physiquement xml\\formex.zip, pdf\\document.pdf et html\\document.xhtml.***



***La validation indépendante du test montre pourtant :***



***PDF magic valide : \[False]***

***ZIP valide       : \[False]***

***Tous les payloads sont en réalité HTML : True***



***Donc les compteurs actuels mesurent essentiellement :***



***HTTP réussi***

***+ contenu non vide***

***+ fichier écrit***

***= succès***



***et non :***



***format réellement valide***

***+ contenu réglementaire exploitable***

***= succès***



***Une nuance pour le cas HTML : le payload est bien syntaxiquement du HTML, donc le test ne démontre pas qu’il est « invalide HTML ». Il démontre en revanche qu’il n’existe aucune validation sémantique permettant de savoir qu’il s’agit réellement de la manifestation EUR-Lex attendue. Pour le PDF et le ZIP FORMEX, l’invalidité est explicite.***



***On a maintenant deux faux positifs distincts :***



***19d***

***aucune manifestation téléchargée***

***→ scrape\_from\_tuple=True***





***19e***

***fichiers téléchargés mais formats/contenus invalides***

***→ stats xml/pdf/html = succès***



***Pour un futur reporting de couverture, il faudra donc absolument distinguer :***



***resolved\_eli***

***notice\_ok***

***downloaded***

***validated***

***parseable***

***integrated\_into\_corpus***



***et ne surtout pas appeler tout cela simplement success.***



***Prochain test : 19f — ancien XML conservé après échec du téléchargement courant***



***Il reste une combinaison particulièrement dangereuse à vérifier : scrape\_eli\_content() crée le dossier avec mkdir(..., exist\_ok=True) mais ne semble pas nettoyer son contenu avant un nouveau téléchargement.***



***Le scénario est donc :***



***ancien XML valide dans le dossier***

&#x20;       ***↓***

***nouveau run Stage2***

&#x20;       ***↓***

***nouveau téléchargement XML échoue***

&#x20;       ***↓***

***ancien XML reste-t-il sur disque ?***

&#x20;       ***↓***

***scrape\_from\_tuple retourne-t-il quand même True ?***



***Cela relierait directement les faux succès Stage 2 au problème de stale data déjà démontré en 19c.***



***Crée :***



***notepad tests\_manual\\test\_19f\_stale\_manifestation\_retention.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19f\_stale\_manifestation\_retention.py > test\_19f\_output.txt 2>\&1***



***et :***



***type test\_19f\_output.txt***



***Le résultat critique serait :***



***Ancien XML survit à l'échec courant              True***

***scrape\_eli\_content retourne néanmoins un chemin  True***

***scrape\_from\_tuple retourne néanmoins True        True***

***True + ancienne manifestation présente           True***



***Si cela se confirme, nous aurons démontré que le faux succès Stage 2 peut non seulement masquer une absence de nouveaux fichiers, mais aussi laisser un ancien XML en place et le présenter implicitement comme l’état courant du dossier. Pour un pipeline réglementaire et un RAG, ce serait un finding de fraîcheur encore plus fort.***







***Le Test 19f confirme un défaut de fraîcheur majeur dans Stage 2.***



***Le run courant échoue explicitement sur la nouvelle manifestation FORMEX :***



***Échec téléchargement .../new/formex.zip : HTTP 500***



***mais l’ancien fichier xml\\OLD\_STALE\_FORMEX.xml reste intact. Dans le même dossier, le run courant écrit pourtant un nouveau eli\_url.txt, puis scrape\_eli\_content() retourne le chemin et scrape\_from\_tuple() retourne True.***



***Le dossier final mélange donc deux temporalités :***



***32013R0575\\***

***├── eli\_url.txt                 ← run courant***

***└── xml\\***

&#x20;   ***└── OLD\_STALE\_FORMEX.xml    ← ancien run***



***Toutes les assertions sont confirmées :***



***Téléchargement courant XML échoue                 True***

***Ancien XML survit à l'échec courant               True***

***scrape\_eli\_content retourne néanmoins un chemin   True***

***scrape\_from\_tuple retourne néanmoins True         True***

***True + ancienne manifestation toujours présente   True***



***Finding 19f***



***La formulation à conserver dans REMARQUES est :***



***Stage 2 ne garantit aucune isolation temporelle du dossier CELEX. Un téléchargement courant en échec peut laisser intactes des manifestations d’un run précédent, tout en écrivant des métadonnées du run courant et en retournant True.***



***C’est plus grave que 19d pris isolément.***



***En 19d :***



***nouveau run***

***→ 0 fichier utile***

***→ True***



***En 19f :***



***nouveau run***

***→ nouveau téléchargement échoue***

***→ ancien fichier reste***

***→ nouveau eli\_url.txt écrit***

***→ True***



***Donc un consommateur qui regarde seulement :***



***dossier existe***

***+ XML existe***

***+ scrape\_from\_tuple=True***



***peut conclure à tort que le XML correspond au run courant.***



***Conséquence RAG réglementaire***



***La chaîne dangereuse est maintenant presque entièrement prouvée :***



***ancienne version XML***

&#x20;       ***↓***

***nouveau téléchargement échoue***

&#x20;       ***↓***

***ancien XML conservé***

&#x20;       ***↓***

***Stage2=True***

&#x20;       ***↓***

***Stage3 scanne globalement data\\input***

&#x20;       ***↓***

***Stage4 rechunke les JSON disponibles***

&#x20;       ***↓***

***pipeline susceptible d'être annoncé comme réussi***



***C’est précisément le type de défaut qui peut faire répondre un RAG à partir d’une ancienne version réglementaire sans signal de staleness.***



***Le futur correctif devrait donc être transactionnel, mais reste non appliqué :***



***run courant***

&#x20;  ***↓***

***staging CELEX vide et isolé***

&#x20;  ***↓***

***download***

&#x20;  ***↓***

***validation***

&#x20;  ***↓***

***seulement si valide :***

***promotion atomique vers corpus actif***



***et surtout pas :***



***écriture directement dans le dossier actif existant***

***Prochain point Stage 2 : le fallback XML semble sauvegarder la notice elle-même***



***Il y a maintenant un autre contrat très important visible dans le runtime de 19d0.***



***scrape\_eli\_content() récupère la notice via :***



***notice\_url = (***

&#x20;   ***f"{config.EURLEX\_BASE\_URL}/legal-content/EN/TXT/XML/"***

&#x20;   ***f"?uri=CELEX:{celex\_id}"***

***)***



***Puis, si aucune manifestation n’est trouvée, \_fallback\_direct\_formats() construit pour son fallback XML exactement :***



***f"{config.EURLEX\_BASE\_URL}/legal-content/EN/TXT/XML/"***

***f"?uri=CELEX:{celex\_id}"***



***Autrement dit, le fallback XML semble redemander la même URL que celle déjà utilisée comme notice.***



***Cela pourrait produire :***



***notice XML***

&#x20;  ***↓***

***\_parse\_manifestations() → aucune manifestation***

&#x20;  ***↓***

***fallback XML***

&#x20;  ***↓***

***même URL***

&#x20;  ***↓***

***notice XML sauvegardée dans :***

***xml\\32013R0575.xml***

&#x20;  ***↓***

***Stage3 la considère potentiellement comme FORMEX***



***Il faut le reproduire.***



***Test 19g — notice XML sauvegardée comme fallback document XML***



***Crée :***



***notepad tests\_manual\\test\_19g\_notice\_saved\_as\_fallback\_xml.py***



***Puis :***



***set PYTHONIOENCODING=utf-8 \&\& python tests\_manual\\test\_19g\_notice\_saved\_as\_fallback\_xml.py > test\_19g\_output.txt 2>\&1***



***et :***



***type test\_19g\_output.txt***



***Le résultat décisif sera :***



***URL notice appelée au moins deux fois             True***

***Fallback XML créé                                 True***

***Fallback XML = contenu notice                     True***

***Notice non-FORMEX sauvegardée dans xml/           True***

***scrape\_eli\_content retourne néanmoins succès      True***



***Si c’est confirmé, le fallback XML aura un problème conceptuel précis : l’absence de manifestation FORMEX pourra conduire à stocker la notice EUR-Lex comme si elle était le document XML à parser. Cela expliquerait potentiellement certains dossiers « XML présents » mais inutilisables par le parser, et fausserait encore la couverture annoncée. Aucun correctif n’est appliqué.***





***Le Test 19g confirme sans ambiguïté le défaut du fallback XML.***



***La même URL :***



***https://eur-lex.europa.eu/legal-content/EN/TXT/XML/?uri=CELEX:32013R0575***



***est appelée deux fois : une première fois comme notice à analyser, puis une seconde fois par \_fallback\_direct\_formats() comme prétendu document XML. Le contenu est ensuite sauvegardé tel quel sous :***



***xml\\32013R0575.xml***



***et le test prouve que ce fichier est exactement la notice, avec le marqueur THIS\_IS\_A\_NOTICE\_NOT\_FORMEX. Malgré cela, scrape\_eli\_content() retourne un succès.***



***On peut donc formaliser le défaut ainsi :***



***Notice EUR-Lex accessible***

&#x20;       ***↓***

***aucune manifestation détectée***

&#x20;       ***↓***

***fallback PDF     → échec***

***fallback HTML    → échec***

***fallback XML***

&#x20;       ***↓***

***rappelle l'URL de la notice***

&#x20;       ***↓***

***notice sauvegardée sous xml\\<CELEX>.xml***

&#x20;       ***↓***

***eli\_url.txt écrit***

&#x20;       ***↓***

***scrape\_eli\_content != None***

&#x20;       ***↓***

***succès Stage2***



***C’est un troisième faux positif distinct dans Stage 2 :***



***19d : 0 manifestation présente***

&#x20;     ***→ True***





***19e : fichiers présents mais invalides***

&#x20;     ***→ comptés comme succès***





***19g : notice/métadonnées sauvegardée comme XML documentaire***

&#x20;     ***→ succès***

***Le warning en tête du test***



***Le fichier révèle aussi :***



***XMLParsedAsHTMLWarning:***

***It looks like you're using an HTML parser to parse an XML document.***



***Cela vient de :***



***BeautifulSoup(notice\_response.content, "lxml")***



***Donc la notice XML est effectivement analysée avec le parseur HTML lxml, et non avec un parser XML.***



***Je le classe pour l’instant ainsi :***



***Utilisation d'un parser HTML sur une notice XML     ✅ confirmée***

***Warning runtime                                    ✅ confirmé***

***Perte effective de manifestations                  ? non démontrée***



***Il ne faut donc pas encore écrire dans REMARQUES que ce choix fait perdre des manifestations. Il est en revanche fragile et mérite un test dédié.***



***Prochaine étape : mesurer l’impact réel du faux XML sur Stage 3***



***La question la plus utile maintenant est :***



***Stage 3 va-t-il essayer de transformer cette notice sauvegardée dans xml\\ en JSON réglementaire ?***



***C’est ce qui relie directement 19g à ton corpus RAG.***



***Test 19h — notice non-FORMEX injectée dans le vrai parser***



***Crée :***



***notepad tests\_manual\\test\_19h\_notice\_into\_xml\_parser.py***



























***""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""""***











































































***\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\*\****










On reprend exactement au Test 19h — notice non-FORMEX injectée dans le vrai Stage 3.

L’objectif est de déterminer ce que fait xml_parser.from_xml_to_json_safe() lorsqu’il reçoit dans xml\ le faux XML documentaire que le fallback Stage 2 peut produire, comme démontré par le Test 19g.

Les trois issues possibles sont :

A. Parser retourne False + aucun JSON
   → Stage3 rejette correctement la notice.


B. Parser retourne True + JSON vide/quasi vide
   → nouveau faux succès Stage3.


C. Parser retourne True + contenu NOTICE dans JSON/TXT
   → contamination directe du corpus.

Aucun correctif n’est appliqué.

1. Crée le fichier

Depuis :

C:\Users\amine\Documents\EURLEX-1008\ekb rpc
