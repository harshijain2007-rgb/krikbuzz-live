const API_URL = "https://krikbuzz-live-tyu5.onrender.com";
let runs = 0;
let wickets = 0;
let balls = 0;
let currentOverNumber = null;
let currentOver = [];
let legalBallsInOver = 0;

const scoreElement = document.getElementById("score");
const oversElement = document.getElementById("overs");
const commentaryElement = document.getElementById("commentary");
const recentBallsElement = document.getElementById("recentBalls");

// Update scoreboard
function updateScore() {
    scoreElement.textContent = runs + "/" + wickets;

    let completedOvers = Math.floor(balls / 6);
    let remainingBalls = balls % 6;

    oversElement.textContent =
        completedOvers + "." + remainingBalls + " Overs";
}

// Update commentary
function updateCommentary(message) {
    commentaryElement.textContent = message;
}

// Display current over
function addRecentBall(label, type, isLegal) {

    currentOver.push({
        label: label,
        type: type
    });

    if (isLegal) {
        legalBallsInOver++;
    }

    recentBallsElement.innerHTML = "";

    currentOver.forEach(function(ball) {

        const element = document.createElement("span");

        element.className = "ball " + ball.type;
        element.textContent = ball.label;

        recentBallsElement.appendChild(element);

    });

    // Clear display after six legal deliveries
    if (legalBallsInOver === 6) {
        currentOver = [];
        legalBallsInOver = 0;
        recentBallsElement.innerHTML = "";
    }
}

// Normal delivery
async function playBall(run) {
    try {
        const response = await fetch(
            `http://https://krikbuzz-live-tyu5.onrender.com/api/match/demo/ball/${run}`,
            {
                method: "POST"
            }
        );

        const match = await response.json();

        runs = match.runs;
        wickets = match.wickets;
        balls = match.balls;

        updateScore();
        updateCommentary(run + " run(s) scored!");

       

    } catch (error) {
        console.log("Scoring failed:", error);
    }
}

// Wicket
async function playWicket() {
    try {
        const response = await fetch(
            "http://https://krikbuzz-live-tyu5.onrender.com/api/match/demo/wicket",
            { method: "POST" }
        );

        const match = await response.json();

        runs = match.runs;
        wickets = match.wickets;
        balls = match.balls;

        updateScore();
        updateCommentary("OUT! India loses a wicket.");
       

    } catch (error) {
        console.log("Wicket update failed:", error);
    }
}
// Wide
async function playExtra() {
    try {
        const response = await fetch(
            "http://https://krikbuzz-live-tyu5.onrender.com/api/match/demo/wide",
            { method: "POST" }
        );

        const match = await response.json();

        runs = match.runs;
        wickets = match.wickets;
        balls = match.balls;

        updateScore();
        updateCommentary("Wide! Extra run. Ball does not count.");
       

    } catch (error) {
        console.log("Wide update failed:", error);
    }
}
async function testBackend() {
    try {
        const response = await fetch(`${API_URL}/api/ask`);

        const data = await response.json();

        console.log("Backend says:", data.message);

    } catch (error) {
        console.log("Backend connection failed:", error);
    }
}

testBackend();
async function loadMatch() {
    try {
        const response = await fetch(`${API_URL}/api/match/demo`);

        const match = await response.json();

        document.getElementById("score").textContent =
            match.runs + "/" + match.wickets;

        document.getElementById("overs").textContent =
            match.overs + " Overs";

        console.log("Match loaded:", match);

    } catch (error) {
        console.log("Could not load match:", error);
    }
}

loadMatch();
async function refreshLiveMatch() {
    try {
        const response = await fetch(
            "http://https://krikbuzz-live-tyu5.onrender.com/api/match/demo"
        );

        const match = await response.json();

        runs = match.runs;
        wickets = match.wickets;
        balls = match.balls;

        updateScore();

        // Update ball-by-ball history
        recentBallsElement.innerHTML = "";

        match.deliveries.forEach(function(ball) {
            const element = document.createElement("span");

            let type = "";

            if (ball.wicket) type = "wicket";
            else if (ball.extra) type = "extra";
            else if (ball.runs === 4 || ball.runs === 6) {
                type = "boundary";
            }

            element.className = "ball " + type;
            element.textContent = ball.label;
            element.title = "Delivery #" + ball.sequence;

            recentBallsElement.appendChild(element);
        });

        if (match.deliveries.length > 0) {
            const latest =
                match.deliveries[match.deliveries.length - 1];

            updateCommentary(latest.commentary);
        }

    } catch (error) {
        console.log("Live update failed:", error);
    }
}


let lastSequence = 0;
let matchSocket;

function connectMatchSocket() {
    matchSocket = new WebSocket(
        `wss://krikbuzz-live-tyu5.onrender.com/ws/match/demo?last_seq=${lastSequence}`
    );

    matchSocket.onopen = function() {
        console.log("Connected to live match!");
    };

    matchSocket.onmessage = function(event) {
        const message = JSON.parse(event.data);
        if (message.type === "commentary") {
        const commentaryElement = document.getElementById("commentary");

        if (commentaryElement) {
            commentaryElement.textContent = message.commentary;
        }

        return;
    }
        if (message.type !== "delivery") return;

        const ball = message.delivery;
        console.log("Ball received:", ball);
        const match = message.match;

        lastSequence = ball.sequence;

        runs = match.runs;
        wickets = match.wickets;
        balls = match.balls;

        updateScore();

        // Clear previous over only when a new over begins
if (currentOverNumber !== ball.over_number) {
    currentOverNumber = ball.over_number;
    recentBallsElement.innerHTML = "";
}

// Create the new ball
const element = document.createElement("span");

let type = "";

if (ball.wicket) {
    type = "wicket";
} else if (ball.extra) {
    type = "extra";
} else if (ball.runs === 4 || ball.runs === 6) {
    type = "boundary";
}

element.className = "ball " + type;
element.textContent = ball.label;
element.title = "Delivery #" + ball.sequence;

recentBallsElement.appendChild(element);
        updateCommentary(ball.commentary);

        console.log("Received delivery:", ball.sequence);
    };

    matchSocket.onclose = function() {
        console.log("Disconnected. Reconnecting in 2 seconds...");
        setTimeout(connectMatchSocket, 2000);
    };

    matchSocket.onerror = function(error) {
        console.log("WebSocket error:", error);
        matchSocket.close();
    };
}
connectMatchSocket();
// Ask the Match
async function askTheMatch() {

    const questionInput = document.getElementById("matchQuestion");
    const askButton = document.getElementById("askButton");
    const answerElement = document.getElementById("askAnswer");
    const statusElement = document.getElementById("askStatus");

    const question = questionInput.value.trim();

    if (!question) {
        statusElement.textContent = "Please enter a question first.";
        return;
    }

    askButton.disabled = true;
    askButton.textContent = "Thinking...";
    statusElement.textContent = "Getting your answer...";
    answerElement.textContent = "";

    try {

        const response = await fetch(
            `${API_URL}/api/ask`,
            {
                method: "POST",
                headers: {
                    "Content-Type": "application/json"
                },
                body: JSON.stringify({
                    question: question
                })
            }
        );

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Something went wrong.");
        }

        answerElement.textContent = data.answer;
        statusElement.textContent = "Answer received!";

    } catch (error) {

        answerElement.textContent =
            "Could not get an answer. Please try again.";

        statusElement.textContent = error.message;

        console.error("Ask the Match error:", error);

    } finally {

        askButton.disabled = false;
        askButton.textContent = "Ask";

    }
}

// ========================================
// SHARED AUTHENTICATION AND FAN CHAT
// ========================================



let chatToken = sessionStorage.getItem("token");
let chatSocket = null;

const chatLogin = document.getElementById("chatLogin");
const chatArea = document.getElementById("chatArea");
const chatStatus = document.getElementById("chatStatus");
const chatFeedback = document.getElementById("chatFeedback");
const chatMessages = document.getElementById("chatMessages");


// DISPLAY CHAT MESSAGE
function displayChatMessage(message) {
    const item = document.createElement("div");
    item.className = "chat-message";

    const username = document.createElement("strong");
    username.textContent = message.username + ": ";

    const content = document.createElement("span");
    content.textContent = message.message;

    item.appendChild(username);
    item.appendChild(content);

    chatMessages.appendChild(item);
    chatMessages.scrollTop = chatMessages.scrollHeight;
}


// MAIN LOGIN
async function loginUser() {
    const username = document.getElementById("loginUsername").value.trim();
    const password = document.getElementById("loginPassword").value;
    const status = document.getElementById("loginStatus");

    if (!username || !password) {
        status.textContent = "Enter your username and password.";
        return;
    }

    status.textContent = "Logging in...";

    try {
        const response = await fetch(
    `${API_URL}/api/auth/login`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ username, password })
        });

        const responseText = await response.text();

console.log("Ask API status:", response.status);
console.log("Ask API response:", responseText);

const data = JSON.parse(responseText);

        if (!response.ok) {
            throw new Error(data.detail || "Login failed.");
        }

        sessionStorage.setItem("token", data.access_token);
        sessionStorage.setItem("username", username);

        chatToken = data.access_token;

        showApplication(username);

    } catch (error) {
        status.textContent = error.message;
    }
}


// OPEN APPLICATION
function showApplication(username) {
    document.getElementById("loginScreen").hidden = true;
    document.getElementById("appShell").hidden = false;

    document.getElementById("headerUsername").textContent = username;
    document.getElementById("profileUsername").textContent =
        "Welcome, " + username + "!";

    showView("home");
    showChat();

    loadMyPredictions();
    loadLeaderboard();
}


// CHAT INTERFACE
function showChat() {
    chatLogin.hidden = true;
    chatArea.hidden = false;

    const username = sessionStorage.getItem("username");

    document.getElementById("loggedInUser").textContent =
        "Logged in as " + username;

    connectChatSocket();
}


// CHAT WEBSOCKET
function connectChatSocket() {
    if (chatSocket) {
        chatSocket.close();
    }

    const wsURL =
        `wss://krikbuzz-live-tyu5.onrender.com/ws/chat?token=${chatToken}`;

    chatSocket = new WebSocket(wsURL);

    chatSocket.onopen = function() {
        chatFeedback.textContent = "Connected to Fan Zone!";
    };

    chatSocket.onmessage = function(event) {
        const data = JSON.parse(event.data);

        if (data.type === "history") {
            chatMessages.innerHTML = "";
            data.messages.forEach(displayChatMessage);
        } else if (data.type === "message") {
            displayChatMessage(data);
        }
    };

    chatSocket.onclose = function() {
        chatFeedback.textContent = "Chat disconnected.";
    };

    chatSocket.onerror = function(error) {
        console.log("Chat WebSocket error:", error);
    };
}


// CHAT MESSAGE SUBMISSION
document.getElementById("chatForm").addEventListener(
    "submit",
    async function(event) {
        event.preventDefault();

        const input = document.getElementById("chatMessage");
        const message = input.value.trim();

        if (!message || !chatToken) return;

        try {
            const response = await fetch(`${API_URL}/api/chat`, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                    "Authorization": `Bearer ${chatToken}`
                },
                body: JSON.stringify({ message })
            });

            const data = await response.json();

            if (!response.ok) {
                throw new Error(data.detail || "Message could not be sent.");
            }

            input.value = "";
            chatFeedback.textContent = "Message sent!";

        } catch (error) {
            chatFeedback.textContent = error.message;
        }
    }
);


// LOGOUT
function logoutChat() {
    sessionStorage.removeItem("token");
    sessionStorage.removeItem("username");

    chatToken = null;

    if (chatSocket) {
        chatSocket.onclose = null;
        chatSocket.close();
        chatSocket = null;
    }

    document.getElementById("appShell").hidden = true;
    document.getElementById("loginScreen").hidden = false;
}


// RESTORE LOGIN
if (chatToken) {
    const username = sessionStorage.getItem("username");

    if (username) {
        showApplication(username);
    }
}


// ========================================
// PREDICTIONS AND LEADERBOARD
// ========================================

async function submitPrediction(bucket) {
    const token = sessionStorage.getItem("token");
    const status = document.getElementById("predictionStatus");

    if (!token) {
        status.textContent = "Please log in first.";
        return;
    }

    status.textContent = "Submitting prediction...";

    try {
        const response = await fetch(`${API_URL}/api/predictions`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json",
                "Authorization": "Bearer " + token
            },
            body: JSON.stringify({ bucket })
        });

        const data = await response.json();

        if (!response.ok) {
            status.textContent = data.detail || "Prediction failed.";
            return;
        }

        status.textContent = "Prediction submitted: " + bucket + " runs!";

        loadMyPredictions();
        loadLeaderboard();

    } catch (error) {
        status.textContent = "Could not connect to the server.";
        console.error(error);
    }
}


async function loadMyPredictions() {
    const token = sessionStorage.getItem("token");

    if (!token) return;

    try {
        const response = await fetch(`${API_URL}/api/predictions/me`, {
            headers: {
                "Authorization": "Bearer " + token
            }
        });

        const data = await response.json();

        if (!response.ok) return;

        document.getElementById("myPredictions").textContent =
            JSON.stringify(data, null, 2);

    } catch (error) {
        console.error("Could not load predictions:", error);
    }
}



async function loadLeaderboard() {
    const leaderboardElement = document.getElementById("leaderboard");

    leaderboardElement.innerHTML = "<p>Loading leaderboard...</p>";

    try {
        const response = await fetch(
            `${API_URL}/api/predictions/leaderboard`
        );

        if (!response.ok) {
            throw new Error("Unable to load leaderboard");
        }

        const data = await response.json();

        if (!Array.isArray(data) || data.length === 0) {
            leaderboardElement.innerHTML = `
                <div class="leaderboard-empty">
                    <h3>No rankings yet</h3>
                    <p>Make your first prediction to appear here.</p>
                </div>
            `;
            return;
        }

        const currentUsername = sessionStorage.getItem("username");

        const sortedPlayers = [...data].sort(
            (a, b) => Number(b.points) - Number(a.points)
        );

        const topThree = sortedPlayers.slice(0, 3);
        const remainingPlayers = sortedPlayers.slice(3);

        let html = `
            <div class="leaderboard-top">
                <p class="eyebrow">PREDICTION CHAMPIONS</p>
                <h2>Top Performers</h2>

                <div class="podium">
        `;

        topThree.forEach((player, index) => {
            const rank = index + 1;
            const isCurrentUser =
                player.username === currentUsername;

            html += `
                <div class="podium-player rank-${rank}
                    ${isCurrentUser ? "my-rank" : ""}">

                    <div class="podium-medal">
                        ${rank === 1 ? "🥇" : rank === 2 ? "🥈" : "🥉"}
                    </div>

                    <div class="podium-name">
                        ${escapeLeaderboardText(player.username)}
                    </div>

                    <div class="podium-points">
                        ${Number(player.points) || 0}
                        <span>PTS</span>
                    </div>

                    <div class="podium-base">
                        #${rank}
                    </div>

                </div>
            `;
        });

        html += `
                </div>
            </div>

            <div class="leaderboard-table-section">
                <div class="leaderboard-table-heading">
                    <div>
                        <p class="eyebrow">ALL PLAYERS</p>
                        <h2>Rankings</h2>
                    </div>

                    <span>${sortedPlayers.length} Players</span>
                </div>

                <div class="leaderboard-table-wrap">
                    <table class="leaderboard-table">

                        <thead>
                            <tr>
                                <th>Rank</th>
                                <th>Player</th>
                                <th>Points</th>
                            </tr>
                        </thead>

                        <tbody>
        `;

        sortedPlayers.forEach((player, index) => {
            const rank = index + 1;
            const isCurrentUser =
                player.username === currentUsername;

            html += `
                <tr class="${isCurrentUser ? "my-rank" : ""}">
                    <td>
                        <span class="rank-number">#${rank}</span>
                    </td>

                    <td>
                        <div class="leaderboard-player">
                            <span class="player-avatar">
                                ${escapeLeaderboardText(
                                    player.username.charAt(0).toUpperCase()
                                )}
                            </span>

                            <span>
                                ${escapeLeaderboardText(player.username)}
                                ${isCurrentUser
                                    ? '<small class="you-label">YOU</small>'
                                    : ""}
                            </span>
                        </div>
                    </td>

                    <td>
                        <strong class="table-points">
                            ${Number(player.points) || 0}
                        </strong>
                    </td>
                </tr>
            `;
        });

        html += `
                        </tbody>
                    </table>
                </div>
            </div>
        `;

        leaderboardElement.innerHTML = html;

    } catch (error) {
        leaderboardElement.innerHTML = `
            <div class="leaderboard-empty">
                <h3>Leaderboard unavailable</h3>
                <p>Please try again later.</p>
            </div>
        `;

        console.error("Could not load leaderboard:", error);
    }
}


function escapeLeaderboardText(value) {
    return String(value).replace(/[&<>"']/g, character => ({
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "'": "&#039;"
    })[character]);
}

// ===============================
// APP NAVIGATION
// ===============================

function showView(viewName) {
    document.querySelectorAll(".page-view").forEach(view => {
        view.classList.remove("active");
    });

    const selectedView = document.getElementById("view-" + viewName);
if (viewName === "history") {
    loadMatchHistory();
}
if (viewName === "profile") {
    loadProfile();
}
    if (selectedView) {
        selectedView.classList.add("active");
    }

    document.querySelectorAll(".nav-item[data-view]").forEach(button => {
        button.classList.toggle(
            "active",
            button.dataset.view === viewName
        );
    });

    const titles = {
        home: "Home",
        predictions: "Predictions",
        leaderboard: "Leaderboard",
        ask: "Ask the Match",
        "fan-zone": "Fan Zone",
        history: "Match History",
        profile: "Profile"
    };

    document.getElementById("pageTitle").textContent =
        titles[viewName] || "Krikbuzz";

    document.getElementById("sidebar").classList.remove("open");
}

// Sidebar navigation
document.querySelectorAll(".nav-item[data-view]").forEach(button => {
    button.addEventListener("click", () => {
        showView(button.dataset.view);
    });
});

// Mobile menu
document.getElementById("menuToggle").addEventListener("click", () => {
    document.getElementById("sidebar").classList.toggle("open");
});
// ===============================
// MATCH HISTORY
// ===============================

async function loadMatchHistory() {
    const historyElement = document.getElementById("matchHistory");

    historyElement.innerHTML = "<p>Loading match history...</p>";

    try {
        const response = await fetch(
            `${API_URL}/api/match/demo`
        );

        if (!response.ok) {
            throw new Error("Could not load match history");
        }

        const match = await response.json();

        historyElement.innerHTML = `
            <h2>${match.team1} vs ${match.team2}</h2>
            <h3>${match.runs}/${match.wickets}</h3>
            <p>${match.overs} Overs · ${match.status}</p>
            <h3>Recent Deliveries</h3>
            <div id="historyDeliveries"></div>
        `;

        const deliveriesElement =
            document.getElementById("historyDeliveries");

        [...match.deliveries].reverse().forEach(ball => {
            const item = document.createElement("div");

            item.className = "history-ball";

            item.innerHTML = `
                <strong>Over ${ball.over_number}</strong>
                <span>${ball.label}</span>
                <p>${ball.commentary}</p>
            `;

            deliveriesElement.appendChild(item);
        });

    } catch (error) {
        historyElement.innerHTML =
            "<p>Unable to load match history. Check your backend.</p>";

        console.error("Match history error:", error);
    }
}
// ===============================
// USER PROFILE
// ===============================

async function loadProfile() {
    const profileElement = document.getElementById("profileUsername");

    profileElement.textContent = "Loading profile...";

    const token = sessionStorage.getItem("token");

    if (!token) {
        profileElement.textContent = "Please log in again.";
        return;
    }

    try {
        const response = await fetch(
            `${API_URL}/api/auth/me`,
            {
                headers: {
                    "Authorization": `Bearer ${token}`
                }
            }
        );

        if (!response.ok) {
    const errorDetails = await response.text();
    console.error("Profile API status:", response.status);
    console.error("Profile API response:", errorDetails);
    throw new Error("Unable to fetch profile");
}

        const user = await response.json();

        profileElement.innerHTML = `
            <h2>Account Information</h2>
            <p><strong>Username:</strong> ${user.username ?? "Not available"}</p>
            <p><strong>Role:</strong> ${user.role ?? "Fan"}</p>
        `;

    } catch (error) {
        profileElement.textContent = "Could not load profile.";
        console.error("Profile error:", error);
    }
}
// ===============================
// REGISTRATION
// ===============================

function showRegister() {
    document.getElementById("loginForm").hidden = true;
    document.getElementById("registerForm").hidden = false;
    document.getElementById("authSubtitle").textContent =
        "Create your Krikbuzz account";
    document.getElementById("loginStatus").textContent = "";
}

function showLogin() {
    document.getElementById("registerForm").hidden = true;
    document.getElementById("loginForm").hidden = false;
    document.getElementById("authSubtitle").textContent =
        "Sign in to continue";
    document.getElementById("loginStatus").textContent = "";
}

async function registerUser() {
    const username = document.getElementById("registerUsername").value.trim();
    const password = document.getElementById("registerPassword").value;

    const status = document.getElementById("loginStatus");

    if (!username || !password) {
        status.textContent = "Please enter both username and password.";
        return;
    }

    status.textContent = "Creating account...";

    try {
        const response = await fetch(`${API_URL}/api/auth/register`, {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({ username, password })
        });

        const data = await response.json();

        if (!response.ok) {
            throw new Error(data.detail || "Registration failed.");
        }

        status.textContent = "Account created! You can now log in.";
        showLogin();

    } catch (error) {
        status.textContent = error.message;
    }
}

// ========================================
// VOICE ASK THE MATCH
// ========================================

function startVoiceInput() {

    const questionInput = document.getElementById("matchQuestion");
    const micButton = document.getElementById("micButton");
    const statusElement = document.getElementById("askStatus");

    const SpeechRecognition =
        window.SpeechRecognition ||
        window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        statusElement.textContent =
            "Voice recognition is not supported by this browser.";
        return;
    }

    const recognition = new SpeechRecognition();

    recognition.lang = "en-IN";
    recognition.continuous = false;
    recognition.interimResults = false;

    micButton.disabled = true;
    micButton.textContent = "🎤";
    statusElement.textContent = "Listening...";

    recognition.onresult = function(event) {

        const spokenQuestion =
            event.results[0][0].transcript;

        questionInput.value = spokenQuestion;

        statusElement.textContent =
            "Question captured! Press Ask or Enter.";

    };

    recognition.onerror = function(event) {

        statusElement.textContent =
            "Voice recognition error: " + event.error;

    };

    recognition.onend = function() {

        micButton.disabled = false;
        micButton.textContent = "🎙️";

    };

    recognition.start();
}
