# Inventaire des preuves

Seules les preuves existantes sont marquées « disponible ».

| N° | Preuve | Emplacement | État |
|---|---|---|---|
| P01 | Tests système (JUnit, 11 cas) | `docs/evidence/2026-12-14/system-tests-junit.xml` | disponible |
| P02 | Mesures de performance | `docs/evidence/2026-12-14/perf-report.json` | disponible |
| P03 | Pannes broker et API (FI-02, FI-03) | `docs/evidence/2026-12-14/fault-injection.json` | disponible |
| P04 | Injections INC-01, 03, 06, 07 | `docs/evidence/2026-12-14/inject.log` | disponible |
| P05 | Injection de secret INC-02 (Gitleaks) | `docs/evidence/2026-12-14/inc02.log` | disponible |
| P06 | Campagne d'alertes Grafana | `docs/evidence/2026-12-14/grafana-alerts.json` et `.log` | disponible (branche `fix/alerte-rejets`) |
| P07 | Build Jenkins #19 : tests, couverture, Gitleaks, Trivy, analyse Sonar réussie ; échec à la lecture du report-task | Jenkins, job `accessnodes`, build #19 | disponible dans Jenkins |
| P08 | Quality Gate réussi | Jenkins + SonarQube `AccessNode` | **à produire** (après fusion du correctif) |
| P09 | Artefact publié dans Nexus et vérifié par SHA-256 | Nexus `accessnode-raw` | **à produire** (build avec `ENABLE_NEXUS`) |
| P10 | Alerte « rejets MQTT » déclenchée après correctif INC-08 | staging + webhook | **à produire** |
| P11 | Captures d'écran (Jenkins, SonarQube, Nexus, Grafana, tableau de bord) | `docs/evidence/` | **à produire** |
| P12 | Revue de code formelle consignée | commentaires de Pull Request | **à produire** (par le binôme) |
