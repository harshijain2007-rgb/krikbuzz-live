from app.auth import router as auth_router
from app.auth import initialize_auth_database, initialize_admin_from_env
from pydantic import BaseModel
from app.auth import get_current_user, get_admin_user
from app.chat import chat_router, initialize_chat_database
import asyncio
import random
import sqlite3
import json
from app.ai_service import generate_commentary, ask_match, ask_match_fallback
from pathlib import Path
from contextlib import asynccontextmanager, closing
from fastapi import FastAPI, WebSocket, WebSocketDisconnect, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware


# DATABASE SETUP

DB_PATH = Path(__file__).resolve().parent.parent / "krikbuzz.db"


def initialize_database():
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS deliveries (
                sequence INTEGER PRIMARY KEY,
                match_id TEXT NOT NULL,
                delivery_data TEXT NOT NULL
            )
        """)
        db.commit()



def load_saved_deliveries():
    global sequence

    with closing(sqlite3.connect(DB_PATH)) as db:
        rows = db.execute(
            "SELECT delivery_data FROM deliveries "
            "WHERE match_id = ? ORDER BY sequence",
            ("demo",)
        ).fetchall()

    for row in rows:
        deliveries.append(json.loads(row[0]))

    sequence = max(
        (ball["sequence"] for ball in deliveries),
        default=0
    )

    for ball in deliveries:
        match_state["runs"] += ball["runs"]

        if ball["wicket"]:
            match_state["wickets"] += 1

        if ball["legal"]:
            match_state["balls"] += 1

    print("DATABASE LOADED:", sequence, "deliveries")

def save_delivery(delivery):
    with closing(sqlite3.connect(DB_PATH)) as db:
        db.execute(
            """
            INSERT INTO deliveries
            (sequence, match_id, delivery_data)
            VALUES (?, ?, ?)
            """,
            (
                delivery["sequence"],
                "demo",
                json.dumps(delivery)
            )
        )
        db.commit()

def initialize_predictions_database():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                over_number INTEGER NOT NULL,
                bucket TEXT NOT NULL,
                actual_runs INTEGER,
                points INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                UNIQUE(user_id, over_number)
            )
        """)
        db.commit()


class PredictionRequest(BaseModel):
    bucket: str
class AskRequest(BaseModel):
    question: str

VALID_BUCKETS = ["0-5", "6-10", "11-15", "16+"]


def score_predictions(over_number, actual_runs):

    with sqlite3.connect(DB_PATH) as db:

        rows = db.execute(
            """
            SELECT id, bucket
            FROM predictions
            WHERE over_number = ?
            """,
            (over_number,)
        ).fetchall()

        for prediction_id, bucket in rows:

            if bucket == "11+":
                predicted = 2
                actual = 2 if actual_runs >= 11 else (
                    1 if actual_runs >= 6 else 0
                )

            else:
                bucket_map = {
                    "0-5": 0,
                    "6-10": 1,
                    "11-15": 2,
                    "16+": 3
                }

                predicted = bucket_map[bucket]

                if actual_runs <= 5:
                    actual = 0
                elif actual_runs <= 10:
                    actual = 1
                elif actual_runs <= 15:
                    actual = 2
                else:
                    actual = 3

            if predicted == actual:
                points = 10
            elif abs(predicted - actual) == 1:
                points = 3
            else:
                points = 0

            db.execute(
                """
                UPDATE predictions
                SET actual_runs = ?, points = ?, status = 'scored'
                WHERE id = ?
                """,
                (actual_runs, points, prediction_id)
            )

        db.commit()

# PREDICTIONS DATABASE

def initialize_predictions_database():
    with sqlite3.connect(DB_PATH) as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS predictions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                over_number INTEGER NOT NULL,
                bucket TEXT NOT NULL,
                actual_runs INTEGER,
                points INTEGER DEFAULT 0,
                status TEXT DEFAULT 'pending',
                UNIQUE(user_id, over_number)
            )
        """)
        db.commit()


class PredictionRequest(BaseModel):
    bucket: str


VALID_BUCKETS = ["0-5", "6-10", "11-15", "16+"]


def score_predictions(over_number, actual_runs):
    with sqlite3.connect(DB_PATH) as db:

        rows = db.execute(
            """
            SELECT id, bucket
            FROM predictions
            WHERE over_number = ?
            """,
            (over_number,)
        ).fetchall()

        for prediction_id, bucket in rows:

            if bucket == "0-5":
                predicted = 0
            elif bucket == "6-10":
                predicted = 1
            elif bucket == "11-15":
                predicted = 2
            else:
                predicted = 3

            if actual_runs <= 5:
                actual = 0
            elif actual_runs <= 10:
                actual = 1
            elif actual_runs <= 15:
                actual = 2
            else:
                actual = 3

            if predicted == actual:
                points = 10
            elif abs(predicted - actual) == 1:
                points = 3
            else:
                points = 0

            db.execute(
                """
                UPDATE predictions
                SET actual_runs = ?, points = ?, status = 'scored'
                WHERE id = ?
                """,
                (actual_runs, points, prediction_id)
            )

        db.commit()

# MATCH STATE

match_state = {
    "match_id": "demo",
    "team1": "India",
    "team2": "Australia",
    "runs": 0,
    "wickets": 0,
    "balls": 0,
    "status": "live"
}

deliveries = []
sequence = 0
connections = set()
contract_connections = set()
delivery_lock = asyncio.Lock()



def get_match_data():
    legal_balls = match_state["balls"]

    run_rate = (
        round(match_state["runs"] * 6 / legal_balls, 2)
        if legal_balls > 0
        else 0.0
    )

    return {
        **match_state,
        "overs": f"{legal_balls // 6}.{legal_balls % 6}",
        "run_rate": run_rate,
        "deliveries": deliveries[-30:]
    }

async def generate_and_broadcast_commentary(delivery):
    commentary = await asyncio.to_thread(
        generate_commentary,
        delivery
    )

    delivery["commentary"] = commentary

    # Update the saved delivery
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """
            UPDATE deliveries
            SET delivery_data = ?
            WHERE sequence = ? AND match_id = ?
            """,
            (
                json.dumps(delivery),
                delivery["sequence"],
                "demo"
            )
        )
        db.commit()

    
async def generate_and_broadcast_commentary(delivery):
    try:
        commentary = await asyncio.to_thread(
            generate_commentary,
            delivery
        )
    except Exception as error:
        print("Commentary generation failed:", error)
        commentary = (
            f"{delivery['label']}: "
            f"{delivery['runs']} run(s) added."
        )

    delivery["commentary"] = commentary

    # Save the commentary
    with sqlite3.connect(DB_PATH) as db:
        db.execute(
            """
            UPDATE deliveries
            SET delivery_data = ?
            WHERE sequence = ? AND match_id = ?
            """,
            (
                json.dumps(delivery),
                delivery["sequence"],
                "demo"
            )
        )
        db.commit()

    # Broadcast commentary to connected fans
    message = {
        "type": "commentary",
        "sequence": delivery["sequence"],
        "commentary": commentary
    }

    disconnected = []

    for connection in connections.copy():
        try:
            await connection.send_json(message)
        except Exception:
            disconnected.append(connection)

    for connection in disconnected:
        connections.discard(connection)

# RECORD A DELIVERY


async def record_delivery(
    runs,
    label,
    legal=True,
    wicket=False,
    extra=None
):
    global sequence

    async with delivery_lock:

        # Sync sequence with the database before creating a new delivery
     
        with sqlite3.connect(DB_PATH) as db:
         row = db.execute(
        "SELECT COALESCE(MAX(sequence), 0) FROM deliveries"
    ).fetchone()

        sequence = max(sequence, row[0])
        next_sequence = sequence + 1
        over_number = match_state["balls"] // 6

        delivery = {
            "sequence": next_sequence,
            "over_number": over_number,
            "runs": runs,
            "label": label,
            "legal": legal,
            "wicket": wicket,
            "extra": extra,
            "commentary": (
                "Wicket! The batter is out."
                if wicket
                else f"{label}: {runs} run(s) added."
            )
        }

        # Save delivery permanently
        save_delivery(delivery)

        sequence = next_sequence
        deliveries.append(delivery)

        # Lock predictions when this over begins
        with sqlite3.connect(DB_PATH) as db:
            db.execute(
                """
                UPDATE predictions
                SET status = 'locked'
                WHERE over_number = ? AND status = 'pending'
                """,
                (over_number,)
            )
            db.commit()

        # Update scoreboard
        match_state["runs"] += runs

        if wicket:
            match_state["wickets"] += 1

        if legal:
            match_state["balls"] += 1

            # Score predictions after 6 legal balls
            if match_state["balls"] % 6 == 0:
                over_runs = sum(
                    ball["runs"]
                    for ball in deliveries
                    if ball["over_number"] == over_number
                )

                score_predictions(over_number, over_runs)

        # Broadcast delivery to connected fans
        message = {
            "type": "delivery",
            "delivery": delivery,
            "match": get_match_data()
        }

        disconnected = []

        for connection in connections.copy():
            try:
                await connection.send_json(message)
            except Exception:
                disconnected.append(connection)

        for connection in disconnected:
          connections.discard(connection)

        asyncio.create_task(
        generate_and_broadcast_commentary(delivery)
)        # Competition WebSocket format
        competition_message = {
            "type": "ball",
            "seq": delivery["sequence"],
            **delivery,
            "match": get_match_data()
        }

        disconnected = []

        for connection in contract_connections.copy():
            try:
                await connection.send_json(competition_message)
            except Exception:
                disconnected.append(connection)

        for connection in disconnected:
            contract_connections.discard(connection)

        return delivery
# AUTOMATIC MATCH SIMULATOR

async def simulate_match():
    print("SIMULATOR STARTED")

    while True:
        try:
            await asyncio.sleep(3)

            outcome = random.choices(
                ["0", "1", "2", "3", "4", "6", "W", "WD", "NB"],
                weights=[25, 25, 12, 3, 12, 7, 8, 5, 3]
            )[0]

            print("SIMULATOR GENERATED:", outcome)

            if outcome == "W":
                await record_delivery(0, "W", wicket=True)

            elif outcome == "WD":
                await record_delivery(
                    1, "WD", legal=False, extra="wide"
                )

            elif outcome == "NB":
                await record_delivery(
                    1, "NB", legal=False, extra="no-ball"
                )

            else:
                await record_delivery(int(outcome), outcome)

        except Exception as error:
            print("SIMULATOR ERROR:", repr(error))


# APPLICATION LIFECYCLE

@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database()
    initialize_auth_database()
    initialize_admin_from_env()
    initialize_predictions_database()
    load_saved_deliveries()
    initialize_chat_database()
    task = asyncio.create_task(simulate_match())

    yield

    task.cancel()

    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(
    title="Krikbuzz Live",
    lifespan=lifespan
)
app.include_router(chat_router)

app.include_router(auth_router)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# API ROUTES

@app.get("/")
def home():
    return {"message": "Welcome to Krikbuzz Live!"}


@app.get("/health")
def health():
    return {"status": "healthy"}

@app.get("/api/health")
def api_health():
    return {"status": "ok"}

@app.get("/api/match/demo")
def get_match():
    return get_match_data()


@app.get("/api/match/demo/deliveries")
def get_deliveries():
    return deliveries


@app.post("/api/match/demo/ball/{run}")
async def add_ball(run: int):

    if run not in [0, 1, 2, 3, 4, 5, 6]:
        return {"error": "Invalid run value"}

    await record_delivery(run, str(run))
    return get_match_data()


@app.post("/api/match/demo/wicket")
async def add_wicket():

    await record_delivery(0, "W", wicket=True)
    return get_match_data()


@app.post("/api/match/demo/wide")
async def add_wide():

    await record_delivery(
        1, "WD", legal=False, extra="wide"
    )
    return get_match_data()


@app.post("/api/predictions")
def submit_prediction(
    data: PredictionRequest,
    user=Depends(get_current_user)
):
    if data.bucket not in VALID_BUCKETS:
        raise HTTPException(
            status_code=400,
            detail="Invalid prediction bucket"
        )

    current_over = match_state["balls"] // 6

    if match_state["balls"] % 6 != 0:
        target_over = current_over + 1
    else:
        target_over = current_over

    try:
        with sqlite3.connect(DB_PATH) as db:
            db.execute(
                """
                INSERT INTO predictions (user_id, over_number, bucket)
                VALUES (?, ?, ?)
                """,
                (user["id"], target_over, data.bucket)
            )
            db.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="You have already predicted for this over"
        )

    return {
        "message": "Prediction submitted!",
        "over_number": target_over,
        "bucket": data.bucket,
        "status": "pending"
    }

@app.get("/api/predictions/me")
def my_predictions(user=Depends(get_current_user)):
    with sqlite3.connect(DB_PATH) as db:
        rows = db.execute(
            """
            SELECT over_number, bucket, actual_runs, points, status
            FROM predictions
            WHERE user_id = ?
            ORDER BY over_number DESC
            """,
            (user["id"],)
        ).fetchall()

    return [
        {
            "over_number": row[0],
            "bucket": row[1],
            "actual_runs": row[2],
            "points": row[3],
            "status": row[4]
        }
        for row in rows
    ]


@app.get("/api/predictions/leaderboard")
def prediction_leaderboard():
    with sqlite3.connect(DB_PATH) as db:
        rows = db.execute(
            """
            SELECT users.username, COALESCE(SUM(predictions.points), 0) AS total_points
            FROM users
            LEFT JOIN predictions ON users.id = predictions.user_id
            GROUP BY users.id
            ORDER BY total_points DESC, users.username ASC
            """
        ).fetchall()

    return [
        {"username": row[0], "points": row[1]}
        for row in rows
    ]


# WEBSOCKET

@app.websocket("/ws/match/demo")
async def match_socket(
    websocket: WebSocket,
    last_seq: int = 0
):

    await websocket.accept()

    try:
        async with delivery_lock:

            missed = [
                ball for ball in deliveries
                if ball["sequence"] > last_seq
            ]

            for ball in missed:
                await websocket.send_json({
                    "type": "delivery",
                    "delivery": ball,
                    "match": get_match_data()
                })

            connections.add(websocket)

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        connections.discard(websocket)

    except Exception as error:
        print("WEBSOCKET ERROR:", repr(error))
        connections.discard(websocket)
@app.post("/api/ask")
async def ask_the_match(data: AskRequest):

    if not data.question.strip():
        raise HTTPException(
            status_code=400,
            detail="Question cannot be empty."
        )

    match_facts = {
        "match_id": "demo",
        "team1": match_state["team1"],
        "team2": match_state["team2"],
        "runs": match_state["runs"],
        "wickets": match_state["wickets"],
        "legal_balls": match_state["balls"],
        "overs": (
            f"{match_state['balls'] // 6}."
            f"{match_state['balls'] % 6}"
        ),
        "run_rate": round(
            match_state["runs"] * 6 / match_state["balls"], 2
        ) if match_state["balls"] > 0 else 0,
        "recent_deliveries": deliveries[-10:]
    }

    answer = ask_match_fallback(data.question, match_facts)

    return {
        "question": data.question,
        "answer": answer
    }
# ==========================================
# COMPETITION API COMPATIBILITY ROUTES


@app.get("/api/matches")
def competition_matches():
    return [{
        **get_match_data(),
        "id": "demo"
    }]


@app.get("/api/matches/{match_id}/balls")
def competition_balls(match_id: str, since: int = 0):

    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    return {
        "balls": [
            {
                **ball,
                "seq": ball["sequence"]
            }
            for ball in deliveries
            if ball["sequence"] > since
        ]
    }


# Competition WebSocket
@app.websocket("/ws")
async def competition_match_socket(websocket: WebSocket):

    match_id = websocket.query_params.get("matchId", "demo")
    since = int(websocket.query_params.get("since", "0"))

    if match_id != "demo":
        await websocket.close(code=1008)
        return

    await websocket.accept()

    try:
        async with delivery_lock:

            missed = [
                ball for ball in deliveries
                if ball["sequence"] > since
            ]

            for ball in missed:
                await websocket.send_json({
                    "type": "ball",
                    "seq": ball["sequence"],
                    **ball,
                    "match": get_match_data()
                })

            contract_connections.add(websocket)

        while True:
            await websocket.receive_text()

    except WebSocketDisconnect:
        contract_connections.discard(websocket)

    except Exception as error:
        print("COMPETITION WEBSOCKET ERROR:", repr(error))
        contract_connections.discard(websocket)


# Competition predictions
class CompetitionPredictionRequest(BaseModel):
    innings: int
    over: int
    bucket: str


@app.post("/api/matches/{match_id}/predictions")
def competition_prediction(
    match_id: str,
    data: CompetitionPredictionRequest,
    user=Depends(get_current_user)
):

    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    if data.innings != 1:
        raise HTTPException(
            status_code=400,
            detail="Only the first innings is available in the demo match"
        )

    if data.bucket not in ["0-5", "6-10", "11+"]:
        raise HTTPException(
            status_code=400,
            detail="Invalid prediction bucket"
        )

    current_over = match_state["balls"] // 6

    if data.over < current_over:
        raise HTTPException(
            status_code=400,
            detail="This over has already started or finished"
        )

    if data.over > current_over + 1:
        raise HTTPException(
            status_code=400,
            detail="Predictions are only available for the current or next over"
        )

    try:
        with sqlite3.connect(DB_PATH) as db:
            db.execute(
                """
                INSERT INTO predictions
                (user_id, over_number, bucket)
                VALUES (?, ?, ?)
                """,
                (user["id"], data.over, data.bucket)
            )
            db.commit()

    except sqlite3.IntegrityError:
        raise HTTPException(
            status_code=409,
            detail="You have already predicted for this over"
        )

    return {
        "message": "Prediction submitted",
        "innings": data.innings,
        "over": data.over,
        "bucket": data.bucket,
        "status": "pending"
    }


@app.get("/api/matches/{match_id}/leaderboard")
def competition_leaderboard(match_id: str):

    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    return prediction_leaderboard()


# Competition Ask the Match
@app.post("/api/matches/{match_id}/ask")
async def competition_ask(match_id: str, data: AskRequest):

    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    return await ask_the_match(data)


# Admin-only simulation endpoint
@app.post("/api/matches/{match_id}/simulate")
async def competition_simulate(
    match_id: str,
    user=Depends(get_admin_user)
):

    if match_id != "demo":
        raise HTTPException(status_code=404, detail="Match not found")

    outcome = random.choice([0, 1, 2, 3, 4, 6])

    delivery = await record_delivery(outcome, str(outcome))

    return {
        "message": "Delivery simulated",
        "delivery": delivery
    }
