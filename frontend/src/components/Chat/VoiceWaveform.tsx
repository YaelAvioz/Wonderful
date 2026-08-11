// Pre-computed animation params for CSS fallback — organic look via varied speed/delay/height
const BAR_COUNT = 28;
const PARAMS = Array.from({ length: BAR_COUNT }, (_, i) => ({
  dur:   (0.5 + ((i * 7 + 3) % 9) * 0.11).toFixed(2) + 's',
  delay: (-((i * 5 + 2) % 13) * 0.09).toFixed(2) + 's',
  min:   12 + (i % 5) * 5,              // 12 – 32 %
  max:   38 + ((i * 3 + 1) % 7) * 9,   // 38 – 92 %
}));

interface Props {
  isActive: boolean;
  levels?: number[]; // 0–1 per bar; real audio data from Web Audio API
}

export function VoiceWaveform({ isActive, levels = [] }: Props) {
  const hasRealData = isActive && levels.length >= BAR_COUNT;

  return (
    <div className="flex items-center gap-[3px] h-6 w-full overflow-hidden">
      {Array.from({ length: BAR_COUNT }, (_, i) => {
        // Real audio data path — smooth live bars
        if (hasRealData) {
          const pct = 8 + (levels[i] ?? 0) * 88; // 8 % – 96 %
          return (
            <div
              key={i}
              className="w-[2px] shrink-0 rounded-full bg-gray-900"
              style={{
                height: `${pct}%`,
                transition: 'height 60ms ease-out',
              }}
            />
          );
        }

        // Inactive (normal state) — tiny flat grey lines
        if (!isActive) {
          return (
            <div
              key={i}
              className="w-[2px] shrink-0 rounded-full bg-gray-300"
              style={{ height: '20%' }}
            />
          );
        }

        // CSS animation fallback — organic waveform look
        const { dur, delay, min, max } = PARAMS[i];
        return (
          <div
            key={i}
            className="w-[2px] shrink-0 rounded-full bg-gray-900"
            style={{
              animation: `voice-bar ${dur} ${delay} ease-in-out infinite alternate`,
              '--bar-min': `${min}%`,
              '--bar-max': `${max}%`,
            } as React.CSSProperties}
          />
        );
      })}
    </div>
  );
}
