# Étape 02 — Publication MQTT automatique

Cette version conserve le simulateur RFID et ajoute une publication MQTT lorsque `badge <ID>` crée un événement. Le message JSON contient `version`, `event_id` (UUID v4), `badge_id`, `timestamp` (UTC ISO 8601), `door_state`, `decision`.

## Installer et compiler dans Ubuntu / WSL

```bash
sudo apt update
sudo apt install -y libmosquitto-dev
cmake -S . -B build -DACCESSNODE_WITH_MQTT=ON
cmake --build build
ctest --test-dir build --output-on-failure
```

## Tester

Le service Mosquitto doit déjà être démarré sur localhost:1883. Ouvrir un terminal Ubuntu pour le récepteur :

```bash
mosquitto_sub -h localhost -t accessnode/events -v
```

Dans un autre terminal Ubuntu, lancer le simulateur :

```bash
./build/accessnode
```

Dans le programme, saisir :

```text
badge RFID-001
time 1000
badge RFID-003
```

Les JSON doivent apparaître dans le terminal récepteur. Ne pas retaper un exemple JSON comme une commande du simulateur.

## Limites de cette étape

Ce prototype publie sur le broker local sans authentification ni TLS : environnement de test uniquement. `MQTT publish: sent` confirme que la bibliothèque a accepté le message, pas son insertion dans une base. Un récepteur peut vérifier le transport. La gestion persistante des déconnexions et la pseudonymisation des badges seront améliorées ensuite. Ne pas publier de vraies données personnelles.
