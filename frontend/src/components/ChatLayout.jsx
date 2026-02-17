import React from 'react';
import { Navigate } from 'react-router-dom';
import Sidebar from './Sidebar';
import ChatArea from './ChatArea';

const ChatLayout = ({ children }) => {
    const [selectedSessionId, setSelectedSessionId] = React.useState(localStorage.getItem('chatSessionId'));
    const [refreshSidebar, setRefreshSidebar] = React.useState(0);
    const token = localStorage.getItem('token');

    if (!token) {
        return <Navigate to="/login" />;
    }

    const handleNewChat = () => {
        setSelectedSessionId(null);
        localStorage.removeItem('chatSessionId');
    };

    const handleSessionCreated = (newSessionId) => {
        setSelectedSessionId(newSessionId);
        localStorage.setItem('chatSessionId', newSessionId);
        setRefreshSidebar(prev => prev + 1);
    };

    return (
        <div className="flex h-screen" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <Sidebar
                onNewChat={handleNewChat}
                onSelectSession={setSelectedSessionId}
                selectedSessionId={selectedSessionId}
                refreshTrigger={refreshSidebar}
            />
            {children ? (
                <div className="flex-1 overflow-y-auto" style={{ backgroundColor: 'var(--bg-primary)' }}>
                    {children}
                </div>
            ) : (
                <ChatArea
                    sessionId={selectedSessionId}
                    setSessionId={setSelectedSessionId}
                    onSessionCreated={handleSessionCreated}
                />
            )}
        </div>
    );
};

export default ChatLayout;
