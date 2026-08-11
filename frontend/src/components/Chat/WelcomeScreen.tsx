import { Plane } from 'lucide-react';
import { SUGGESTED_PROMPTS } from '../../data/mockData';

interface Props {
  onPrompt: (prompt: string) => void;
}

export function WelcomeScreen({ onPrompt }: Props) {
  return (
    <div className="flex-1 flex flex-col items-center justify-center px-4 overflow-y-auto chat-scroll">
      <div className="w-full max-w-2xl mx-auto py-16 flex flex-col items-center gap-8">

        {/* Icon */}
        <div className="w-14 h-14 rounded-2xl bg-gray-900 flex items-center justify-center shadow-sm">
          <Plane size={26} className="text-white" />
        </div>

        {/* Greeting */}
        <div className="text-center space-y-2">
          <h1 className="text-2xl font-semibold text-gray-900 tracking-tight">
            Airport Investment Intelligence
          </h1>
          <p className="text-gray-500 text-sm leading-relaxed max-w-sm mx-auto">
            Ask about US airport congestion, long-haul mix, investment scores, and expansion opportunities.
          </p>
        </div>

        {/* Suggested prompts */}
        <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 w-full">
          {SUGGESTED_PROMPTS.map(prompt => (
            <button
              key={prompt}
              onClick={() => onPrompt(prompt)}
              className="
                text-left px-4 py-3.5 rounded-xl border border-gray-200
                text-sm text-gray-700 leading-snug
                hover:bg-gray-50 hover:border-gray-300
                active:bg-gray-100
                transition-colors duration-150
                group
              "
            >
              <span className="text-gray-400 group-hover:text-gray-600 mr-1.5 transition-colors">›</span>
              {prompt}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}
