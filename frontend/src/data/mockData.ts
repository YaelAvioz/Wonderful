import type { Conversation } from '../types';

const d = (daysAgo: number) => {
  const date = new Date();
  date.setDate(date.getDate() - daysAgo);
  date.setHours(date.getHours() - Math.floor(Math.random() * 6));
  return date;
};

const id = () => Math.random().toString(36).slice(2, 10);

export const SUGGESTED_PROMPTS = [
  'Which airports in New England are strong candidates for terminal expansion?',
  'Compare LAX and Santa Ana airport congestion levels.',
  'What percentage of flights out of Anchorage are long haul?',
  'What is the unmet flight demand in SFO and why?',
];

export const MOCK_RESPONSES: Record<string, string> = {
  newEngland: `Based on our investment scoring model (45% utilization · 35% long-haul ratio · 20% growth), here are the **New England** airport rankings:

| Rank | Airport | Score | Label |
|------|---------|-------|-------|
| 1 | Boston Logan (BOS) | 43.7 | Moderate |
| 2 | Hartford Bradley (BDL) | 28.4 | Weak |
| 3 | Providence (PVD) | 26.1 | Weak |
| 4 | Manchester-Boston (MHT) | 19.3 | Weak |
| 5 | Burlington (BTV) | 15.8 | Weak |

**Boston Logan (BOS)** is the clear standout at **43.7/100 (Moderate candidate)**:
- **Utilization**: 70% — 420 avg daily flights against an estimated 600-flight capacity
- **Long-haul ratio**: 25% of departures exceed 1,500 miles
- **Growth**: ~3.5% YoY (BTS data)

**Key insight**: BOS is approaching a utilization threshold where congestion becomes a tangible passenger experience problem. With Logan constrained by geography (water on three sides), terminal densification and gate efficiency projects offer strong ROI compared to greenfield alternatives.

**Smaller New England airports** (BDL, PVD, MHT) are significantly underutilized. Investment there would be speculative without demand catalysts.

> **Data note**: Capacity figures estimated from OurAirports type classification. YoY growth from BTS T-100 annual statistics.`,

  laxSna: `Here's a side-by-side comparison of **LAX** vs **SNA** (John Wayne / Orange County):

| Metric | LAX | SNA |
|--------|-----|-----|
| Investment Score | **67.3** | **52.1** |
| Label | Strong candidate | Moderate |
| Avg daily flights | 700 | 160 |
| Est. capacity | 600 slots/day | 150 slots/day |
| Utilization | **116%** (over capacity) | **107%** (over capacity) |
| Long-haul ratio | 45% | 25% |
| Growth (YoY) | 3.5% | 4.5% |

**LAX** is significantly more congested in absolute terms and handles far more long-haul international traffic, which carries higher revenue per gate. Terminal expansion ROI would be substantial given the demand overhang.

**SNA** is operating slightly over its estimated capacity with strong growth, driven by Orange County's business travel demand. Its slot constraints (limited by local noise ordinances and political agreements) create artificial scarcity — meaning any capacity expansion would fill immediately.

**Investment recommendation**: LAX scores higher due to scale and long-haul mix, but SNA's regulatory constraint makes any marginal capacity gain disproportionately valuable.`,

  anchorage: `**Anchorage (ANC)** — Long-haul Analysis:

Our routing data shows approximately **70% of ANC departures** travel more than 1,500 miles (our long-haul threshold).

This is the highest long-haul ratio of any major US airport in our dataset, driven by geography:

- **Seattle (SEA)**: ~1,450 miles — technically just under threshold, but close
- **Chicago (ORD)**: ~3,370 miles
- **New York (JFK)**: ~3,370 miles
- **Los Angeles (LAX)**: ~2,390 miles
- **Dallas (DFW)**: ~3,250 miles

Nearly every flight leaving Anchorage to the contiguous US qualifies as long-haul.

**Investment implication**: High long-haul ratio signals **premium revenue per gate** — international carriers and long-haul domestics pay significantly more in fees and support higher retail/concessions revenue per terminal sq ft. ANC's score of **38.4 (Weak candidate)** is held back by relatively low utilization (100 avg daily flights vs 600 capacity), suggesting the airport has substantial spare capacity and does not urgently need expansion — but any future demand growth would be high-value.`,

  sfo: `**San Francisco International (SFO)** — Demand Analysis

**Investment Score: 62.8 (Moderate candidate)**

| KPI | Value |
|-----|-------|
| Avg daily flights | 500 |
| Estimated capacity | 600 slots/day |
| Utilization | 83% |
| Long-haul ratio | 50% |
| Growth (YoY) | 3% |

**Unmet demand drivers**:

1. **Bay Area tech corridor**: SFO serves Silicon Valley, one of the highest-income business travel markets in the world. Corporate demand consistently exceeds available seat capacity on key routes (NYC, LAX, London, Tokyo).

2. **International gateway constraints**: SFO is a major trans-Pacific hub. International terminal throughput is constrained — during peak hours, customs and immigration create a demand ceiling that exceeds physical gate count.

3. **Geographic limitations**: Like Logan, SFO is water-constrained. The airport sits on a landfill peninsula with limited room for physical expansion, making existing terminal optimization the only viable lever.

4. **Slot management**: Unlike JFK or LGA (which have formal slot controls), SFO manages congestion through scheduling coordination. This informal system leaves unmet demand on the table.

**Why this matters for investment**: The gap between 83% utilization and full capacity is *functional* capacity — SFO can't run at 100% without severe delays. Real effective capacity is closer to 75–80%, meaning current utilization already implies significant unmet demand. Gate efficiency projects (dual-loading bridges, faster turn times) would yield strong returns.`,

  california: `**California Airport Rankings** — Investment Opportunity Scores

| Rank | Airport | City | Score | Utilization | Long-haul |
|------|---------|------|-------|-------------|-----------|
| 1 | LAX | Los Angeles | **67.3** | 116% | 45% |
| 2 | SFO | San Francisco | **62.8** | 83% | 50% |
| 3 | SNA | Santa Ana | **52.1** | 107% | 25% |
| 4 | SAN | San Diego | **46.8** | 100% | 25% |
| 5 | SJC | San Jose | **38.4** | 73% | 20% |
| 6 | OAK | Oakland | **32.1** | 60% | 20% |
| 7 | BUR | Burbank | **29.7** | 40% | 15% |
| 8 | SMF | Sacramento | **28.9** | 67% | 20% |

**Top 3 takeaways**:
- **LAX** and **SNA** are both over nominal capacity — immediate expansion candidates
- **SFO**'s high long-haul ratio (50%) makes it the highest *revenue-quality* airport despite lower utilization
- **BUR** and **SMF** are significantly underutilized — speculative investments only

> Scores use BTS T-100 data. Capacity estimated from OurAirports airport type classification.`,
};

export function getMockResponse(userMessage: string): string {
  const msg = userMessage.toLowerCase();
  if (/new england|boston|bos|connecticut|vermont|maine|rhode island|nh\b/.test(msg))
    return MOCK_RESPONSES.newEngland;
  if (/lax.*sna|sna.*lax|santa ana|orange county/.test(msg) || (/lax/.test(msg) && /compare|vs|versus/.test(msg)))
    return MOCK_RESPONSES.laxSna;
  if (/anchorage|anc\b|alaska.*long|long.*alaska/.test(msg))
    return MOCK_RESPONSES.anchorage;
  if (/sfo|san francisco|unmet/.test(msg))
    return MOCK_RESPONSES.sfo;
  if (/california|ca.*rank|rank.*california/.test(msg))
    return MOCK_RESPONSES.california;

  return `I've analyzed your query: **"${userMessage.slice(0, 60)}${userMessage.length > 60 ? '…' : ''}"**

To give you a thorough investment analysis, I'd need to pull flight statistics and run our KPI scoring model. Based on general patterns:

**Scoring methodology (reminder)**:
- **45%** Utilization rate — avg daily flights vs estimated capacity
- **35%** Long-haul ratio — fraction of routes > 1,500 miles
- **20%** Growth trend — YoY flight count change

Could you specify:
1. Which airport(s) you'd like analyzed? (IATA code, city, or region)
2. Are you comparing multiple airports, or analyzing a single one?
3. Any specific KPI you'd like to focus on (congestion, long-haul mix, growth)?

I can then provide a detailed scoring breakdown with assumptions clearly labeled.`;
}

export function generateTitle(firstMessage: string): string {
  const words = firstMessage.trim().split(/\s+/);
  let title = '';
  for (const word of words) {
    const next = title ? `${title} ${word}` : word;
    if (next.length > 42) break;
    title = next;
  }
  return title || 'New Conversation';
}

// ── Mock initial data ──────────────────────────────────────────────────────

export const INITIAL_CONVERSATIONS: Conversation[] = [
  {
    id: id(),
    title: 'New England Airport Rankings',
    createdAt: d(0),
    updatedAt: d(0),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(0),
        content: 'Which airports in New England are strong candidates for terminal expansion?',
      },
      {
        id: id(), role: 'assistant', timestamp: d(0),
        content: MOCK_RESPONSES.newEngland,
      },
    ],
  },
  {
    id: id(),
    title: 'LAX vs SNA Congestion',
    createdAt: d(1),
    updatedAt: d(1),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(1),
        content: 'Compare LAX and Santa Ana airport congestion levels.',
      },
      {
        id: id(), role: 'assistant', timestamp: d(1),
        content: MOCK_RESPONSES.laxSna,
      },
    ],
  },
  {
    id: id(),
    title: 'Anchorage Long-haul Analysis',
    createdAt: d(2),
    updatedAt: d(2),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(2),
        content: 'What percentage of flights out of Anchorage are long haul?',
      },
      {
        id: id(), role: 'assistant', timestamp: d(2),
        content: MOCK_RESPONSES.anchorage,
      },
    ],
  },
  {
    id: id(),
    title: 'SFO Unmet Demand',
    createdAt: d(3),
    updatedAt: d(3),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(3),
        content: 'What is the unmet flight demand in SFO and why?',
      },
      {
        id: id(), role: 'assistant', timestamp: d(3),
        content: MOCK_RESPONSES.sfo,
      },
    ],
  },
  {
    id: id(),
    title: 'California Airport Rankings',
    createdAt: d(5),
    updatedAt: d(5),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(5),
        content: 'Rank airports in California by investment opportunity.',
      },
      {
        id: id(), role: 'assistant', timestamp: d(5),
        content: MOCK_RESPONSES.california,
      },
    ],
  },
  {
    id: id(),
    title: 'Scoring Methodology Overview',
    createdAt: d(9),
    updatedAt: d(9),
    messages: [
      {
        id: id(), role: 'user', timestamp: d(9),
        content: 'Can you explain the scoring methodology you use?',
      },
      {
        id: id(), role: 'assistant', timestamp: d(9),
        content: `Our **Investment Opportunity Score (0–100)** is a deterministic KPI combining three signals:\n\n**1. Utilization Rate (45%)** — avg daily flights ÷ estimated capacity. Captures current congestion stress.\n\n**2. Long-haul Ratio (35%)** — fraction of departures exceeding 1,500 miles. Proxies for revenue potential, since long-haul routes generate more gate fees, concession revenue, and attract premium travelers.\n\n**3. Growth Trend (20%)** — year-over-year flight count change from BTS T-100 data. Rising demand justifies capital expenditure.\n\nCapacity is estimated from OurAirports classification (large=600/day, medium=150/day, small=30/day) — not official FAA slot counts. This is clearly labeled as an assumption in all outputs.`,
      },
    ],
  },
];
