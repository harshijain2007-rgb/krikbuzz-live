
import os
from dotenv import load_dotenv
from google import genai

load_dotenv()

API_KEY = os.getenv("GEMINI_API_KEY")

if not API_KEY:
    raise RuntimeError("GEMINI_API_KEY not found in .env")

client = genai.Client(api_key=API_KEY)


def generate_commentary(delivery):
    prompt = f"""
    You are a cricket commentator.

    Write ONE short, exciting sentence about this delivery.

    Runs: {delivery['runs']}
    Result: {delivery['label']}
    Wicket: {delivery['wicket']}
    Extra: {delivery['extra']}

    Do not invent any additional match facts.
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        return response.text.strip()

    except Exception as error:
        print("Commentary AI error:", error)
        return f"{delivery['label']}: {delivery['runs']} run(s)."


def moderate_chat_message(message):
    prompt = f"""
    You are a chat moderation system.

    Decide whether the message contains harassment,
    hate speech, threats, or abusive language.

    Return ONLY ALLOW or REJECT.

    Message: {message}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )

        result = response.text.strip().upper()

        if result == "ALLOW":
            return True

        if result == "REJECT":
            return False

        raise RuntimeError("Unexpected moderation response")

    except Exception as error:
        print("Moderation service unavailable:", error)
        raise RuntimeError("Moderation service unavailable")
def ask_match(question, match_facts):
    prompt = f"""
    You are the Ask the Match assistant for Krikbuzz Live.

    Answer the user's question using ONLY the match facts below.

    Rules:
    1. Never invent runs, wickets, players, or statistics.
    2. Do not assume facts that are not provided.
    3. If the information is insufficient, say:
       "I don't have enough stored match data to answer that yet."
    4. Keep the answer short and clear.

    MATCH FACTS:
    {match_facts}

    USER QUESTION:
    {question}
    """

    try:
        response = client.models.generate_content(
            model="gemini-3.5-flash-lite",
            contents=prompt
        )
        return response.text.strip()

    except Exception as error:
        print("Ask the Match AI error:", error)
        return "Sorry, Ask the Match is temporarily unavailable."
    
def ask_match_fallback(question, facts):

    q = question.lower().strip().rstrip("?.!")

    if q in [
        "what is the current score",
        "what's the current score",
        "what is the score",
        "current score",
        "how many runs have been scored"
    ]:
        return (
            f"The current score is "
            f"{facts['runs']}/{facts['wickets']} "
            f"after {facts['overs']} overs."
        )

    if q in [
        "how many wickets have fallen",
        "how many wickets",
        "wickets fallen"
    ]:
        return f"The team has lost {facts['wickets']} wickets."

    if q in [
        "what is the current run rate",
        "what is the run rate",
        "current run rate"
    ]:
        return f"The current run rate is {facts['run_rate']}."

    if q in [
        "how many overs have been completed",
        "how many overs",
        "current overs"
    ]:
        return f"The match is currently at {facts['overs']} overs."

    return "I don't have enough stored match data to answer that yet."