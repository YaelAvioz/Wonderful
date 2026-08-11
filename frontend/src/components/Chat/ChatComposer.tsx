import { useState, useRef, useCallback, type KeyboardEvent } from 'react';
import { Paperclip, Mic, MicOff, ArrowUp } from 'lucide-react';
import { useVoiceInput } from '../../hooks/useVoiceInput';

interface Props {
  onSend: (message: string) => void;
}

export function ChatComposer({ onSend }: Props) {
  const [input, setInput] = useState('');
  const textareaRef = useRef<HTMLTextAreaElement>(null);
  const { isRecording, isSupported, toggle } = useVoiceInput();

  const hasText = input.trim().length > 0;

  // Auto-resize textarea
  const adjustHeight = useCallback(() => {
    const ta = textareaRef.current;
    if (!ta) return;
    ta.style.height = 'auto';
    ta.style.height = Math.min(ta.scrollHeight, 200) + 'px';
  }, []);

  const handleChange = (e: React.ChangeEvent<HTMLTextAreaElement>) => {
    setInput(e.target.value);
    adjustHeight();
  };

  const handleSend = useCallback(() => {
    if (!hasText) return;
    onSend(input.trim());
    setInput('');
    // Reset height
    if (textareaRef.current) textareaRef.current.style.height = 'auto';
  }, [hasText, input, onSend]);

  const handleKeyDown = (e: KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleVoice = () => {
    toggle(transcript => {
      setInput(prev => prev ? `${prev} ${transcript}` : transcript);
      setTimeout(adjustHeight, 0);
    });
  };

  return (
    <div className="shrink-0 px-4 pb-5 pt-2 bg-white">
      <div className="mx-auto max-w-3xl">
        {/* Composer container */}
        <div className="
          relative flex items-end gap-2
          bg-[#f4f4f4] border border-gray-200
          rounded-2xl px-3 py-3
          shadow-sm
          focus-within:border-gray-300 focus-within:shadow-md
          transition-shadow duration-150
        ">
          {/* Attachment button */}
          <button
            className="shrink-0 p-1.5 rounded-lg text-gray-400 hover:text-gray-600 hover:bg-gray-200/70 transition-colors mb-0.5"
            title="Attach file"
            type="button"
          >
            <Paperclip size={18} />
          </button>

          {/* Textarea */}
          <textarea
            ref={textareaRef}
            value={input}
            onChange={handleChange}
            onKeyDown={handleKeyDown}
            placeholder="Ask about airport investment opportunities…"
            rows={1}
            className="
              flex-1 bg-transparent resize-none outline-none
              text-sm text-gray-900 placeholder-gray-400
              leading-relaxed min-h-[24px] max-h-[200px]
              py-0.5 self-center
            "
          />

          {/* Right-side buttons */}
          <div className="flex items-center gap-1 shrink-0 mb-0.5">
            {/* Mic button */}
            {isSupported && (
              <div className="relative">
                {isRecording && (
                  <span className="absolute inset-0 rounded-full bg-red-500/20 animate-pulse-ring pointer-events-none" />
                )}
                <button
                  onClick={handleVoice}
                  type="button"
                  title={isRecording ? 'Stop recording' : 'Voice input'}
                  className={`
                    relative p-1.5 rounded-lg transition-colors
                    ${isRecording
                      ? 'text-red-500 bg-red-50 hover:bg-red-100'
                      : 'text-gray-400 hover:text-gray-600 hover:bg-gray-200/70'
                    }
                  `}
                >
                  {isRecording ? <MicOff size={18} /> : <Mic size={18} />}
                </button>
              </div>
            )}

            {/* Send button */}
            <button
              onClick={handleSend}
              disabled={!hasText}
              type="button"
              title="Send message"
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

        {/* Footer note */}
        <p className="text-center text-[11px] text-gray-400 mt-2">
          Scores based on BTS T-100 data · OurAirports · Gemini 2.5 Flash
        </p>
      </div>
    </div>
  );
}
