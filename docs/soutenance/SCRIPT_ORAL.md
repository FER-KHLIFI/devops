# Présentation orale — 5 minutes, à deux

Répartition proposée : Firas puis Mhennia, 2 min 30 chacun. **Chacun doit pouvoir dire les deux parties.**
Les chiffres viennent de la vérification du 14/12 ; les confirmer avec le build présenté.

## Firas (0:00 – 2:30)

**0:00 — Le système (diapos 1-2).** Bonjour. AccessNode contrôle une porte avec des badges RFID. Deux
capteurs, le lecteur et le contact de porte ; deux actionneurs, la gâche et l'alarme. Une erreur logicielle
peut ouvrir la porte : la démarche de test compte donc autant que la fonction.

**0:40 — L'architecture (diapo 3).** Le nœud C++ accède au matériel par une couche d'abstraction, ce qui le
rend testable sur PC. Il publie un message JSON versionné en MQTT, avec accusé de réception. La passerelle
FastAPI valide, déduplique, pseudonymise le badge et enregistre dans SQLite. Prometheus et Grafana
supervisent.

**1:30 — Exigences et risques.** 19 exigences, chacune avec un critère mesurable et un niveau de risque.
Le risque le plus élevé, un message malformé qui déclencherait une commande, est testé en premier, avec des
trames invalides et du fuzzing.

## Mhennia (2:30 – 5:00)

**2:30 — Les tests.** Trois niveaux automatisés : unitaire, intégration, système sur l'environnement de
staging. Techniques ISTQB : partitions d'équivalence, valeurs limites, table de décision, transitions
d'états, estimation d'erreur. La couverture dépasse 80 % pour chaque composant. La matrice de traçabilité
est générée à chaque build.

**3:30 — La chaîne (diapo 7).** Un push déclenche Jenkins. Tests et analyses tournent en parallèle, puis les
images, Trivy, SonarQube et son Quality Gate, le déploiement staging, les tests système et la publication
dans Nexus. Un seul contrôle en échec arrête la livraison.

**4:30 — Bilan.** Des défauts injectés et des défauts réels ont été détectés et corrigés. Limites : pas de
matériel réel, MQTT sans TLS. Place à la démonstration.
