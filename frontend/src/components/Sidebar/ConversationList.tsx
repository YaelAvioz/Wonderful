import type { Conversation, ConversationGroup } from '../../types';
import { ConversationItem } from './ConversationItem';

interface Props {
  conversations: Conversation[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onRename: (id: string, title: string) => void;
  onDelete: (id: string) => void;
}

function groupConversations(conversations: Conversation[]): ConversationGroup[] {
  const now = new Date();
  const startOfToday = new Date(now.getFullYear(), now.getMonth(), now.getDate());
  const startOfYesterday = new Date(startOfToday); startOfYesterday.setDate(startOfYesterday.getDate() - 1);
  const startOf7DaysAgo = new Date(startOfToday); startOf7DaysAgo.setDate(startOf7DaysAgo.getDate() - 7);

  const groups: ConversationGroup[] = [
    { label: 'Today', conversations: [] },
    { label: 'Yesterday', conversations: [] },
    { label: 'Previous 7 days', conversations: [] },
    { label: 'Older', conversations: [] },
  ];

  for (const conv of conversations) {
    const d = new Date(conv.updatedAt);
    if (d >= startOfToday)        groups[0].conversations.push(conv);
    else if (d >= startOfYesterday) groups[1].conversations.push(conv);
    else if (d >= startOf7DaysAgo)  groups[2].conversations.push(conv);
    else                            groups[3].conversations.push(conv);
  }

  return groups.filter(g => g.conversations.length > 0);
}

export function ConversationList({ conversations, activeId, onSelect, onRename, onDelete }: Props) {
  const groups = groupConversations(conversations);

  if (conversations.length === 0) {
    return (
      <p className="px-3 py-6 text-xs text-white/30 text-center">No conversations yet.</p>
    );
  }

  return (
    <div className="space-y-4">
      {groups.map(group => (
        <div key={group.label}>
          <p className="px-3 mb-1 text-[10px] font-semibold uppercase tracking-wider text-white/30">
            {group.label}
          </p>
          <div className="space-y-0.5">
            {group.conversations.map(conv => (
              <ConversationItem
                key={conv.id}
                conversation={conv}
                isActive={conv.id === activeId}
                onSelect={() => onSelect(conv.id)}
                onRename={title => onRename(conv.id, title)}
                onDelete={() => onDelete(conv.id)}
              />
            ))}
          </div>
        </div>
      ))}
    </div>
  );
}
