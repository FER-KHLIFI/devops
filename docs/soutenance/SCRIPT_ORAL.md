# Script oral de la soutenance AccessNode

Durée visée : 15 minutes de présentation, puis la démonstration (voir `GUIDE_DEMO.md`) et les questions (voir `QUESTIONS_REPONSES.md`).
Le même texte figure dans les notes de l'orateur de chaque diapositive.

## 1. AccessNode

Bonjour. Nous allons vous présenter AccessNode, un système de contrôle d’accès par badge RFID. Le sujet du module n’est pas la complexité fonctionnelle mais la démarche : exigences vérifiables, tests à plusieurs niveaux, intégration continue, qualité, sécurité, publication d’artefacts et supervision. Nous avons prévu une quinzaine de minutes et une démonstration.

## 2. Une porte ne pardonne pas une erreur logicielle

Le contexte : un système cyberphysique agit sur le monde réel. Si la logique de décision régresse, la porte s’ouvre. Notre objectif était donc de partir d’un cahier des charges, d’en tirer 19 exigences vérifiables après revue, et de les couvrir par des tests unitaires, d’intégration et système, le tout exécuté automatiquement à chaque commit.

## 3. Du badge au tableau de bord

L’architecture suit le chemin d’un badge. Le nœud C++ lit le badge à travers une couche d’abstraction matérielle, décide, actionne la gâche et publie l’événement en MQTT QoS 1. La passerelle FastAPI valide le message, le déduplique par identifiant, le stocke dans SQLite et expose des métriques Prometheus. Grafana affiche le tableau de bord et déclenche trois alertes. Le point clé : grâce à la HAL, toute la logique est testable sans matériel réel.

## 4. Six règles décident de chaque badge

Pour la démonstration RFID, nous utilisons le simulateur, qui remplace le matériel par une HAL simulée. La logique de décision tient en six règles, que nous avons formalisées en table de décision ISTQB : chaque ligne a son test unitaire. Je vais présenter un badge autorisé, la gâche s’ouvre trois secondes puis se reverrouille ; un badge révoqué, refusé ; puis je coupe le réseau : même un badge valide est refusé, la porte reste fermée par sécurité. Enfin je laisse la porte ouverte plus de dix secondes et l’alarme se déclenche.

## 5. Aucun événement de sécurité ne doit se perdre

MQTT est le lien entre le nœud et la passerelle. Nous publions en QoS 1, avec un Last Will qui permet au broker d’annoncer la perte du nœud. Le point intéressant est un vrai défaut trouvé par nos tests : le nœud se déconnectait avant que ses derniers messages partent. Le test d’intégration IT-04 l’a révélé : quatre messages envoyés, zéro stocké. Nous avons corrigé en attendant l’accusé de réception du broker.

## 6. Une passerelle qui valide, stocke et mesure

La passerelle FastAPI reçoit les événements MQTT, les valide selon le format JSON version 1, et les stocke dans SQLite. Les rejets sont comptés en métrique. L’API et le tableau de bord sont protégés par un jeton administrateur ; si aucun jeton n’est configuré, l’API refuse tout, c’est un comportement fail-closed. Je vais montrer le tableau de bord avec les derniers événements.

## 7. 14 étapes, chacune peut arrêter la livraison

Le pipeline Jenkins compte quatorze étapes. Chaque étape a un code de retour vérifié : un test qui échoue, une fuite de secret, une vulnérabilité critique corrigeable ou un Quality Gate rouge arrêtent le build avant la publication. Nous avons réécrit le Jenkinsfile pour capturer explicitement les codes de retour, car le shell par défaut n’a pas pipefail. Les jetons sont lus depuis les credentials Jenkins avec la trace désactivée.

## 8. Trois niveaux, tous verts

Côté tests, nous avons trois niveaux. Seize tests unitaires C++ couvrent 98 % des lignes de la logique. Vingt-neuf tests Python couvrent 100 % de la passerelle. Onze tests système tournent sur l’environnement de staging. Les cas viennent des techniques ISTQB : valeurs limites comme 2,999 et 3 secondes pour le reverrouillage, table de décision, transitions d’états. La matrice de traçabilité relie chaque exigence à son code et à ses tests : dix-sept sont conformes, deux partielles, que nous expliquons dans les limites.

## 9. Une analyse réelle, une porte qualité non contournée

SonarQube analyse le Python et les Dockerfiles. Le build 19 a réussi l’analyse avec la clé AccessNode. Nous vérifions ensuite le Quality Gate par l’API, sans l’affaiblir : si la porte est rouge, le build s’arrête. Une limite honnête : cette édition de SonarQube ne lit pas le C++, c’est pourquoi le C++ est contrôlé par cppcheck et par sa couverture gcovr.

## 10. Un artefact versionné, publié puis vérifié

L’étape de livraison produit un paquet versionné : le binaire du nœud, l’archive de la passerelle, les sources, un manifeste et les empreintes SHA-256. Il est publié dans le dépôt raw accessnode-raw de Nexus, puis le pipeline le re-télécharge et vérifie les empreintes : on prouve ainsi que l’artefact publié est intègre.

## 11. Trois alertes, testées en provoquant les pannes

Nous avons testé les alertes en provoquant réellement les pannes. L’alerte de liaison MQTT et l’alerte backend se sont déclenchées puis résolues, et le webhook a reçu les deux notifications. L’alerte sur les rejets, elle, ne s’est pas déclenchée : c’est notre défaut INC-08. Prometheus ne voit pas l’augmentation d’une série qui apparaît directement à 1. Nous créons maintenant les séries à zéro au démarrage, avec un test qui le vérifie, et au retest l’alerte s’est déclenchée 51 secondes après une trame invalide.

## 12. Chaque défaut injecté a été arrêté par le pipeline

Pour prouver que nos tests servent à quelque chose, nous avons injecté des défauts dans un clone jetable, jamais dans le dépôt. Les cinq ont été détectés : quatre par les tests, et la clé secrète par Gitleaks. Mieux encore, la campagne a révélé trois défauts réels que nous avons corrigés, chacun avec un test de non-régression.

## 13. Mesurée sur staging, sans erreur

Les performances ont été mesurées sur l’environnement de staging. L’API répond en moins de 4 millisecondes au 95e centile, les mille événements MQTT ont tous été stockés, et un badge met environ 14 millisecondes au 95e centile pour aller du nœud jusqu’à la base. Ce sont des mesures sur un portable : nous les présentons comme des ordres de grandeur.

## 14. Des contrôles qui bloquent, des limites documentées

En sécurité, Gitleaks et Trivy bloquent le pipeline. Les images tournent sans privilèges root. Nous documentons aussi ce qui reste : des vulnérabilités HIGH des images de base sans correctif disponible, l’accès anonyme à Jenkins, pour lequel nous avons écrit une procédure de durcissement avec une méthode de récupération, et l’usage du compte admin Nexus.

## 15. Une régression n’atteint plus la porte sans être vue

En conclusion : chaque exigence est reliée à un test, cinquante-six tests tournent à chaque build, et tous les défauts injectés ou réels ont été détectés et corrigés. Les suites naturelles sont le passage au matériel réel, le chiffrement TLS de MQTT, et le durcissement de Jenkins et de Nexus. Merci, nous sommes prêts pour vos questions.
