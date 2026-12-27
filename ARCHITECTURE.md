# Krikbuzz Live: System Architecture

## 1. Overview

Krikbuzz Live is a full-stack cricket match centre built with a JavaScript frontend and a Python FastAPI backend.

The application provides real-time cricket updates, fan predictions, a leaderboard, user authentication, interactive chat, AI-assisted commentary, and Ask the Match functionality.

The backend manages match state, database operations, authentication, predictions, and WebSocket communication.

## 2. Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| Database | SQLite |
| Real-time communication | WebSockets |
| AI commentary | Google Gemini API |
| Authentication | JWT-based authentication |
| Deployment | Vercel and Render |
| Offline support | Progressive Web App (PWA) |

## 3. System Architecture Diagram

```mermaid
flowchart TD
    A[Fan / Admin] --> B[Frontend: HTML, CSS, JavaScript]

    B -->|HTTP Requests| C[FastAPI Backend]
    B <-->|WebSocket| C

    C --> D[Authentication Module]
    C --> E[Match Engine]
    C --> F[Prediction Engine]
    C --> G[Chat Module]
    C --> H[AI Service]

    E --> I[(SQLite Database)]
    F --> I
    D --> I
    G --> I

    E --> J[Match Simulator]
    J --> E

    H --> K[Gemini API]
    H --> L[Deterministic Fallback]

    E -->|Live Delivery Events| B
    H -->|Commentary| B
```

## 4. Backend Structure

The backend is organized into the following modules:

### `main.py`

The main application module.

Responsibilities:
- Creates and configures the FastAPI application.
- Initializes databases during application startup.
- Maintains match state and delivery sequence numbers.
- Generates and broadcasts live deliveries.
- Handles prediction scoring.
- Provides HTTP API endpoints.
- Manages WebSocket connections.
- Runs the automatic match simulator.
- Provides compatibility endpoints for the competition API.

### `auth.py`

Handles authentication-related functionality.

It provides authentication routes, database initialization, current-user authentication, and admin authorization dependencies.

### `chat.py`

Handles fan chat functionality through a separate chat router and WebSocket communication.

It also initializes the chat database and integrates message moderation.

### `ai_service.py`

Contains AI-related services, including:
- AI commentary generation.
- Ask the Match response functionality.
- Fallback response handling.

## 5. Database Design

SQLite is used for persistent application data.

### Deliveries Table

| Field | Description |
|---|---|
| sequence | Unique delivery sequence number |
| match_id | Identifier of the match |
| delivery_data | JSON representation of the delivery |

The sequence number is used to maintain delivery order and support reconnection replay.

### Predictions Table

| Field | Description |
|---|---|
| id | Unique prediction identifier |
| user_id | User who submitted the prediction |
| over_number | Target over |
| bucket | Predicted run range |
| actual_runs | Actual runs scored |
| points | Points awarded |
| status | Prediction status |

A unique constraint on `(user_id, over_number)` prevents a user from submitting multiple predictions for the same over.

### Authentication and Chat Data

Authentication and chat database initialization are handled by their respective modules.

Their detailed table structures are maintained in `auth.py` and `chat.py`.

## 6. Live Match Data Flow

1. The automatic simulator generates a cricket outcome.
2. The backend creates a delivery with a unique sequence number.
3. The delivery is stored in SQLite.
4. Match state is updated with runs, wickets, and legal balls.
5. The delivery is broadcast to connected WebSocket clients.
6. Prediction results are calculated when an over is completed.
7. AI commentary is generated asynchronously and broadcast separately.

The live delivery flow does not need to wait for commentary generation.

## 7. WebSocket Communication

Krikbuzz Live supports two match WebSocket interfaces.

### Application WebSocket

`/ws/match/demo`

This connection:
- Accepts a `last_seq` parameter.
- Replays deliveries newer than the supplied sequence.
- Sends new delivery events to connected clients.

### Competition WebSocket

`/ws`

This connection:
- Accepts `matchId` and `since` query parameters.
- Replays missed deliveries.
- Sends new ball events using the competition-compatible message format.

Both connections use sequence numbers to support recovery after disconnection.

## 8. Prediction and Scoring Logic

Fans submit predictions for an over using predefined run buckets.

The backend:
- Validates the selected bucket.
- Prevents duplicate predictions for the same user and over.
- Locks pending predictions when the over begins.
- Calculates actual runs after six legal deliveries.
- Updates prediction points.

Scoring:
- Exact bucket match: 10 points.
- Adjacent bucket: 3 points.
- Other outcomes: 0 points.

The leaderboard aggregates prediction points for each user.

## 9. AI Integration

### AI Commentary

The backend calls the commentary-generation service asynchronously using a background task.

The generated commentary is saved with its corresponding delivery and broadcast to connected fans.

If commentary generation fails, a deterministic fallback message is used.

### Ask the Match

The backend gathers current match facts, including:
- Runs and wickets.
- Overs and legal balls.
- Run rate.
- Recent deliveries.

The current Ask the Match endpoint uses a deterministic fallback response function to answer from the supplied match facts.

### Chat Moderation

Chat messages are processed through the chat module, which integrates AI moderation before accepting messages.

## 10. API Endpoints

### Match

| Method | Endpoint |
|---|---|
| GET | `/api/match/demo` |
| GET | `/api/match/demo/deliveries` |
| POST | `/api/match/demo/ball/{run}` |
| POST | `/api/match/demo/wicket` |
| POST | `/api/match/demo/wide` |

### Predictions

| Method | Endpoint |
|---|---|
| POST | `/api/predictions` |
| GET | `/api/predictions/me` |
| GET | `/api/predictions/leaderboard` |

### Ask the Match

| Method | Endpoint |
|---|---|
| POST | `/api/ask` |

### Competition Compatibility

| Method | Endpoint |
|---|---|
| GET | `/api/matches` |
| GET | `/api/matches/{match_id}/balls` |
| POST | `/api/matches/{match_id}/predictions` |
| GET | `/api/matches/{match_id}/leaderboard` |
| POST | `/api/matches/{match_id}/ask` |
| POST | `/api/matches/{match_id}/simulate` |

### WebSockets

- `/ws/match/demo`
- `/ws`

## 11. Design Trade-offs

### SQLite instead of a separate database server

SQLite keeps the application simple to develop and deploy. It avoids the overhead of managing a separate database service.

### In-memory match state with SQLite persistence

The current match state is maintained in memory for fast access. Saved deliveries are loaded from SQLite during startup to rebuild the scoreboard.

### WebSockets for live updates

WebSockets provide a persistent connection between the frontend and backend, avoiding repeated polling for every delivery.

### Background AI commentary

Commentary generation runs separately from the live delivery broadcast. This prevents an external AI service from delaying the primary delivery flow.

### Deterministic fallback

The application can continue providing basic commentary when the AI service is unavailable or its quota is exceeded.

### Separate frontend and backend deployment

The frontend and backend are deployed independently, allowing each component to be maintained and updated separately.

## 12. Limitations and Future Improvements

- Use a production-grade persistent database for more reliable deployment storage.
- Introduce Redis Pub/Sub for multi-instance real-time broadcasting.
- Add wicket push notifications.
- Improve match analytics and innings summaries.
- Expand automated testing and monitoring.

## 13. Deployment

- Frontend: Vercel
- Backend: Render
- Database: SQLite

The frontend communicates with the backend using HTTP APIs and WebSocket connections.