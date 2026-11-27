# AccessNode — version pédagogique accélérée

Voir [DEMARRAGE_RAPIDE.md](DEMARRAGE_RAPIDE.md) pour les étapes de compilation, tests et démarrage.

## Architecture
C++ simulateur ➜ Mosquitto MQTT ➜ FastAPI (abonné MQTT) ➜ SQLite ➜ Dashboard

Cette version regroupe le précédent récepteur Python dans le processus FastAPI, réduit le nombre de terminaux et ajoute tests + instrumentation. Ne pas utiliser sur une porte réelle sans revue sécurité.
