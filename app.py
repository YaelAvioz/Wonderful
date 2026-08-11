"""Streamlit chat interface for the Airport Investment Intelligence Agent."""
import streamlit as st

from agent.orchestrator import AirportAgent

st.set_page_config(
    page_title="Airport Investment Intelligence",
    page_icon="✈",
    layout="wide",
)

st.title("Airport Investment Intelligence Agent")
st.caption(
    "Data: OurAirports · OpenSky Network / reference flight-activity dataset · "
    "Scored by deterministic KPI engine · LLM: Gemini"
)


# ── Session state ─────────────────────────────────────────────────────────────

def _init_state() -> None:
    if "agent" not in st.session_state:
        try:
            st.session_state.agent = AirportAgent()
        except ValueError as e:
            st.error(str(e))
            st.stop()
    if "messages" not in st.session_state:
        st.session_state.messages = []
    if "pending_input" not in st.session_state:
        st.session_state.pending_input = None


_init_state()


# ── Sidebar ───────────────────────────────────────────────────────────────────

with st.sidebar:
    st.header("Example questions")
    examples = [
        "Which airports in New England are strong candidates for terminal expansion?",
        "Compare LAX and SNA congestion levels.",
        "What percentage of flights out of Anchorage are long haul?",
        "What is the unmet flight demand in SFO and why?",
        "Rank airports in California by investment opportunity.",
        "Is Burlington, VT a good investment target?",
    ]
    for ex in examples:
        if st.button(ex, use_container_width=True, key=f"ex_{ex[:30]}"):
            st.session_state.pending_input = ex

    st.divider()
    if st.button("Clear conversation", use_container_width=True):
        st.session_state.messages = []
        st.session_state.agent.reset()
        st.session_state.pending_input = None
        st.rerun()

    st.divider()
    with st.expander("How we rank airports"):
        st.markdown(
            "**Investment Screening Score** (0-100) — a deterministic screening "
            "heuristic based on traffic scale, capacity pressure, and long-haul "
            "activity. *Not* a financial ROI or profitability prediction.\n\n"
            "- **50% Capacity Pressure** — observed flight activity ÷ estimated "
            "capacity proxy. Not official airport slot/terminal utilization.\n"
            "- **30% Traffic Scale** — observed daily flights vs. a fixed reference "
            "ceiling. Not a measure of passenger demand.\n"
            "- **20% Long-haul Share** — share of flights ≥ 1,500 miles\n\n"
            "Capacity is an airport-size proxy (large/medium/small), not official "
            "FAA/gate data. There is no cost or revenue data available, so this "
            "score never estimates profitability or ROI. True unmet demand "
            "(rejected bookings, unscheduled routes) cannot be measured from this "
            "data — Capacity Pressure is offered as an evidence-based proxy only.\n\n"
            "Every value is labeled **observed** (live public API), **static "
            "reference** (curated, non-live), **estimated** (heuristic), or "
            "**derived** (calculated), each with a confidence level."
        )


# ── Voice input ───────────────────────────────────────────────────────────────

try:
    from streamlit_mic_recorder import speech_to_text  # type: ignore

    voice_text: str | None = speech_to_text(
        language="en",
        use_container_width=True,
        just_once=True,
        key="voice_input",
    )
    if voice_text and not st.session_state.pending_input:
        st.session_state.pending_input = voice_text
except ImportError:
    pass


# ── Chat messages ─────────────────────────────────────────────────────────────

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])


# ── Input ─────────────────────────────────────────────────────────────────────

text_input: str | None = st.chat_input("Ask about airport investment opportunities...")
prompt: str | None = text_input or st.session_state.pending_input
st.session_state.pending_input = None


# ── Handle prompt ─────────────────────────────────────────────────────────────

if prompt:
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Querying flight data and scoring airports..."):
            response = st.session_state.agent.send(prompt)
        st.markdown(response)

    st.session_state.messages.append({"role": "assistant", "content": response})
    st.rerun()
