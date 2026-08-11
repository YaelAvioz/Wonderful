import { Menu, ChevronDown } from 'lucide-react';

interface Props {
  title: string;
  onMenuClick: () => void;
}

export function ChatHeader({ title, onMenuClick }: Props) {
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
    </header>
  );
}
