import { useMemo } from 'react';
import type { Message as MessageType } from '../../types';

interface Props {
  message: MessageType;
}

/** Very minimal markdown → HTML converter (bold, italic, code, headings, tables, lists). */
function renderMarkdown(text: string): string {
  let html = text
    // Escape HTML entities
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    // Headings
    .replace(/^### (.+)$/gm, '<h3>$1</h3>')
    .replace(/^## (.+)$/gm, '<h2>$1</h2>')
    .replace(/^# (.+)$/gm, '<h1>$1</h1>')
    // Bold + italic
    .replace(/\*\*\*(.+?)\*\*\*/g, '<strong><em>$1</em></strong>')
    .replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>')
    .replace(/\*(.+?)\*/g, '<em>$1</em>')
    // Inline code
    .replace(/`([^`]+)`/g, '<code>$1</code>')
    // Blockquote
    .replace(/^&gt; (.+)$/gm, '<blockquote>$1</blockquote>')
    // Horizontal rule
    .replace(/^---$/gm, '<hr class="border-gray-200 my-3" />');

  // Tables
  const tableRegex = /\|(.+)\|\n\|[-| :]+\|\n((?:\|.+\|\n?)+)/g;
  html = html.replace(tableRegex, (_match, header, rows) => {
    const headerCells = header.split('|').map((c: string) => c.trim()).filter(Boolean);
    const rowLines = rows.trim().split('\n');
    const thead = `<thead><tr>${headerCells.map((c: string) => `<th>${c}</th>`).join('')}</tr></thead>`;
    const tbody = `<tbody>${rowLines.map((row: string) => {
      const cells = row.split('|').map((c: string) => c.trim()).filter(Boolean);
      return `<tr>${cells.map((c: string) => `<td>${c}</td>`).join('')}</tr>`;
    }).join('')}</tbody>`;
    return `<table>${thead}${tbody}</table>`;
  });

  // Unordered lists
  html = html.replace(/((?:^- .+\n?)+)/gm, (block: string) => {
    const items = block.trim().split('\n').map((l: string) => `<li>${l.replace(/^- /, '')}</li>`).join('');
    return `<ul>${items}</ul>`;
  });

  // Ordered lists
  html = html.replace(/((?:^\d+\. .+\n?)+)/gm, (block: string) => {
    const items = block.trim().split('\n').map((l: string) => `<li>${l.replace(/^\d+\. /, '')}</li>`).join('');
    return `<ol>${items}</ol>`;
  });

  // Paragraphs (blank line separated)
  html = html
    .split(/\n{2,}/)
    .map(block => {
      const trimmed = block.trim();
      if (!trimmed) return '';
      if (/^<(h[1-3]|ul|ol|table|blockquote|hr)/.test(trimmed)) return trimmed;
      return `<p>${trimmed.replace(/\n/g, '<br />')}</p>`;
    })
    .join('\n');

  return html;
}

export function Message({ message }: Props) {
  const htmlContent = useMemo(
    () => (message.role === 'assistant' ? renderMarkdown(message.content) : ''),
    [message.content, message.role]
  );

  if (message.role === 'user') {
    return (
      <div className="flex justify-end mb-2 animate-fade-in">
        <div className="
          max-w-[70%] bg-[#f4f4f4] rounded-2xl px-4 py-3
          text-sm text-gray-900 leading-relaxed
          break-words
        ">
          {message.content}
        </div>
      </div>
    );
  }

  // Assistant
  return (
    <div className="flex items-start gap-3 mb-6 animate-fade-in">
      {/* Avatar */}
      <div className="w-7 h-7 rounded-full bg-gray-900 text-white flex items-center justify-center shrink-0 text-xs font-semibold mt-0.5">
        ✈
      </div>

      {/* Content */}
      <div
        className={`flex-1 min-w-0 text-sm text-gray-900 leading-relaxed message-content ${message.isStreaming ? 'streaming-cursor' : ''}`}
        dangerouslySetInnerHTML={{ __html: htmlContent || '&nbsp;' }}
      />
    </div>
  );
}
