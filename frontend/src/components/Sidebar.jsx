import React from 'react';
import { MessageSquare, SquarePen, LogOut, LayoutDashboard, User, Sun, Moon, BookOpen } from 'lucide-react';
import { useNavigate, useLocation } from 'react-router-dom';
import { useTheme } from '../context/ThemeContext';

import axios from 'axios';
import { useEffect, useState } from 'react';

const themeIcons = {
    dark: <Moon size={16} />,
    light: <Sun size={16} />,
    read: <BookOpen size={16} />,
};

const themeLabels = {
    dark: 'Dark',
    light: 'Light',
    read: 'Read',
};

const Sidebar = ({ onNewChat, onSelectSession, selectedSessionId, refreshTrigger }) => {
    const navigate = useNavigate();
    const location = useLocation();
    const { theme, setTheme, THEMES } = useTheme();
    const role = localStorage.getItem('role');
    const [sessions, setSessions] = useState([]);
    const [showThemeMenu, setShowThemeMenu] = useState(false);

    useEffect(() => {
        fetchSessions();
    }, [refreshTrigger]);

    const fetchSessions = async () => {
        try {
            const token = localStorage.getItem('token');
            const response = await axios.get('/api/chat/sessions', {
                headers: { Authorization: `Bearer ${token}` }
            });
            setSessions(response.data);
        } catch (error) {
            console.error("Error fetching sessions:", error);
        }
    };

    const handleNewChat = () => {
        onNewChat();
        if (location.pathname !== '/') {
            navigate('/');
        }
    };

    const handleSelectSession = (sessionId) => {
        onSelectSession(sessionId);
        if (location.pathname !== '/') {
            navigate('/');
        }
    };

    const handleLogout = () => {
        localStorage.removeItem('token');
        localStorage.removeItem('role');
        localStorage.removeItem('chatSessionId');
        navigate('/login');
    };

    return (
        <div
            className="w-[260px] h-screen flex flex-col transition-colors duration-300"
            style={{ backgroundColor: 'var(--bg-sidebar)' }}
        >
            {/* ── Header ── */}
            <div className="flex items-center justify-between h-14 px-3">
                <button
                    onClick={handleNewChat}
                    className="flex items-center gap-2.5 px-2 py-1.5 rounded-lg transition-colors"
                    style={{ color: 'var(--text-primary)' }}
                    onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                    onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                    <div
                        className="w-7 h-7 rounded-full flex items-center justify-center text-[10px] font-bold text-white shrink-0"
                        style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}
                    >
                        SC
                    </div>
                    <span className="text-sm font-semibold tracking-tight">Onboard AI</span>
                </button>

                <button
                    onClick={handleNewChat}
                    className="p-1.5 rounded-lg transition-colors"
                    style={{ color: 'var(--text-muted)' }}
                    onMouseEnter={e => {
                        e.currentTarget.style.backgroundColor = 'var(--bg-hover)';
                        e.currentTarget.style.color = 'var(--text-primary)';
                    }}
                    onMouseLeave={e => {
                        e.currentTarget.style.backgroundColor = 'transparent';
                        e.currentTarget.style.color = 'var(--text-muted)';
                    }}
                    title="New chat"
                >
                    <SquarePen size={17} />
                </button>
            </div>

            {/* ── Chat History ── */}
            <div className="flex-1 overflow-y-auto scrollbar-hide px-2 pt-1">
                {sessions.length > 0 && (
                    <div className="text-[11px] font-medium uppercase tracking-wider px-2 py-2" style={{ color: 'var(--text-faint)' }}>
                        Recent
                    </div>
                )}
                {sessions.map(session => (
                    <button
                        key={session.id}
                        onClick={() => handleSelectSession(session.id)}
                        className="w-full flex items-center gap-2 px-2.5 py-2 rounded-lg text-[13px] truncate transition-all duration-150 mb-0.5"
                        style={{
                            backgroundColor: selectedSessionId === session.id ? 'var(--bg-hover)' : 'transparent',
                            color: selectedSessionId === session.id ? 'var(--text-primary)' : 'var(--text-secondary)',
                        }}
                        onMouseEnter={e => {
                            if (selectedSessionId !== session.id)
                                e.currentTarget.style.backgroundColor = 'var(--bg-hover)';
                        }}
                        onMouseLeave={e => {
                            if (selectedSessionId !== session.id)
                                e.currentTarget.style.backgroundColor = 'transparent';
                        }}
                    >
                        <span className="truncate">{session.title || 'New Chat'}</span>
                    </button>
                ))}
            </div>

            {/* ── Footer ── */}
            <div className="p-2 space-y-0.5" style={{ borderTop: '1px solid var(--border-sidebar)' }}>
                {/* Theme Selector */}
                <div className="relative">
                    <button
                        onClick={() => setShowThemeMenu(!showThemeMenu)}
                        className="w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-lg text-[13px] transition-colors"
                        style={{ color: 'var(--text-secondary)' }}
                        onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                        onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                    >
                        {themeIcons[theme]}
                        <span>{themeLabels[theme]} mode</span>
                    </button>

                    {showThemeMenu && (
                        <>
                            <div className="fixed inset-0 z-10" onClick={() => setShowThemeMenu(false)} />
                            <div
                                className="absolute bottom-full left-0 w-full mb-1 rounded-xl border overflow-hidden z-20"
                                style={{
                                    backgroundColor: 'var(--bg-card)',
                                    borderColor: 'var(--border-secondary)',
                                    boxShadow: 'var(--shadow-elevated)',
                                }}
                            >
                                {Object.values(THEMES).map(t => (
                                    <button
                                        key={t}
                                        onClick={() => { setTheme(t); setShowThemeMenu(false); }}
                                        className="w-full flex items-center gap-2.5 px-3 py-2.5 text-[13px] transition-colors"
                                        style={{
                                            color: theme === t ? 'var(--accent)' : 'var(--text-secondary)',
                                            backgroundColor: theme === t ? 'var(--bg-hover)' : 'transparent',
                                        }}
                                        onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                                        onMouseLeave={e => {
                                            if (theme !== t) e.currentTarget.style.backgroundColor = 'transparent';
                                        }}
                                    >
                                        {themeIcons[t]}
                                        <span>{themeLabels[t]}</span>
                                        {theme === t && <span className="ml-auto text-xs">✓</span>}
                                    </button>
                                ))}
                            </div>
                        </>
                    )}
                </div>

                {role === 'DEV' && (
                    <button
                        onClick={() => navigate('/dashboard')}
                        className="w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-lg text-[13px] transition-colors"
                        style={{ color: 'var(--text-secondary)' }}
                        onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                        onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                    >
                        <LayoutDashboard size={16} />
                        <span>Dev Dashboard</span>
                    </button>
                )}
                <button
                    onClick={() => navigate('/profile')}
                    className="w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-lg text-[13px] transition-colors"
                    style={{ color: 'var(--text-secondary)' }}
                    onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                    onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                    <User size={16} />
                    <span>Profile</span>
                </button>
                <button
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2.5 px-2.5 py-2.5 rounded-lg text-[13px] transition-colors"
                    style={{ color: '#ef4444' }}
                    onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                    onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                >
                    <LogOut size={16} />
                    <span>Log out</span>
                </button>
            </div>
        </div>
    );
};

export default Sidebar;
