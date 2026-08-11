import { useReducer, useCallback, useRef, useEffect } from 'react';
import type { Conversation, Message } from '../types';
import { generateTitle } from '../data/mockData';

// ── Types ──────────────────────────────────────────────────────────────────

type State = {
  conversations: Conversation[];
  activeId: string | null;
};

type Action =
  | { type: 'ADD_CONVERSATION'; payload: Conversation }
  | { type: 'SET_ACTIVE'; payload: string | null }
  | { type: 'ADD_MESSAGE'; payload: { convId: string; message: Message } }
  | { type: 'UPDATE_MESSAGE'; payload: { convId: string; msgId: string; content: string; isStreaming: boolean } }
  | { type: 'RENAME'; payload: { id: string; title: string } }
  | { type: 'DELETE'; payload: string };

// ── Persistence ────────────────────────────────────────────────────────────

const STORAGE_KEY = 'airport-ai-conversations';

function loadConversations(): Conversation[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    if (!raw) return [];
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    return (JSON.parse(raw) as any[]).map(c => ({
      ...c,
      createdAt: new Date(c.createdAt),
      updatedAt: new Date(c.updatedAt),
      messages: c.messages.map((m: Message & { timestamp: string }) => ({
        ...m,
        timestamp: new Date(m.timestamp),
        isStreaming: false, // never restore a mid-stream state
      })),
    }));
  } catch {
    return [];
  }
}

// ── Helpers ────────────────────────────────────────────────────────────────

const uid = () => Math.random().toString(36).slice(2, 10);

function reducer(state: State, action: Action): State {
  switch (action.type) {
    case 'ADD_CONVERSATION':
      return {
        ...state,
        conversations: [action.payload, ...state.conversations],
        activeId: action.payload.id,
      };

    case 'SET_ACTIVE':
      return { ...state, activeId: action.payload };

    case 'ADD_MESSAGE':
      return {
        ...state,
        conversations: state.conversations.map(c =>
          c.id !== action.payload.convId ? c : {
            ...c,
            messages: [...c.messages, action.payload.message],
            updatedAt: new Date(),
          }
        ),
      };

    case 'UPDATE_MESSAGE':
      return {
        ...state,
        conversations: state.conversations.map(c =>
          c.id !== action.payload.convId ? c : {
            ...c,
            messages: c.messages.map(m =>
              m.id !== action.payload.msgId ? m : {
                ...m,
                content: action.payload.content,
                isStreaming: action.payload.isStreaming,
              }
            ),
          }
        ),
      };

    case 'RENAME':
      return {
        ...state,
        conversations: state.conversations.map(c =>
          c.id !== action.payload.id ? c : { ...c, title: action.payload.title }
        ),
      };

    case 'DELETE': {
      const remaining = state.conversations.filter(c => c.id !== action.payload);
      return {
        conversations: remaining,
        activeId: state.activeId === action.payload
          ? (remaining[0]?.id ?? null)
          : state.activeId,
      };
    }

    default:
      return state;
  }
}

// ── Hook ───────────────────────────────────────────────────────────────────

export function useConversations() {
  const [state, dispatch] = useReducer(reducer, undefined, () => ({
    conversations: loadConversations(),
    activeId: null,
  }));

  // Persist conversations to localStorage whenever they change
  useEffect(() => {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(state.conversations));
  }, [state.conversations]);

  const abortRef = useRef<AbortController | null>(null);

  const activeConversation = state.conversations.find(c => c.id === state.activeId) ?? null;

  const createNewConversation = useCallback(() => {
    const conv: Conversation = {
      id: uid(),
      title: 'New Chat',
      messages: [],
      createdAt: new Date(),
      updatedAt: new Date(),
    };
    dispatch({ type: 'ADD_CONVERSATION', payload: conv });
  }, []);

  const setActiveId = useCallback((id: string | null) => {
    dispatch({ type: 'SET_ACTIVE', payload: id });
  }, []);

  const sendMessage = useCallback((content: string) => {
    if (!content.trim()) return;

    // Resolve or create conversation
    let convId = state.activeId;
    if (!convId || !state.conversations.find(c => c.id === convId)) {
      const conv: Conversation = {
        id: uid(),
        title: generateTitle(content),
        messages: [],
        createdAt: new Date(),
        updatedAt: new Date(),
      };
      dispatch({ type: 'ADD_CONVERSATION', payload: conv });
      convId = conv.id;
    } else {
      // Auto-title from first message
      const conv = state.conversations.find(c => c.id === convId);
      if (conv && conv.title === 'New Chat' && conv.messages.length === 0) {
        dispatch({ type: 'RENAME', payload: { id: convId, title: generateTitle(content) } });
      }
    }

    const finalConvId = convId;

    // User message
    const userMsg: Message = { id: uid(), role: 'user', content, timestamp: new Date() };
    dispatch({ type: 'ADD_MESSAGE', payload: { convId: finalConvId, message: userMsg } });

    // Placeholder streaming assistant message
    const assistantId = uid();
    const assistantMsg: Message = {
      id: assistantId, role: 'assistant', content: '', timestamp: new Date(), isStreaming: true,
    };
    dispatch({ type: 'ADD_MESSAGE', payload: { convId: finalConvId, message: assistantMsg } });

    // Cancel any previous in-flight request
    abortRef.current?.abort();
    const controller = new AbortController();
    abortRef.current = controller;

    // Call the real agent via FastAPI (/api proxied by Vite to localhost:8000)
    fetch('/api/chat', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ conversation_id: finalConvId, message: content }),
      signal: controller.signal,
    })
      .then(res => {
        if (!res.ok) throw new Error(`API error ${res.status}`);
        return res.json() as Promise<{ response: string }>;
      })
      .then(data => {
        dispatch({
          type: 'UPDATE_MESSAGE',
          payload: { convId: finalConvId, msgId: assistantId, content: data.response, isStreaming: false },
        });
      })
      .catch(err => {
        if ((err as Error).name === 'AbortError') return;
        dispatch({
          type: 'UPDATE_MESSAGE',
          payload: {
            convId: finalConvId,
            msgId: assistantId,
            content: '⚠️ Could not reach the agent. Is the API server running?\n\n`uv run uvicorn api:app --reload`',
            isStreaming: false,
          },
        });
      });
  }, [state.activeId, state.conversations]);

  const renameConversation = useCallback((id: string, title: string) => {
    dispatch({ type: 'RENAME', payload: { id, title } });
  }, []);

  const deleteConversation = useCallback((id: string) => {
    dispatch({ type: 'DELETE', payload: id });
    // Tell the backend to free the agent for this conversation
    fetch(`/api/conversation/${id}`, { method: 'DELETE' }).catch(() => {});
  }, []);

  return {
    conversations: state.conversations,
    activeConversation,
    activeId: state.activeId,
    setActiveId,
    createNewConversation,
    sendMessage,
    renameConversation,
    deleteConversation,
  };
}
