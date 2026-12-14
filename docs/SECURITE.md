# Sécurité — AccessNode

État au 14/12/2026. « Vérifié » = constaté par une commande ou un log ; « À faire » = action humaine
nécessaire (connexion à une interface, choix d'un mot de passe).

## 1. Secrets

| Point | État |
|---|---|
| Secrets dans Git | Gitleaks à chaque build (bloquant) ; historique de `main` et de la branche : 0 fuite (vérifié). Injection INC-02 détectée. |
| Token SonarQube | credential Jenkins `sonar-token` (Secret text), transmis au scanner par variable d'environnement nommée (`-e SONAR_TOKEN`), jamais en argument de commande. |
| Nexus | credential `nexus-creds` ; étape exécutée avec `set +x` et masquage Jenkins. |
| Jeton admin de l'API | `ACCESSNODE_ADMIN_TOKEN`, obligatoire (API fermée sinon, HTTP 503). Staging : jeton aléatoire généré par le pipeline dans `JENKINS_HOME/accessnode-staging.token` (droits 600), hors dépôt. Local : fichier `.env` ignoré par Git. |
| Logs | le jeton n'est jamais journalisé ; comparaison en temps constant (`hmac.compare_digest`). |

## 2. Vulnérabilités des images (Trivy 0.58.1)

Politique du pipeline (cahier des charges §9) :

- **Bloquant** : toute vulnérabilité **CRITICAL corrigeable** (image API, image nœud, dépendances du dépôt).
- **Bloquant si `FAIL_ON_TRIVY`** : toute vulnérabilité **HIGH corrigeable**.
- **Rapport archivé** : toutes les HIGH/CRITICAL, corrigeables ou non (`trivy-image-*.txt|json`).

| Image | Avant | Après durcissement |
|---|---|---|
| `accessnode-api` | 54 HIGH, 0 CRITICAL (`accessnode-api:17`) ; 56 HIGH au build #18 | 48 HIGH, 0 CRITICAL |
| `accessnode-node` (nouvelle) | — | 46 HIGH, 0 CRITICAL, 0 corrigeable |

Mesures appliquées : `apt-get upgrade` au build (correctifs Debian disponibles, dont `libzstd1`),
mise à jour de `setuptools` (CVE-2025-47273), retrait de `pytest`/`httpx` de l'image de production,
utilisateur non root, `HEALTHCHECK`, `.dockerignore`.

Vulnérabilités restantes (acceptées, à réévaluer à chaque build) : paquets de base Debian 13
(`util-linux`, `libblkid1`, `libmount1`, `login`, `ncurses`, `perl-base`, `libsqlite3-0`, `systemd`…)
au statut `affected` ou `fix_deferred` : **aucun correctif publié par Debian**. Ces binaires ne sont pas
exposés par l'API (pas de shell exposé, pas de montage, utilisateur non privilégié).
Le dernier signalement corrigeable (`setuptools 70.3.0`, build #22) venait de l'inventaire des composants
embarqués dans `pip` (`pip/_vendor/bom.cdx.json`), et non du `setuptools` installé (84.2.1). `pip` est
désormais retiré de l'image d'exécution : essai local du 14/12, 47 HIGH, 0 CRITICAL, plus aucune
vulnérabilité de paquet Python (confirmé par le build #23).

## 3. Jenkins

| Constat (vérifié) | Risque | Action |
|---|---|---|
| Accès complet anonyme (constat de l'audit) | prise de contrôle par toute personne joignant le port | **Fait le 14/12** : base d'utilisateurs Jenkins, accès réservé aux connectés, lecture anonyme et inscription désactivées (vérifié : 403 sans connexion, `/signup` 404) |
| Ports liés à `127.0.0.1` | exposition limitée au poste | conservé |
| Conteneur `privileged`, `user: root`, socket Docker monté | un job peut contrôler Docker, donc l'hôte | accepté pour le TP ; documenté comme limite ; supprimer `privileged` (inutile avec le socket) |
| 11 plugins avec mise à jour disponible (`git`, `git-client`, `durable-task`…) | correctifs de sécurité manqués | **À faire** : *Administrer Jenkins → Plugins → Mises à jour* |
| Plugins JUnit et SonarQube absents | rapports non publiés | le Jenkinsfile s'en passe ; installer `junit` améliore la lecture des résultats |
| `nexus-creds` = compte `admin` de Nexus | moindre privilège non respecté | **À faire** : utilisateur `jenkins-deployer` avec le seul rôle `nx-repository-view-raw-accessnode-raw-*` (add, edit, read, browse) |

Avertissements affichés par Jenkins lui-même (relevé du 14/12/2026, page *Administrer Jenkins*) :
Jenkins 2.541.3 a plusieurs avis de sécurité corrigés dans une version plus récente (2.580.3 proposée) ;
Java 17 arrive en fin de support ; les plugins *Pipeline: Groovy* (contournement du bac à sable) et
*Pipeline: Groovy Libraries* (CSRF, traversée de chemin) n'ont pas de correctif publié ; *Pipeline: Input
Step*, *Git* et *Git client* ont des correctifs disponibles. Les mises à jour restent à planifier, avec
une sauvegarde préalable ; la liste relevée peut être incomplète.

### 3.1 Activation de l'authentification sans risque de verrouillage

1. Sauvegarder la configuration (non destructif) :
   `docker exec devops-jenkins tar -czf /var/jenkins_home/backup-config-$(date +%F).tgz -C /var/jenkins_home config.xml credentials.xml secrets users`
2. *Administrer Jenkins → Security* : « Jenkins' own user database », cocher « Allow users to sign up » **temporairement**.
3. Créer le compte administrateur (mot de passe dans un gestionnaire de mots de passe), se connecter avec.
4. Autorisation : « Logged-in users can do anything », **décocher** « Allow anonymous read access » ; décocher « Allow users to sign up ».
5. Vérifier depuis un navigateur privé que l'accès anonyme est refusé (`/whoAmI` → redirection vers la connexion).
6. Récupération en cas de blocage : dans `/var/jenkins_home/config.xml`, passer `<useSecurity>` à `false`
   (`docker exec -it devops-jenkins sh`), redémarrer le conteneur, puis recommencer à l'étape 2.
7. Le pipeline utilise ensuite `pollSCM` (aucun déclenchement anonyme nécessaire).

## 4. MQTT et API

- Broker de démonstration sans authentification ni TLS (`ops/mosquitto.conf`, lié à `127.0.0.1`).
  En production : `password_file` + ACL par topic + TLS (port 8883) ; identifiants fournis par variables d'environnement.
- Validation stricte des trames (schéma, types, UUID, regex du badge, énumération, UTC) ; 11 cas malformés testés.
- Identifiants de badge pseudonymisés avant stockage (HMAC-SHA-256 ; clé `ACCESSNODE_PSEUDONYM_KEY`, à défaut le
  jeton administrateur). Les entrées antérieures au 14/12/2026 restent en clair.
- `/metrics` et `/health` publics (réseau interne) ; `/events`, `/stats` protégés.
