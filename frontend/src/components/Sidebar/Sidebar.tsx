import { SquarePen, Settings, User } from 'lucide-react';
import type { Conversation } from '../../types';
import { ConversationList } from './ConversationList';

interface Props {
  conversations: Conversation[];
  activeId: string | null;
  onNewChat: () => void;
  onSelect: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}

export function Sidebar({ conversations, activeId, onNewChat, onSelect, onRename, onDelete }: Props) {
  return (
    <div className="flex flex-col h-full bg-sidebar text-white">

      {/* Top: logo + new chat */}
      <div className="flex items-center justify-between px-3 pt-4 pb-2 shrink-0">
        <span className="font-semibold text-sm text-white/90 tracking-tight pl-1">
          ✈ Airport AI
        </span>
        <button
          onClick={onNewChat}
          className="p-1.5 rounded-lg hover:bg-white/10 text-white/60 hover:text-white transition-colors"
          title="New chat"
        >
          <SquarePen size={18} />
        </button>
      </div>

      {/* New Chat button */}
      <div className="px-2 pb-3 shrink-0">
        <button
          onClick={onNewChat}
          className="
            flex items-center gap-2 w-full px-3 py-2.5 rounded-lg
            text-sm text-white/80 hover:text-white
            hover:bg-white/8 transition-colors
            border border-white/10 hover:border-white/20
          "
        >
          <span className="text-lg leading-none font-light text-white/60">+</span>
          New chat
        </button>
      </div>

      {/* Conversation list — independently scrollable */}
      <div className="flex-1 overflow-y-auto sidebar-scroll px-2 pb-2">
        <ConversationList
          conversations={conversations}
          activeId={activeId}
          onSelect={onSelect}
          onRename={onRename}
          onDelete={onDelete}
        />
      </div>

      {/* Bottom: user + settings */}
      <div className="shrink-0 border-t border-white/10 p-2 space-y-0.5">
        <button className="
          flex items-center gap-2.5 w-full px-3 py-2.5 rounded-lg
          text-sm text-white/70 hover:text-white hover:bg-white/8 transition-colors
        ">
          <Settings size={16} className="text-white/40" />
          Settings
        </button>
        <button className="
          flex items-center gap-2.5 w-full px-3 py-2.5 rounded-lg
          text-sm text-white/70 hover:text-white hover:bg-white/8 transition-colors
        ">
          <div className="w-6 h-6 rounded-full bg-gradient-to-br from-blue-400 to-purple-500 flex items-center justify-center shrink-0">
            <User size={13} className="text-white" />
          </div>
          Analyst
        </button>
      </div>
    </div>
  );
}
