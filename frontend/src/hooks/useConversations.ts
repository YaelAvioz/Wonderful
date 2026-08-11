import { useReducer, useCallback, useRef } from 'react';
import type { Conversation, Message } from '../types';
import { INITIAL_CONVERSATIONS, getMockResponse, generateTitle } from '../data/mockData';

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
  const [state, dispatch] = useReducer(reducer, {
    conversations: INITIAL_CONVERSATIONS,
    activeId: INITIAL_CONVERSATIONS[0]?.id ?? null,
  });

  const streamRef = useRef<ReturnType<typeof setInterval> | null>(null);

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

    // Simulate streaming
    const fullText = getMockResponse(content);
    let pos = 0;
    const CHUNK = 4;
    const DELAY = 18;

    if (streamRef.current) clearInterval(streamRef.current);
    streamRef.current = setInterval(() => {
      pos = Math.min(pos + CHUNK, fullText.length);
      const done = pos >= fullText.length;
      dispatch({
        type: 'UPDATE_MESSAGE',
        payload: { convId: finalConvId, msgId: assistantId, content: fullText.slice(0, pos), isStreaming: !done },
      });
      if (done && streamRef.current) {
        clearInterval(streamRef.current);
        streamRef.current = null;
      }
    }, DELAY);
  }, [state.activeId, state.conversations]);

  const renameConversation = useCallback((id: string, title: string) => {
    dispatch({ type: 'RENAME', payload: { id, title } });
  }, []);

  const deleteConversation = useCallback((id: string) => {
    dispatch({ type: 'DELETE', payload: id });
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
