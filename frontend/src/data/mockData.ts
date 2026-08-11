export const SUGGESTED_PROMPTS = [
  'Which airports in New England are strong candidates for terminal expansion?',
  'Compare LAX and Santa Ana airport congestion levels.',
  'What percentage of flights out of Anchorage are long haul?',
  'What is the unmet flight demand in SFO and why?',
];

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
