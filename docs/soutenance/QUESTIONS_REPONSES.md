# Questions probables de l'enseignant et réponses préparées

Chaque réponse renvoie à une preuve du dépôt. Ne citer que des résultats mesurés.

## Exigences et tests

**1. Pourquoi 19 exigences ?**
Le premier cahier v1.0 en comptait 18 ; le journal de revue les a reformulées en 19 exigences vérifiables, chacune
avec un critère et un risque (`docs/validation/exigences.json`). La matrice est générée à chaque build.

**2. Comment avez-vous choisi vos cas de test ?**
Avec les techniques ISTQB : valeurs limites (déverrouillage 2,999 / 3,0 / 3,2 s, alarme 9,9 / 10,0 / 10,1 s, longueur de badge 0 / 64 / 65), table de décision à 6 règles pour `presentBadge`, transitions d'états de la gâche et de la porte, estimation d'erreur et fuzzing (JSON tronqué, 10 000 accolades, UTF-8 invalide, injection SQL).

**3. Qu'est-ce qui n'est pas vérifié ?**
REQ-F05 (200 ms) est vérifiée en horloge simulée seulement ; la période réelle dépend du matériel. Aucun résultat
matériel (HIL) n'est revendiqué.

**4. 98 % de couverture C++ : quelle ligne n'est pas couverte, et est-ce suffisant ?**
201 lignes sur 205, sur tout `src/`, simulateur et publication MQTT compris. La couverture prouve que le code est exécuté, pas qu'il est correct ; c'est pourquoi nous avons ajouté l'injection de défauts : chaque mutation de la logique fait échouer au moins un test.

**5. Comment testez-vous sans matériel RFID ?**
La logique dépend d'interfaces HAL (`include/hal.hpp`) : lecteur, capteur de porte, gâche, alarme, lien réseau. Les tests et le simulateur fournissent des implémentations simulées ; un pilote matériel réel implémenterait les mêmes interfaces.

## Injection de défauts

**6. Comment avez-vous injecté les défauts sans abîmer le dépôt ?**
Dans un clone jetable : mutation, relance des tests, constat, suppression du clone. Journal brut : `docs/evidence/2026-12-14/inject.log` et `inc02.log`.

**7. Quels défauts réels avez-vous trouvés ?**
INC-04 : un UUID en majuscules créait un doublon (corrigé en normalisant l'UUID). INC-05 : le nœud perdait ses derniers messages MQTT à l'arrêt (corrigé en attendant le PUBACK). INC-08 : l'alerte Grafana de rejets ne se déclenchait jamais, car la série Prometheus n'existait pas avant le premier rejet (corrigé en créant les séries à zéro au démarrage).

## DevOps

**8. Un build Jenkins vert prouve-t-il que tout est bon ?**
Non. Nous vérifions les codes de retour de chaque outil explicitement (le shell `sh` n'a pas `pipefail`), le Quality Gate par l'API SonarQube, et l'intégrité Nexus par re-téléchargement et `sha256sum -c`.

**9. Que se passe-t-il si un test échoue ?**
Le build s'arrête à l'étape de test : pas d'image analysée, pas de paquet, pas de déploiement staging, pas de publication Nexus.

**10. Pourquoi SonarQube n'analyse-t-il pas le C++ ?**
L'édition Community 26.11 n'a pas d'analyseur C/C++. Le C++ est contrôlé par cppcheck (0 alerte), les tests CTest et gcovr. Nous n'avons pas contourné la limite.

**11. Quelle est votre politique Trivy ?**
Une vulnérabilité CRITICAL corrigeable bloque toujours. Une HIGH corrigeable bloque si `FAIL_ON_TRIVY` est activé. Les HIGH restantes viennent de l'image de base Debian sans correctif disponible ; elles sont listées dans `docs/SECURITE.md`.

**12. Comment protégez-vous les secrets ?**
Aucun secret dans Git (Gitleaks sur tout l'historique, INC-02 prouve la détection). Les jetons viennent des credentials Jenkins, avec `set +x` pour qu'ils n'apparaissent pas dans les journaux. Le fichier `.env.example` ne contient que des exemples.

**13. Comment Nexus prouve-t-il l'intégrité de l'artefact ?**
Le paquet contient `SHA256SUMS`. Après l'envoi, le pipeline re-télécharge depuis `accessnode-raw`, vérifie les empreintes et extrait l'archive.

## Supervision et performance

**14. Comment savez-vous que vos alertes fonctionnent ?**
Nous avons provoqué les pannes : broker arrêté, alerte en 115 s ; API arrêtée, alerte en 120 s ; résolution en 55 s ; notifications reçues par le webhook (`grafana-alerts.json`, `grafana-alerts.log`).

**15. Vos mesures de performance sont-elles représentatives ?**
Ce sont des ordres de grandeur sur un portable : p95 API 3,99 ms, p95 bout en bout 14,33 ms, 1000/1000 événements MQTT stockés. Elles montrent une marge large par rapport à l'exigence (p95 < 500 ms), pas une garantie de production.

**16. Que se passe-t-il si le réseau tombe ?**
REQ-S01 : le nœud refuse tout accès (NETWORK_UNAVAILABLE), la gâche reste verrouillée. Côté passerelle, la coupure du broker est détectée en 0,22 s et la reconnexion faite en 0,82 s (FI-02).

## Limites

**17. Que feriez-vous avec plus de temps ?**
Un lecteur RFID réel et une mesure de la période de 200 ms, TLS et authentification sur MQTT, la mise à jour de Jenkins et de ses plugins (l'authentification est déjà active) et un compte Nexus dédié au lieu du compte admin.

## Questions sur la démarche

**18. Comment pseudonymisez-vous les badges ?**
HMAC-SHA-256 avec une clé secrète : le même badge donne toujours le même pseudonyme, sans stocker l'identifiant.

**19. Quelle différence entre un bug, un défaut et une défaillance ?**
L'erreur est humaine, le défaut est dans le code, la défaillance est le comportement observé à l'exécution.

**20. Différence entre test d'intégration et test système ici ?**
L'intégration vérifie la chaîne nœud, broker, API, base ; le système vérifie l'application déployée comme un tout.

**21. Pourquoi des tests en parallèle ?**
Ils sont indépendants : le pipeline est plus rapide et toutes les erreurs apparaissent en un seul build.

**22. Qu'est-ce qu'un SBOM ?**
La liste des composants d'une image (format CycloneDX), produite par Trivy et publiée avec la version.

**23. Qu'avez-vous fait avec l'IA ?**
Un assistant (Claude Code) a aidé à écrire du code, des tests, le pipeline et les documents. Nous avons vérifié les
résultats par exécution et nous savons expliquer chaque partie.
