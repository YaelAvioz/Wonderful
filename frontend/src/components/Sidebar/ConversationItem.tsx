import { useState, useRef, useEffect } from 'react';
import { MessageSquare, MoreHorizontal, Pencil, Trash2 } from 'lucide-react';
import type { Conversation } from '../../types';

interface Props {
  conversation: Conversation;
  isActive: boolean;
  onSelect: () => void;
  onRename: (title: string) => void;
  onDelete: () => void;
}

export function ConversationItem({ conversation, isActive, onSelect, onRename, onDelete }: Props) {
  const [menuOpen, setMenuOpen] = useState(false);
  const [renaming, setRenaming] = useState(false);
  const [draft, setDraft] = useState(conversation.title);
  const menuRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  // Close menu on outside click
  useEffect(() => {
    if (!menuOpen) return;
    const handler = (e: MouseEvent) => {
      if (!menuRef.current?.contains(e.target as Node)) setMenuOpen(false);
    };
    document.addEventListener('mousedown', handler);
    return () => document.removeEventListener('mousedown', handler);
  }, [menuOpen]);

  // Focus rename input
  useEffect(() => {
    if (renaming) inputRef.current?.select();
  }, [renaming]);

  const commitRename = () => {
    const trimmed = draft.trim();
    if (trimmed && trimmed !== conversation.title) onRename(trimmed);
    else setDraft(conversation.title);
    setRenaming(false);
  };

  return (
    <div
      className={`
        group relative flex items-center gap-2.5 px-3 py-2.5 rounded-lg cursor-pointer
        transition-colors duration-150 select-none
        ${isActive ? 'bg-white/10' : 'hover:bg-white/5'}
      `}
      onClick={() => { if (!renaming) onSelect(); }}
    >
      {/* Icon */}
      <MessageSquare size={15} className="shrink-0 text-white/40" />

      {/* Title / rename input */}
      {renaming ? (
        <input
          ref={inputRef}
          value={draft}
          onChange={e => setDraft(e.target.value)}
          onBlur={commitRename}
          onKeyDown={e => {
            if (e.key === 'Enter') commitRename();
            if (e.key === 'Escape') { setDraft(conversation.title); setRenaming(false); }
          }}
          onClick={e => e.stopPropagation()}
          className="flex-1 bg-white/10 text-white text-sm px-2 py-0.5 rounded outline-none min-w-0"
        />
      ) : (
        <span className="flex-1 text-sm text-white/80 truncate min-w-0 leading-snug">
          {conversation.title}
        </span>
      )}

      {/* Three-dot menu button — visible on hover or when menu open */}
      {!renaming && (
        <div ref={menuRef} className="relative shrink-0">
          <button
            onClick={e => { e.stopPropagation(); setMenuOpen(o => !o); }}
            className={`
              p-1 rounded transition-opacity duration-100
              text-white/40 hover:text-white/70
              ${menuOpen ? 'opacity-100' : 'opacity-0 group-hover:opacity-100'}
            `}
            title="More options"
          >
            <MoreHorizontal size={15} />
          </button>

          {/* Dropdown */}
          {menuOpen && (
            <div className="
              absolute right-0 top-7 z-50 w-40 py-1
              bg-[#2a2a2a] border border-white/10 rounded-lg shadow-xl
              animate-fade-in
            ">
              <button
                onClick={e => { e.stopPropagation(); setMenuOpen(false); setRenaming(true); }}
                className="flex items-center gap-2.5 w-full px-3 py-2 text-sm text-white/80 hover:bg-white/8 hover:text-white transition-colors"
              >
                <Pencil size={13} className="text-white/50" /> Rename
              </button>
              <button
                onClick={e => { e.stopPropagation(); setMenuOpen(false); onDelete(); }}
                className="flex items-center gap-2.5 w-full px-3 py-2 text-sm text-red-400 hover:bg-white/8 hover:text-red-300 transition-colors"
              >
                <Trash2 size={13} /> Delete
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
