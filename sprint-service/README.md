# sprint-service — Sprint Intelligence

FastAPI backend owning sprints, velocity, burn-down, Jira sync, and the **MCP Jira server**.
Produces `sprint.events` and `ticket.events` on Kafka. Exposes `/api/v1/sprints`
(contract: `shared/api/sprints.openapi.yaml`).

## Run

```bash
# via Docker (from repo root)
docker compose --profile local-db --profile apps up -d --build sprint-service

# locally (needs Python 3.12)
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8001
```

`GET /health` → `{"status": "ok", "service": "sprint-service"}`

---

## Statut d'avancement

### ✅ Terminé

| Fonctionnalité | Détail |
|---|---|
| Health endpoint | `GET /health` |
| Jira OAuth 2.0 | Connexion bidirectionnelle, échange de tokens, stockage PostgreSQL |
| Modèles PostgreSQL | Tables `sprints`, `epics`, `tickets` avec champs AI (`ai_risk_score`, `ai_confidence`) |
| Full sync initial | Import des projets/epics/tickets existants depuis Jira (`GET /rest/api/3/project`) |
| Webhook listener | `POST /webhooks/jira` — reçoit `jira:issue_*` et `sprint_*` en temps réel |
| Sprint Service CRUD | `GET/POST/PUT/DELETE /api/v1/sprints` |
| Kafka producer | Émet `sprint.events` et `ticket.events` à chaque création/modification |
| MCP Jira Server | Expose `create_ticket`, `update_sprint`, `get_board`, `get_velocity` aux agents AI |

### 🔄 En cours

| Fonctionnalité | Détail |
|---|---|
| Tests d'intégration | Validation du flow complet webhook → Kafka → agent |

### 📋 À venir

| Fonctionnalité | Détail |
|---|---|
| Burn-down metrics | Calcul de vélocité et courbe burn-down par sprint |
| WebSocket Gateway | Push temps réel vers le frontend (Socket.IO) |
| Sprint Risk consumer | Consommer les alertes du Sprint Risk Agent |

---

## Endpoints disponibles

| Méthode | URL | Description |
|---|---|---|
| `GET` | `/health` | Santé du service |
| `GET` | `/api/v1/auth/jira/login` | Démarre le flow OAuth Jira |
| `GET` | `/api/v1/auth/jira/callback` | Callback OAuth (automatique) |
| `POST` | `/api/v1/sprints` | Créer un sprint |
| `GET` | `/api/v1/sprints/{id}` | Récupérer un sprint |
| `PUT` | `/api/v1/sprints/{id}` | Modifier un sprint |
| `POST` | `/webhooks/jira` | Recevoir les événements Jira |
| `GET` | `/api/v1/mcp/jira/get_board` | MCP — lire le board Jira |
| `POST` | `/api/v1/mcp/jira/create_ticket` | MCP — créer un ticket Jira |

---

## Connexion Jira (première fois)

1. Lancer le stack : `docker compose --profile local-db --profile apps up -d --build`
2. Ouvrir le navigateur : `http://localhost:8001/api/v1/auth/jira/login`
3. Autoriser l'application sur Jira
4. Le token est stocké automatiquement en base PostgreSQL

**Supprimer un token existant :**
```bash
docker exec -it origin-postgres-1 psql -U origin -d origin
DELETE FROM oauth_tokens WHERE provider = 'jira';
\q
```

---

## Variables d'environnement requises (`.env`)

```bash
JIRA_CLIENT_ID=
JIRA_CLIENT_SECRET=
JIRA_REDIRECT_URI=http://localhost:8001/api/v1/auth/jira/callback
JIRA_SITE=tonprojet.atlassian.net
DATABASE_URL=postgresql+asyncpg://origin:origin@postgres:5432/origin
KAFKA_BOOTSTRAP_SERVERS=kafka:29092
```

---

## Architecture interne

```
sprint-service/
├── app/
│   ├── main.py              # FastAPI app + Kafka lifespan
│   ├── kafka_producer.py    # Producer Kafka (sprint.events, ticket.events)
│   ├── api/v1/
│   │   ├── sprints.py       # CRUD sprints
│   │   └── jira.py          # OAuth Jira + webhook listener
│   └── mcp/
│       ├── jira_mcp.py      # MCP Jira Server (outils pour agents AI)
│       └── sprint_mcp.py    # MCP Sprint Server
```