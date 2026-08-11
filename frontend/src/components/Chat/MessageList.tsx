import { useEffect, useRef } from 'react';
import type { Message as MessageType } from '../../types';
import { Message } from './Message';

interface Props {
  messages: MessageType[];
}

export function MessageList({ messages }: Props) {
  const bottomRef = useRef<HTMLDivElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  // Auto-scroll to bottom when messages change
  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages.length, messages[messages.length - 1]?.content]);

  return (
    <div
      ref={containerRef}
      className="flex-1 overflow-y-auto chat-scroll"
    >
      <div className="mx-auto max-w-3xl px-4 py-8">
        {messages.map(msg => (
          <Message key={msg.id} message={msg} />
        ))}
        <div ref={bottomRef} />
      </div>
    </div>
  );
}
