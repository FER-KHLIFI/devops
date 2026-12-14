# Guide de démonstration

Durée : environ 6 minutes. À préparer 15 minutes avant la soutenance.

## Règles de sécurité

- Ne jamais lancer `docker compose down -v`, `docker volume prune` ou `docker system prune`.
- Ne pas recréer le conteneur Grafana `accessnode_phase4_accelere-grafana-1` : il n'a pas de volume. Utiliser `docker start`.
- Ne pas afficher de jeton à l'écran pendant la soutenance.

## 1. Préparation (avant la soutenance)

1. Démarrer Docker Desktop.
2. Démarrer la stack DevOps : Jenkins http://127.0.0.1:8080, SonarQube http://127.0.0.1:9001, Nexus http://127.0.0.1:8081.
   ```powershell
   docker compose -f docker-compose.devops.yml up -d
   ```
3. Vérifier que le staging tourne (déployé par le dernier build) :
   ```powershell
   docker ps --filter name=accessnode-staging
   ```
   L'API de staging répond sur http://127.0.0.1:8002/health.
4. Se connecter à Jenkins avant la soutenance (le mot de passe ne doit pas être tapé devant le jury), puis ouvrir à l'avance les onglets : dernier build Jenkins `accessnodes`, projet SonarQube `AccessNode`, dépôt Nexus `accessnode-raw`, Grafana, tableau de bord http://127.0.0.1:8002/dashboard.
5. Saisir le jeton administrateur dans le tableau de bord avant la soutenance (il reste dans l'onglet).

## 2. Démonstration RFID (simulateur)

Lancer le nœud sur le réseau du staging (remplacer `<N>` par le numéro du dernier build) :

```powershell
docker run -it --rm --network devops_default -e ACCESSNODE_MQTT_HOST=accessnode-staging-mqtt accessnode-node:<N>
```

Taper dans l'ordre et commenter :

| Commande | Ce qu'on montre | Règle |
|---|---|---|
| `badge RFID-001` | ACCESS_GRANTED, gâche UNLOCKED | R6 |
| `time 3000` | gâche re-verrouillée après 3 s | REQ-F04 |
| `badge RFID-003` | BADGE_REVOKED, gâche verrouillée | R4 |
| `badge RFID-999` | BADGE_UNKNOWN | R3 |
| `network off` puis `badge RFID-002` | NETWORK_UNAVAILABLE, porte fermée par sécurité | REQ-S01 |
| `network on`, `door open`, `time 10100` | alarme : porte ouverte plus de 10 s | REQ-F06 |
| `door closed` puis `quit` | alarme annulée, sortie propre (PUBACK attendus) | INC-05 |

## 3. Backend et tableau de bord

Rafraîchir http://127.0.0.1:8002/dashboard : les événements de la démo apparaissent, avec leur décision. Montrer qu'une requête sans jeton reçoit 401 :

```powershell
curl.exe -s -o NUL -w "%{http_code}" http://127.0.0.1:8002/events
```

## 4. Chaîne DevOps

1. Jenkins : vue des étapes du dernier build, rapports archivés (couverture, Trivy, Gitleaks).
2. SonarQube : projet `AccessNode`, statut du Quality Gate, couverture Python.
3. Nexus : `accessnode-raw`, le paquet versionné et `SHA256SUMS`.
4. Grafana : tableau AccessNode et les 3 règles d'alerte.

## 5. Plan B si quelque chose ne démarre pas

Montrer les preuves enregistrées dans `docs/evidence/2026-12-14/` (rapports JUnit, performance, injections, alertes) et le rapport PDF. Dire clairement qu'il s'agit de résultats enregistrés, pas d'une exécution en direct.
