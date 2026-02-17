import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import { Upload, AlertCircle, ThumbsUp, ThumbsDown, Globe, Server } from 'lucide-react';

const DevDashboard = () => {
    const [activeTab, setActiveTab] = useState('knowledge');
    const [file, setFile] = useState(null);
    const [uploadStatus, setUploadStatus] = useState('');
    const [unfoundMessages, setUnfoundMessages] = useState([]);
    const [feedbackMessages, setFeedbackMessages] = useState([]);
    const [historyMessages, setHistoryMessages] = useState([]);
    const [selectedSession, setSelectedSession] = useState(null);
    const [sessionMessages, setSessionMessages] = useState([]);

    // Knowledge Ingestion State
    const [ingestTab, setIngestTab] = useState('docs');
    const [isUploading, setIsUploading] = useState(false);
    const [webUrl, setWebUrl] = useState('');
    const [apiUrl, setApiUrl] = useState('');
    const [apiMethod, setApiMethod] = useState('GET');
    const [apiHeaders, setApiHeaders] = useState('');
    const [apiBody, setApiBody] = useState('');

    const handleWebIngest = async (e) => {
        e.preventDefault();
        setIsUploading(true);
        setUploadStatus('Starting web crawl...');
        try {
            const token = localStorage.getItem('token');
            await axios.post('/api/admin/ingest-web', { url: webUrl }, {
                headers: { Authorization: `Bearer ${token}` }
            });
            setUploadStatus('Web ingestion started successfully!');
            setWebUrl('');
        } catch (err) {
            console.error(err);
            setUploadStatus('Web ingestion failed.');
        } finally {
            setIsUploading(false);
        }
    };

    const handleApiIngest = async (e) => {
        e.preventDefault();
        setIsUploading(true);
        setUploadStatus('Starting API ingestion...');
        try {
            const token = localStorage.getItem('token');
            const headers = apiHeaders ? JSON.parse(apiHeaders) : {};
            const body = apiBody ? JSON.parse(apiBody) : {};

            await axios.post('/api/admin/ingest-api', {
                url: apiUrl,
                method: apiMethod,
                headers,
                body
            }, {
                headers: { Authorization: `Bearer ${token}` }
            });
            setUploadStatus('API ingestion started successfully!');
            setApiUrl('');
            setApiHeaders('');
            setApiBody('');
        } catch (err) {
            console.error(err);
            setUploadStatus('API ingestion failed. Check JSON format.');
        } finally {
            setIsUploading(false);
        }
    };

    useEffect(() => {
        if (activeTab === 'review') fetchUnfound();
        if (activeTab === 'feedback') fetchFeedback();
        if (activeTab === 'history') fetchHistory();
    }, [activeTab]);

    const fetchUnfound = async () => {
        try {
            const token = localStorage.getItem('token');
            const res = await axios.get('/api/admin/unfound', {
                headers: { Authorization: `Bearer ${token}` }
            });
            setUnfoundMessages(Array.isArray(res.data) ? res.data : []);
        } catch (err) {
            console.error(err);
            setUnfoundMessages([]);
        }
    };

    const fetchFeedback = async () => {
        try {
            const token = localStorage.getItem('token');
            const res = await axios.get('/api/admin/feedback', {
                headers: { Authorization: `Bearer ${token}` }
            });
            setFeedbackMessages(Array.isArray(res.data) ? res.data : []);
        } catch (err) {
            console.error(err);
            setFeedbackMessages([]);
        }
    };

    const fetchHistory = async () => {
        try {
            const token = localStorage.getItem('token');
            const res = await axios.get('/api/admin/sessions', {
                headers: { Authorization: `Bearer ${token}` }
            });
            setHistoryMessages(Array.isArray(res.data) ? res.data : []);
            setSelectedSession(null);
        } catch (err) {
            console.error(err);
            setHistoryMessages([]);
        }
    };

    const fetchSessionMessages = async (sessionId) => {
        try {
            const token = localStorage.getItem('token');
            const res = await axios.get(`/api/admin/sessions/${sessionId}/messages`, {
                headers: { Authorization: `Bearer ${token}` }
            });
            setSessionMessages(Array.isArray(res.data) ? res.data : []);
            const session = historyMessages.find(s => s.id === sessionId);
            setSelectedSession(session);
        } catch (err) {
            console.error(err);
            setSessionMessages([]);
        }
    };

    const handleUpload = async (e) => {
        e.preventDefault();
        if (!file) return;
        setUploadStatus('Uploading...');
        const formData = new FormData();
        formData.append('file', file);

        try {
            const token = localStorage.getItem('token');
            await axios.post('/api/admin/knowledge', formData, {
                headers: {
                    Authorization: `Bearer ${token}`,
                    'Content-Type': 'multipart/form-data'
                }
            });
            setUploadStatus('Upload successful!');
            setFile(null);
        } catch (err) {
            setUploadStatus('Upload failed.');
        }
    };

    const tabBtnStyle = (isActive) => ({
        backgroundColor: isActive ? 'var(--bg-tertiary)' : 'transparent',
        color: isActive ? 'var(--text-primary)' : 'var(--text-secondary)',
    });

    return (
        <div
            className="flex-1 h-screen overflow-y-auto p-8 transition-colors duration-300"
            style={{ backgroundColor: 'var(--bg-primary)', color: 'var(--text-primary)' }}
        >
            <h1 className="text-3xl font-bold mb-8">Developer Dashboard</h1>

            <div className="flex gap-4 mb-8 border-b pb-4" style={{ borderColor: 'var(--border-secondary)' }}>
                {['knowledge', 'review', 'feedback', 'history'].map(tab => (
                    <button
                        key={tab}
                        onClick={() => setActiveTab(tab)}
                        className="px-4 py-2 rounded-lg transition-colors capitalize"
                        style={tabBtnStyle(activeTab === tab)}
                        onMouseEnter={e => { if (activeTab !== tab) e.currentTarget.style.backgroundColor = 'var(--bg-hover)'; }}
                        onMouseLeave={e => { if (activeTab !== tab) e.currentTarget.style.backgroundColor = 'transparent'; }}
                    >
                        {tab === 'knowledge' ? 'Knowledge Base' : tab === 'review' ? 'Review Queue' : tab.charAt(0).toUpperCase() + tab.slice(1)}
                    </button>
                ))}
            </div>

            {activeTab === 'knowledge' && (
                <div className="max-w-xl">
                    <h2 className="text-xl font-semibold mb-4">Knowledge Base Ingestion</h2>

                    {/* Ingestion Type Tabs */}
                    <div className="flex gap-2 mb-6 p-1 rounded-lg border w-fit" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                        {['docs', 'web', 'api'].map(type => (
                            <button
                                key={type}
                                onClick={() => setIngestTab(type)}
                                className="px-4 py-1.5 rounded-md text-sm font-medium transition-all"
                                style={{
                                    backgroundColor: ingestTab === type ? 'var(--bg-tertiary)' : 'transparent',
                                    color: ingestTab === type ? 'var(--text-primary)' : 'var(--text-secondary)',
                                    boxShadow: ingestTab === type ? '0 1px 2px rgba(0,0,0,0.1)' : 'none'
                                }}
                            >
                                {type === 'docs' ? 'Documents' : type === 'web' ? 'Website' : 'API Endpoint'}
                            </button>
                        ))}
                    </div>

                    <div className="p-6 rounded-xl border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>

                        {/* 1. DOCUMENT UPLOAD */}
                        {ingestTab === 'docs' && (
                            <form onSubmit={handleUpload} className="space-y-4">
                                <div className="border-2 border-dashed rounded-lg p-8 text-center transition-colors hover:bg-[var(--bg-hover)]" style={{ borderColor: 'var(--border-secondary)' }}>
                                    <input
                                        type="file"
                                        onChange={(e) => setFile(e.target.files[0])}
                                        className="hidden"
                                        id="doc-upload"
                                        accept=".pdf,.txt,.md"
                                    />
                                    <label htmlFor="doc-upload" className="cursor-pointer flex flex-col items-center gap-2">
                                        <Upload size={32} style={{ color: 'var(--text-muted)' }} />
                                        <span style={{ color: 'var(--text-secondary)' }}>{file ? file.name : "Click to upload PDF/Text"}</span>
                                    </label>
                                </div>
                                <button
                                    type="submit"
                                    disabled={!file || isUploading}
                                    className="w-full py-2 rounded-lg text-white disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
                                    style={{ backgroundColor: 'var(--accent)' }}
                                >
                                    {isUploading ? 'Uploading...' : 'Upload Document'}
                                </button>
                            </form>
                        )}

                        {/* 2. WEBSITE CRAWL */}
                        {ingestTab === 'web' && (
                            <form onSubmit={handleWebIngest} className="space-y-4">
                                <div>
                                    <label className="block text-xs font-semibold uppercase mb-1" style={{ color: 'var(--text-secondary)' }}>Website URL</label>
                                    <input
                                        type="url"
                                        placeholder="https://example.com/docs"
                                        value={webUrl}
                                        onChange={(e) => setWebUrl(e.target.value)}
                                        className="w-full px-3 py-2 rounded-lg border bg-transparent focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
                                        style={{ borderColor: 'var(--border-input)', color: 'var(--text-primary)' }}
                                        required
                                    />
                                </div>
                                <button
                                    type="submit"
                                    disabled={!webUrl || isUploading}
                                    className="w-full py-2 rounded-lg text-white disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
                                    style={{ backgroundColor: 'var(--accent)' }}
                                >
                                    {isUploading ? 'Crawling...' : 'Ingest Website'} <Globe size={16} />
                                </button>
                            </form>
                        )}

                        {/* 3. API INGESTION */}
                        {ingestTab === 'api' && (
                            <form onSubmit={handleApiIngest} className="space-y-4">
                                <div className="flex gap-2">
                                    <div className="w-1/4">
                                        <label className="block text-xs font-semibold uppercase mb-1" style={{ color: 'var(--text-secondary)' }}>Method</label>
                                        <select
                                            value={apiMethod}
                                            onChange={(e) => setApiMethod(e.target.value)}
                                            className="w-full px-3 py-2 rounded-lg border bg-transparent focus:outline-none"
                                            style={{ borderColor: 'var(--border-input)', color: 'var(--text-primary)' }}
                                        >
                                            <option value="GET">GET</option>
                                            <option value="POST">POST</option>
                                        </select>
                                    </div>
                                    <div className="flex-1">
                                        <label className="block text-xs font-semibold uppercase mb-1" style={{ color: 'var(--text-secondary)' }}>API Endpoint</label>
                                        <input
                                            type="url"
                                            placeholder="https://api.example.com/v1/data"
                                            value={apiUrl}
                                            onChange={(e) => setApiUrl(e.target.value)}
                                            className="w-full px-3 py-2 rounded-lg border bg-transparent focus:outline-none focus:ring-1 focus:ring-[var(--accent)]"
                                            style={{ borderColor: 'var(--border-input)', color: 'var(--text-primary)' }}
                                            required
                                        />
                                    </div>
                                </div>

                                <div>
                                    <label className="block text-xs font-semibold uppercase mb-1" style={{ color: 'var(--text-secondary)' }}>Headers (JSON)</label>
                                    <textarea
                                        placeholder='{"Authorization": "Bearer token"}'
                                        value={apiHeaders}
                                        onChange={(e) => setApiHeaders(e.target.value)}
                                        className="w-full px-3 py-2 rounded-lg border bg-transparent focus:outline-none focus:ring-1 focus:ring-[var(--accent)] text-sm font-mono h-20"
                                        style={{ borderColor: 'var(--border-input)', color: 'var(--text-primary)' }}
                                    />
                                </div>

                                <div>
                                    <label className="block text-xs font-semibold uppercase mb-1" style={{ color: 'var(--text-secondary)' }}>Body (JSON - Optional)</label>
                                    <textarea
                                        placeholder='{"query": "data"}'
                                        value={apiBody}
                                        onChange={(e) => setApiBody(e.target.value)}
                                        className="w-full px-3 py-2 rounded-lg border bg-transparent focus:outline-none focus:ring-1 focus:ring-[var(--accent)] text-sm font-mono h-20"
                                        style={{ borderColor: 'var(--border-input)', color: 'var(--text-primary)' }}
                                    />
                                </div>

                                <button
                                    type="submit"
                                    disabled={!apiUrl || isUploading}
                                    className="w-full py-2 rounded-lg text-white disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
                                    style={{ backgroundColor: 'var(--accent)' }}
                                >
                                    {isUploading ? 'Fetching...' : 'Ingest API Data'} <Server size={16} />
                                </button>
                            </form>
                        )}

                        {uploadStatus && (
                            <div className={`mt-4 p-3 rounded-lg text-sm text-center border ${uploadStatus.includes('failed') ? 'bg-red-500/10 border-red-500/20 text-red-400' : 'bg-green-500/10 border-green-500/20 text-green-400'}`}>
                                {uploadStatus}
                            </div>
                        )}
                    </div>
                </div>
            )}

            {activeTab === 'review' && (
                <div className="space-y-4">
                    <h2 className="text-xl font-semibold mb-4">Unfound Queries</h2>
                    {unfoundMessages.length === 0 ? (
                        <p style={{ color: 'var(--text-muted)' }}>No unfound queries.</p>
                    ) : (
                        unfoundMessages.map((msg) => (
                            <div key={msg.id} className="p-4 rounded-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                                <div className="flex items-start gap-3">
                                    <AlertCircle className="text-yellow-500 shrink-0 mt-1" size={20} />
                                    <div>
                                        {msg.userQuery && (
                                            <p className="font-semibold mb-1" style={{ color: 'var(--text-primary)' }}>User asked: "{msg.userQuery}"</p>
                                        )}
                                        <p className="mb-2" style={{ color: 'var(--text-secondary)' }}>Response: {msg.content}</p>
                                        {msg.missingInfo && (
                                            <div className="bg-yellow-900/30 border border-yellow-700/50 p-3 rounded-lg mb-2">
                                                <p className="text-sm text-yellow-200 font-semibold">Missing Knowledge:</p>
                                                <p className="text-sm text-yellow-100">{msg.missingInfo}</p>
                                            </div>
                                        )}
                                        <p className="text-xs" style={{ color: 'var(--text-faint)' }}>Session ID: {msg.session?.id} | Time: {msg.timestamp}</p>
                                    </div>
                                </div>
                            </div>
                        ))
                    )}
                </div>
            )}

            {activeTab === 'feedback' && (
                <div className="space-y-4">
                    <h2 className="text-xl font-semibold mb-4">User Feedback</h2>

                    {/* Rating Meter */}
                    <div className="p-6 rounded-lg mb-6 flex items-center justify-between border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                        <div>
                            <p className="text-sm mb-1" style={{ color: 'var(--text-muted)' }}>Overall System Rating</p>
                            <div className="flex items-baseline gap-2">
                                <span className="text-4xl font-bold" style={{ color: 'var(--text-primary)' }}>
                                    {feedbackMessages.length > 0
                                        ? Math.round((feedbackMessages.filter(m => m.feedback?.rating === 'LIKE').length / feedbackMessages.length) * 100)
                                        : 0}%
                                </span>
                                <span className="text-sm" style={{ color: 'var(--text-faint)' }}>Positive Feedback</span>
                            </div>
                        </div>
                        <div className="flex gap-8">
                            <div className="text-center">
                                <p className="text-2xl font-bold text-green-400">{feedbackMessages.filter(m => m.feedback?.rating === 'LIKE').length}</p>
                                <p className="text-xs" style={{ color: 'var(--text-faint)' }}>Likes</p>
                            </div>
                            <div className="text-center">
                                <p className="text-2xl font-bold text-red-400">{feedbackMessages.filter(m => m.feedback?.rating === 'DISLIKE').length}</p>
                                <p className="text-xs" style={{ color: 'var(--text-faint)' }}>Dislikes</p>
                            </div>
                        </div>
                    </div>

                    {feedbackMessages.map((msg) => (
                        <div key={msg.id} className="p-4 rounded-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                            <div className="flex justify-between items-start mb-2">
                                <div className="flex items-center gap-2">
                                    {msg.feedback?.rating === 'LIKE' ? (
                                        <span className="bg-green-500/20 text-green-400 px-2 py-1 rounded text-xs font-bold flex items-center gap-1">
                                            <ThumbsUp size={12} /> LIKE
                                        </span>
                                    ) : (
                                        <span className="bg-red-500/20 text-red-400 px-2 py-1 rounded text-xs font-bold flex items-center gap-1">
                                            <ThumbsDown size={12} /> DISLIKE
                                        </span>
                                    )}
                                    <span className="text-xs" style={{ color: 'var(--text-faint)' }}>{new Date(msg.timestamp).toLocaleString()}</span>
                                </div>
                                <span className="text-xs" style={{ color: 'var(--text-muted)' }}>User: {msg.session?.user?.username}</span>
                            </div>

                            {msg.feedback?.comment && (
                                <div className="p-3 rounded border mb-3 transition-colors" style={{ backgroundColor: 'var(--bg-primary)', borderColor: 'var(--border-secondary)' }}>
                                    <p className="text-sm italic" style={{ color: 'var(--text-secondary)' }}>"{msg.feedback.comment}"</p>
                                </div>
                            )}

                            <div className="pl-4 border-l-2" style={{ borderColor: 'var(--border-secondary)' }}>
                                <p className="text-xs mb-1" style={{ color: 'var(--text-faint)' }}>On Response:</p>
                                <p className="text-sm line-clamp-2" style={{ color: 'var(--text-muted)' }}>{msg.content}</p>
                            </div>
                        </div>
                    ))}
                </div>
            )}

            {activeTab === 'history' && (
                <div className="space-y-4">
                    {!selectedSession ? (
                        <>
                            <h2 className="text-xl font-semibold mb-4">Global Chat History (Sessions)</h2>

                            {/* Stats Section */}
                            <div className="grid grid-cols-2 gap-4 mb-6">
                                <div className="p-4 rounded-lg border border-green-500/30 transition-colors" style={{ backgroundColor: 'var(--bg-card)' }}>
                                    <p className="text-sm" style={{ color: 'var(--text-muted)' }}>Successful Chats</p>
                                    <p className="text-2xl font-bold text-green-400">
                                        {historyMessages?.length > 0
                                            ? Math.round((historyMessages.filter(s => (!s.unfoundQueries || s.unfoundQueries.length === 0)).length / historyMessages.length) * 100)
                                            : 0}%
                                    </p>
                                    <p className="text-xs" style={{ color: 'var(--text-faint)' }}>{historyMessages?.filter(s => (!s.unfoundQueries || s.unfoundQueries.length === 0)).length || 0} sessions</p>
                                </div>
                                <div className="p-4 rounded-lg border border-orange-500/30 transition-colors" style={{ backgroundColor: 'var(--bg-card)' }}>
                                    <p className="text-sm" style={{ color: 'var(--text-muted)' }}>Unsuccessful Chats</p>
                                    <p className="text-2xl font-bold text-orange-400">
                                        {historyMessages?.length > 0
                                            ? Math.round((historyMessages.filter(s => s.unfoundQueries?.length > 0).length / historyMessages.length) * 100)
                                            : 0}%
                                    </p>
                                    <p className="text-xs" style={{ color: 'var(--text-faint)' }}>{historyMessages?.filter(s => s.unfoundQueries?.length > 0).length || 0} sessions</p>
                                </div>
                            </div>

                            {historyMessages.map((session) => (
                                <div
                                    key={session.id}
                                    className={`p-4 rounded-lg cursor-pointer transition-all border ${session.unfoundQueries?.length > 0
                                        ? 'bg-orange-900/10 border-orange-500/30 hover:bg-orange-900/20'
                                        : 'bg-green-900/10 border-green-500/30 hover:bg-green-900/20'
                                        }`}
                                    onClick={() => fetchSessionMessages(session.id)}
                                >
                                    <div className="flex justify-between items-start mb-2">
                                        <div className="flex items-center gap-2">
                                            <div className={`w-2 h-2 rounded-full ${session.unfoundQueries?.length > 0 ? 'bg-orange-500' : 'bg-green-500'}`}></div>
                                            <span className="font-bold text-lg" style={{ color: 'var(--text-primary)' }}>{session.title || 'New Chat'}</span>
                                        </div>
                                        <span className="text-xs" style={{ color: 'var(--text-faint)' }}>{new Date(session.updatedAt).toLocaleString()}</span>
                                    </div>
                                    <p className="text-sm pl-4" style={{ color: 'var(--text-muted)' }}>User: {session.user?.username} | Team: {session.user?.teamName}</p>
                                    <p className="text-xs mt-1 pl-4" style={{ color: 'var(--text-faint)' }}>Session ID: {session.id}</p>
                                </div>
                            ))}
                        </>
                    ) : (
                        <div className="h-full flex flex-col">
                            <button
                                onClick={() => setSelectedSession(null)}
                                className="mb-4 text-sm flex items-center gap-2 hover:opacity-70"
                                style={{ color: 'var(--text-muted)' }}
                            >
                                &larr; Back to Sessions
                            </button>
                            <h2 className="text-xl font-semibold mb-4">Session: {selectedSession.title}</h2>
                            <div className="flex-1 overflow-y-auto space-y-4 pr-2">
                                {sessionMessages.map((msg) => (
                                    <div
                                        key={msg.id}
                                        className="p-4 rounded-lg transition-colors"
                                        style={{
                                            backgroundColor: msg.role === 'user' ? 'var(--msg-user-bg)' : 'var(--msg-bot-bg)',
                                        }}
                                    >
                                        <div className="flex justify-between items-start mb-2">
                                            <span className={`text-xs font-bold px-2 py-1 rounded text-white ${msg.role === 'user' ? 'bg-blue-600' : 'bg-green-600'}`}>
                                                {msg.role.toUpperCase()}
                                            </span>
                                            <span className="text-xs" style={{ color: 'var(--text-faint)' }}>{new Date(msg.timestamp).toLocaleString()}</span>
                                        </div>
                                        <div className="prose max-w-none" style={{ color: 'var(--text-secondary)' }}>
                                            {msg.role === 'assistant' ? (
                                                <ReactMarkdown>{msg.content}</ReactMarkdown>
                                            ) : (
                                                <p>{msg.content}</p>
                                            )}
                                        </div>
                                    </div>
                                ))}
                            </div>
                        </div>
                    )}
                </div>
            )}
        </div>
    );
};

export default DevDashboard;
