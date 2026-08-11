import { useState } from 'react';
import { Sidebar } from './components/Sidebar/Sidebar';
import { ChatHeader } from './components/Chat/ChatHeader';
import { MessageList } from './components/Chat/MessageList';
import { WelcomeScreen } from './components/Chat/WelcomeScreen';
import { ChatComposer } from './components/Chat/ChatComposer';
import { MethodologyPanel } from './components/Chat/MethodologyPanel';
import { useConversations } from './hooks/useConversations';

export default function App() {
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [methodologyOpen, setMethodologyOpen] = useState(false);

  const {
    conversations,
    activeConversation,
    activeId,
    setActiveId,
    createNewConversation,
    sendMessage,
    renameConversation,
    deleteConversation,
  } = useConversations();

  const hasMessages = (activeConversation?.messages.length ?? 0) > 0;

  return (
    <div className="flex h-screen overflow-hidden bg-white">

      {/* Mobile overlay backdrop */}
      {sidebarOpen && (
        <div
          className="fixed inset-0 bg-black/40 z-40 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      {/* Sidebar */}
      <aside
        className={`
          fixed inset-y-0 left-0 z-50 w-[265px]
          transform transition-transform duration-300 ease-in-out
          lg:relative lg:translate-x-0 lg:flex-shrink-0
          ${sidebarOpen ? 'translate-x-0' : '-translate-x-full'}
        `}
      >
        <Sidebar
          conversations={conversations}
          activeId={activeId}
          onNewChat={() => { createNewConversation(); setSidebarOpen(false); }}
          onSelect={id => { setActiveId(id); setSidebarOpen(false); }}
          onRename={renameConversation}
          onDelete={deleteConversation}
        />
      </aside>

      {/* Main chat area */}
      <main className="flex flex-col flex-1 min-w-0 h-screen">
        <ChatHeader
          title={activeConversation?.title ?? 'Airport Investment Intelligence'}
          onMenuClick={() => setSidebarOpen(true)}
          methodologyOpen={methodologyOpen}
          onToggleMethodology={() => setMethodologyOpen(o => !o)}
        />

        {methodologyOpen && <MethodologyPanel />}

        {/* Messages or welcome screen */}
        {hasMessages ? (
          <MessageList messages={activeConversation!.messages} />
        ) : (
          <WelcomeScreen onPrompt={sendMessage} />
        )}

        {/* Composer — always visible */}
        <ChatComposer onSend={sendMessage} />
      </main>
    </div>
  );
}
