import { useState, useRef, useCallback, useEffect, type KeyboardEvent } from 'react';
import { Paperclip, Mic, ArrowUp, X } from 'lucide-react';
import { useVoiceInput } from '../../hooks/useVoiceInput';
import { VoiceWaveform } from './VoiceWaveform';

const BAR_COUNT = 28;

interface Props {
  onSend: (message: string) => void;
}

export function ChatComposer({ onSend }: Props) {
  const [input, setInput]           = useState('');
  const [interimText, setInterimText] = useState('');
  const [audioLevels, setAudioLevels] = useState<number[]>([]);

  const textareaRef  = useRef<HTMLTextAreaElement>(null);
  const audioCtxRef  = useRef<AudioContext | null>(null);
  const analyserRef  = useRef<AnalyserNode | null>(null);
  const streamRef    = useRef<MediaStream | null>(null);
  const rafRef       = useRef<number>(0);

  const { isRecording, isSupported, toggle, cancel } = useVoiceInput();
  const hasText = input.trim().length > 0;

  // ── Side-effects ──────────────────────────────────────────────────────────

  // Clear interim display when recording stops
  useEffect(() => {
    if (!isRecording) setInterimText('');
  }, [isRecording]);

  // Start/stop Web Audio API analysis in sync with recording state
  useEffect(() => {
    if (!isRecording) {
      cancelAnimationFrame(rafRef.current);
      streamRef.current?.getTracks().forEach(t => t.stop());
      audioCtxRef.current?.close().catch(() => {});
      audioCtxRef.current = null;
      analyserRef.current = null;
      streamRef.current   = null;
      setAudioLevels([]);
      return;
    }

    let alive = true;

    navigator.mediaDevices?.getUserMedia({ audio: true, video: false })
      .then(stream => {
        if (!alive) { stream.getTracks().forEach(t => t.stop()); return; }

        streamRef.current = stream;
        const ctx      = new AudioContext();
        audioCtxRef.current = ctx;
        const source   = ctx.createMediaStreamSource(stream);
        const analyser = ctx.createAnalyser();
        analyser.fftSize = 128;              // 64 frequency bins
        analyser.smoothingTimeConstant = 0.8;
        source.connect(analyser);
        analyserRef.current = analyser;

        const bufLen = analyser.frequencyBinCount; // 64
        const data   = new Uint8Array(bufLen);
        const step   = Math.max(1, Math.floor(bufLen / BAR_COUNT));

        const tick = () => {
          if (!analyserRef.current) return;
          analyserRef.current.getByteFrequencyData(data);
          setAudioLevels(
            Array.from({ length: BAR_COUNT }, (_, i) => (data[i * step] ?? 0) / 255)
          );
          rafRef.current = requestAnimationFrame(tick);
        };
        rafRef.current = requestAnimationFrame(tick);
      })
      .catch(() => {
        // Mic access failed — VoiceWaveform falls back to CSS animation
        if (alive) setAudioLevels([]);
      });

    return () => {
      alive = false;
      cancelAnimationFrame(rafRef.current);
    };
  }, [isRecording]);

  // ── Handlers ──────────────────────────────────────────────────────────────

  const adjustHeight = useCallback(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 200) + 'px';
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    if (isRecording) return;
    setInput(e.target.value);
    adjustHeight();
  };

  const handleSend = useCallback(() => {
    if (!hasText) return;
    onSend(input.trim());
    setInput('');
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  }, [hasText, input, onSend]);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // Start recording — transcript is appended to existing input when done
  const handleVoice = () => {
    toggle(
      transcript => {
        setInput(prev => `${prev}${prev && transcript ? ' ' : ''}${transcript}`);
        setInterimText('');
        setTimeout(adjustHeight, 0);
      },
      interim => setInterimText(interim),
    );
  };

  // Cancel recording — discards any captured speech
  const handleCancel = () => {
    cancel();
    setInterimText('');
  };

  // Show confirmed input + grey interim text while recording
  const displayValue = isRecording && interimText
    ? `${input}${input && interimText ? ' ' : ''}${interimText}`
    : input;

  // ── Render ────────────────────────────────────────────────────────────────

  return (
    <div className="shrink-0 px-4 pb-5 pt-2 bg-white">
      <div className="mx-auto max-w-3xl">

        {/* Composer shell — subtle red tint while recording */}
        <div className={`
          relative flex items-center gap-2
          rounded-2xl px-3 py-2.5 shadow-sm
          transition-all duration-200
          ${isRecording
            ? 'bg-[#f4f4f4] border border-red-200/60 shadow-[0_0_0_3px_rgba(239,68,68,0.07)]'
            : 'bg-[#f4f4f4] border border-gray-200 focus-within:border-gray-300 focus-within:shadow-md'
          }
        `}>

          {/* ── Left button: Attach ↔ Cancel ── */}
          <button
            onClick={isRecording ? handleCancel : undefined}
            type="button"
            title={isRecording ? 'Cancel recording' : 'Attach file'}
            className="shrink-0 p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-200/70 transition-colors"
          >
            {/* Crossfade between Paperclip and X */}
            <span className="relative block w-[18px] h-[18px]">
              <Paperclip
                size={18}
                className={`absolute inset-0 transition-all duration-200 ${
                  isRecording ? 'opacity-0 scale-75 rotate-12' : 'opacity-100 scale-100 rotate-0'
                }`}
              />
              <X
                size={18}
                className={`absolute inset-0 transition-all duration-200 ${
                  isRecording ? 'opacity-100 scale-100 rotate-0' : 'opacity-0 scale-75 -rotate-12'
                }`}
              />
            </span>
          </button>

          {/* ── Center: textarea ↔ waveform ── */}
          <div className="flex-1 relative min-w-0 min-h-[24px] flex items-center">

            {/* Normal textarea */}
            <textarea
              ref={textareaRef}
              value={displayValue}
              onChange={handleChange}
              onKeyDown={handleKeyDown}
              readOnly={isRecording}
              placeholder="Ask about airport investment opportunities…"
              rows={1}
              className={`
                w-full bg-transparent resize-none outline-none
                text-sm leading-relaxed min-h-[24px] max-h-[200px]
                placeholder-gray-400 py-0.5
                transition-opacity duration-200
                ${isRecording && !interimText ? 'opacity-0 pointer-events-none absolute' : ''}
                ${isRecording && interimText ? 'text-gray-400' : 'text-gray-900'}
                ${!isRecording ? 'opacity-100' : ''}
              `}
            />

            {/* Recording mode overlay — "Listening…" + waveform */}
            <div className={`
              absolute inset-0 flex items-center gap-2 min-w-0
              transition-opacity duration-200
              ${isRecording ? 'opacity-100' : 'opacity-0 pointer-events-none'}
            `}>
              {/* Label */}
              <span className="text-sm text-red-400 font-medium whitespace-nowrap shrink-0 select-none">
                Listening…
              </span>

              {/* Live waveform */}
              <div className="flex-1 min-w-0 overflow-hidden">
                <VoiceWaveform isActive={isRecording} levels={audioLevels} />
              </div>
            </div>
          </div>

          {/* ── Right: mic + (send) ── */}
          <div className="flex items-center gap-1 shrink-0">

            {/* Mic button */}
            <div className="relative">
              {isRecording && (
                <span className="recording-ring" aria-hidden="true" />
              )}
              <button
                onClick={isSupported ? handleVoice : undefined}
                type="button"
                disabled={!isSupported}
                title={
                  !isSupported ? 'Voice input requires Chrome/Edge on localhost or https'
                  : isRecording  ? 'Stop recording'
                  : 'Voice input'
                }
                className={`
                  relative flex items-center gap-1 p-1.5 rounded-lg transition-colors duration-150
                  ${!isSupported
                    ? 'text-gray-300 cursor-not-allowed'
                    : isRecording
                    ? 'text-red-500 bg-red-50 hover:bg-red-100'
                    : 'text-gray-400 hover:text-gray-600 hover:bg-gray-200/70'
                  }
                `}
              >
                {isRecording && (
                  <span className="w-2 h-2 rounded-full bg-red-500 animate-mic-pulse shrink-0" />
                )}
                <Mic size={18} />
              </button>
            </div>

            {/* Send button — collapses when recording */}
            <div
              className="overflow-hidden transition-all duration-200"
              style={{
                width:   isRecording ? 0 : 30,
                opacity: isRecording ? 0 : 1,
              }}
            >
              <button
                onClick={handleSend}
                disabled={!hasText}
                type="button"
                title="Send message"
                style={{ width: 30 }}
                className={`
                  p-1.5 rounded-lg transition-all duration-150
                  ${hasText
                    ? 'bg-gray-900 text-white hover:bg-gray-700 shadow-sm'
                    : 'bg-gray-200 text-gray-400 cursor-not-allowed'
                  }
                `}
              >
                <ArrowUp size={18} />
              </button>
            </div>
          </div>
        </div>

        {/* Footer note */}
        <p className="text-center text-[11px] text-gray-400 mt-2">
          Scores based on BTS T-100 data · OurAirports · Gemini 2.5 Flash
        </p>
      </div>
    </div>
  );
}
