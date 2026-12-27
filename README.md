# Krikbuzz Live 🏏

A full-stack live cricket match centre with real-time score updates, fan predictions, leaderboard, AI-powered commentary, and interactive fan chat.

## Live Demo

**Frontend:** https://krikbuzz-live-backend-ndjesd4df-harshijain2007-rgb.vercel.app/

**Backend:** https://krikbuzz-live-tyu5.onrender.com

## Tech Stack

- **Frontend:** HTML, CSS, JavaScript
- **Backend:** Python, FastAPI
- **Database:** SQLite
- **Real-time communication:** WebSockets
- **AI:** Google Gemini API
- **Deployment:** Vercel (frontend), Render (backend)

## Features

- User registration and login.
- Separate fan and admin roles.
- Live cricket scoreboard and ball-by-ball updates.
- WebSocket-based live match feed.
- Reconnection support with missed-delivery replay.
- Match predictions and leaderboard.
- Fan chat with rate limiting and AI moderation.
- AI-generated cricket commentary with fallback behaviour.
- Ask the Match for questions about stored match data.
- Voice input for Ask the Match.
- Progressive Web App support with offline app-shell caching.
- Responsive user interface.

## Project Structure

```text
krikbuzz-live/
├── backend/
│   ├── app/
│   ├── requirements.txt
│   └── ...
├── frontend/
│   ├── index.html
│   ├── style.css
│   ├── script.js
│   ├── manifest.json
│   ├── service-worker.js
│   ├── icon-192.png
│   └── icon-512.png
├── .env.example
├── README.md
└── ARCHITECTURE.md
```

## Local Setup

### 1. Clone the repository

```bash
git clone https://github.com/harshijain2007-rgb/krikbuzz-live.git
cd krikbuzz-live
```

### 2. Set up the backend

```bash
cd backend
python -m venv venv
```

Activate the environment:

**Windows:**
```bash
venv\Scripts\activate
```

**macOS/Linux:**
```bash
source venv/bin/activate
```

Install dependencies:

```bash
pip install -r requirements.txt
```

### 3. Configure environment variables

Create a `.env` file using the root `.env.example` as a reference.

Add the required configuration values, including your Gemini API key if AI features are enabled.

Never commit real credentials or secret keys.

### 4. Start the backend

From the `backend` directory:

```bash
uvicorn app.main:app --reload
```

Backend API documentation:

http://127.0.0.1:8000/docs

### 5. Run the frontend

Open `frontend/index.html` using a local development server such as VS Code Live Server.

The frontend API URL may need to be configured for your local backend.

## Test Logins

Use the following accounts only if they have been created in your local database or deployment.

| Role | Username | Password |
|---|---|---|
| Admin | Create using the admin setup script | Locally configured |
| Fan | Register through the application | User-created |

Do not publish real passwords, API keys, or private credentials in this repository.

## Feature Status

| Feature | Status |
|---|---|
| Authentication | Implemented |
| Fan/Admin roles | Implemented |
| Live scoreboard | Implemented |
| WebSocket delivery updates | Implemented |
| Reconnection replay | Implemented |
| Predictions | Implemented |
| Leaderboard | Implemented |
| Fan chat | Implemented |
| AI moderation | Implemented |
| AI commentary | Implemented with fallback |
| Ask the Match | Implemented |
| Voice input | Implemented |
| PWA offline app shell | Implemented and tested |

## AI Usage Log

Google Gemini is used for AI-assisted match commentary and chat moderation.

- Commentary uses match delivery information as input.
- Ask the Match answers questions using available stored match information.
- Chat moderation checks submitted messages before acceptance.
- A deterministic fallback is available when Gemini is unavailable or its quota is exceeded.

AI-generated responses are not treated as the source of truth for match scores or stored match statistics.

## Testing

The following behaviours have been tested during development:

- User login and authentication.
- Live delivery updates through WebSockets.
- Reconnection and delivery replay.
- Prediction and leaderboard functionality.
- Chat moderation.
- Ask the Match API.
- Voice input in a supported browser.
- PWA service worker registration.
- Offline loading of cached frontend files.

Live backend functionality requires an internet connection.

## Deployment

- Frontend hosted on Vercel.
- Backend hosted on Render.
- Frontend communicates with the backend through HTTP requests and WebSockets.

## Future Improvements

- Wicket push notifications.
- More persistent production database storage.
- Further improvements to AI-powered match analysis.

## Author

Developed as a full-stack cricket application project for the AccioJob India AI Open Round 2 challenge.