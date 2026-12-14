# Démonstration — 10 minutes

## Avant la soutenance (15 minutes avant)

1. Démarrer Docker Desktop puis la pile DevOps :
   ```powershell
   docker compose -f docker-compose.devops.yml up -d
   ```
2. Se connecter à Jenkins, SonarQube et Nexus **avant** d'entrer (aucun mot de passe tapé devant le jury).
3. Onglets ouverts : job `accessnodes`, projet SonarQube `AccessNode`, Nexus `accessnode-raw`, Grafana de
   staging http://127.0.0.1:3003, tableau de bord http://127.0.0.1:8002/dashboard (jeton déjà saisi).
4. Noter le numéro `<N>` du dernier build vert.
5. Préparer la branche de démonstration :
   ```powershell
   git switch main
   ```
   ```powershell
   git pull
   ```
   ```powershell
   git switch -c defaut/jury
   ```

## Déroulé minuté

| Temps | Qui | Action | Ce qu'on montre |
|---|---|---|---|
| 0:00 | Firas | ajouter une ligne dans `README.md`, committer, pousser la branche | le build démarre seul (moins de 2 min) |
| 0:30 | Mhennia | ouvrir le build `<N>` | étapes, parallélisme, résultats de tests, couverture, artefacts, `traceability.md` |
| 2:30 | Mhennia | SonarQube puis Nexus | Quality Gate ; version publiée et `SHA256SUMS` |
| 3:30 | Firas | lancer le simulateur (commandes ci-dessous) | décisions, gâche, alarme, panne injectée |
| 5:30 | Firas | Grafana et tableau de bord | événements, panneaux Jenkins, alertes |
| 6:30 | jury | défaut demandé sur `defaut/jury`, commit, push | le pipeline échoue à la bonne étape |
| 8:00 | Mhennia | lire la console, expliquer la cause | rapport de test |
| 9:00 | Firas | annuler le défaut, pousser | le build redevient vert |

### Commit qui déclenche Jenkins

```powershell
git commit -am "Demo: declenchement automatique"
```

```powershell
git push -u origin defaut/jury
```

### Simulateur sur le staging

```powershell
docker run -it --rm --network devops_default -e ACCESSNODE_MQTT_HOST=accessnode-staging-mqtt accessnode-node:<N>
```

| Commande | Résultat attendu |
|---|---|
| `badge RFID-001` | accès accordé, gâche ouverte |
| `time 3000` | gâche reverrouillée |
| `badge RFID-003` | refus, badge révoqué |
| `network off` puis `badge RFID-002` | refus, réseau indisponible |
| `network on` puis `door open` puis `time 10100` | alarme porte ouverte |
| `door error` | défaut capteur : la porte n'est jamais ouverte par une erreur |
| `door closed` puis `quit` | fin |

### Exemples de défauts que le jury peut demander

| Demande | Modification | Étape qui échoue |
|---|---|---|
| La porte ne se reverrouille plus | `src/access_node.cpp`, supprimer la condition `nowMs >= unlockUntilMs_` | C++ : tests |
| Un badge révoqué passe | supprimer le contrôle de révocation | C++ : tests |
| Faiblesse de sécurité | utiliser `hashlib.md5` dans `backend/store.py` | bandit |
| Message invalide accepté | supprimer le contrôle de la décision dans `store.py` | Python : tests |

### Annuler le défaut

```powershell
git revert --no-edit HEAD
```

```powershell
git push
```

## Plan de secours

| Problème | Réaction |
|---|---|
| Pas de réseau (GitHub injoignable) | montrer le dernier build et ses rapports archivés, le dire clairement |
| Le build ne démarre pas en 2 minutes | bouton « Scrutation Git » puis « Build Now » |
| Jenkins indisponible | tests en local avec les commandes du `README.md` |
| Staging arrêté | relancer le dernier build |
| Docker ne démarre pas | captures et `docs/evidence/`, en précisant que ce sont des résultats enregistrés |

## Interdits

Ne jamais lancer `docker compose down -v`, `docker volume prune` ou `docker system prune`.
