import { Menu, ChevronDown, Info } from 'lucide-react';

interface Props {
  title: string;
  onMenuClick: () => void;
  methodologyOpen: boolean;
  onToggleMethodology: () => void;
}

export function ChatHeader({ title, onMenuClick, methodologyOpen, onToggleMethodology }: Props) {
  return (
    <header className="flex items-center gap-3 px-4 py-3 border-b border-gray-100 bg-white shrink-0 min-h-[56px]">
      {/* Hamburger — mobile only */}
      <button
        onClick={onMenuClick}
        className="lg:hidden p-1.5 rounded-lg hover:bg-gray-100 text-gray-500 transition-colors"
        title="Open sidebar"
      >
        <Menu size={20} />
      </button>

      {/* Model / conversation title */}
      <button className="
        flex items-center gap-1.5 px-2 py-1 rounded-lg
        hover:bg-gray-100 transition-colors group
      ">
        <span className="text-sm font-semibold text-gray-800 truncate max-w-[240px] lg:max-w-xs">
          {title}
        </span>
        <ChevronDown size={14} className="text-gray-400 group-hover:text-gray-600 transition-colors shrink-0" />
      </button>

      <div className="flex-1" />

      {/* Methodology explainer toggle */}
      <button
        onClick={onToggleMethodology}
        className={`
          flex items-center gap-1.5 px-2.5 py-1.5 rounded-lg text-xs font-medium
          transition-colors shrink-0
          ${methodologyOpen ? 'bg-gray-900 text-white' : 'text-gray-500 hover:bg-gray-100'}
        `}
        title="How we rank airports"
      >
        <Info size={14} />
        <span className="hidden sm:inline">How we rank airports</span>
      </button>
    </header>
  );
}
