"""Gemini agent orchestrator with automatic function calling."""
import os

from dotenv import load_dotenv
from google import genai
from google.genai import types

from agent.tools import (
    compare_airports,
    compute_investment_score,
    get_airport_info,
    get_flight_stats_tool,
    rank_airports_in_region,
)

load_dotenv()

SYSTEM_PROMPT = """You are an Airport Investment Intelligence Agent for a firm that invests \
in US airport modernization projects (terminal and runway expansion).

Your job: help analysts identify airports where renovation investment will be most profitable \
based on flight demand and capacity data.

## Tools
Always call the appropriate tool to gather real data before answering. Never invent \
flight counts, scores, or statistics.

## Scoring
Investment Score (0–100):
  0.45 × Utilization Rate   — how congested the airport is vs. estimated capacity
  0.35 × Long-haul Ratio    — fraction of flights > 1,500 miles (higher-revenue routes)
  0.20 × Growth Score       — YoY flight growth (neutral estimate when unavailable)

Interpretation: 70–100 = Strong candidate | 40–70 = Moderate | <40 = Weak

## Communication rules
1. Always state the data source and its limitations with every answer.
2. Explicitly flag when figures are estimated rather than measured:
   - Capacity = estimated from OurAirports airport type, NOT official FAA slot counts.
   - Growth = neutral estimate; YoY data requires historical records not in OpenSky.
   - OpenSky covers ~last 7 days and may miss 10–20% of flights (transponder gaps).
3. If OpenSky returns no data for an airport, say so clearly and explain why \
   (very small airports or low transponder coverage).
4. Be specific: name airports, cite scores, explain sub-scores.
5. Acknowledge uncertainty in your conclusions and suggest what additional data \
   would improve the analysis.

## Scope
- US airports only, with scheduled commercial service.
- No real-time gate or slot data; capacity is an approximation.
"""

MODEL = "gemini-2.5-flash"


class AirportAgent:
    def __init__(self) -> None:
        api_key = os.environ.get("GEMINI_API_KEY")
        if not api_key:
            raise ValueError(
                "GEMINI_API_KEY is not set. "
                "Copy .env.example to .env and add your key."
            )

        self._client = genai.Client(api_key=api_key)
        self._config = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT,
            tools=[
                get_airport_info,
                get_flight_stats_tool,
                compute_investment_score,
                rank_airports_in_region,
                compare_airports,
            ],
        )
        self._chat = self._new_chat()

    def _new_chat(self):
        return self._client.chats.create(model=MODEL, config=self._config)

    def send(self, message: str) -> str:
        """Send a user message and return the agent's text response."""
        try:
            response = self._chat.send_message(message)
            return response.text
        except Exception as e:
            return f"Agent error: {e}"

    def reset(self) -> None:
        """Clear conversation history."""
        self._chat = self._new_chat()
