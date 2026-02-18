import React, { useState, useEffect } from 'react';
import axios from 'axios';
import ReactMarkdown from 'react-markdown';
import { Upload, AlertCircle, ThumbsUp, ThumbsDown, Globe, Server, CheckCircle, RefreshCw, Search, MessageSquare, Database, Activity, LogOut, Workflow } from 'lucide-react';

const DevDashboard = () => {
    const [activeTab, setActiveTab] = useState('knowledge');
    const [file, setFile] = useState(null);
    const [uploadStatus, setUploadStatus] = useState('');

    // Agent Review State
    const [reviewQueries, setReviewQueries] = useState([]);
    const [reviewLoading, setReviewLoading] = useState(false);

    // Knowledge Ingestion State
    const [ingestTab, setIngestTab] = useState('docs');
    const [isUploading, setIsUploading] = useState(false);
    const [webUrl, setWebUrl] = useState('');
    const [apiUrl, setApiUrl] = useState('');
    const [apiMethod, setApiMethod] = useState('GET');
    const [apiHeaders, setApiHeaders] = useState('');
    const [apiBody, setApiBody] = useState('');

    const fetchReviewQueries = async () => {
        setReviewLoading(true);
        try {
            const res = await axios.get("http://localhost:8000/agent-review");
            setReviewQueries(res.data);
        } catch (err) {
            console.error("Failed to fetch agent review:", err);
        } finally {
            setReviewLoading(false);
        }
    };

    // Poll for review queries when tab is active
    useEffect(() => {
        if (activeTab === 'review') {
            fetchReviewQueries();
            const interval = setInterval(fetchReviewQueries, 30000); // 30s poll
            return () => clearInterval(interval);
        }
    }, [activeTab]);

    const handleWebIngest = async (e) => {
        e.preventDefault();
        setIsUploading(true);
        setUploadStatus('Starting web crawl...');
        try {
            await axios.post('http://localhost:8000/ingest_web', { url: webUrl });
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
            const headers = apiHeaders ? JSON.parse(apiHeaders) : {};
            const body = apiBody ? JSON.parse(apiBody) : {};

            await axios.post('http://localhost:8000/ingest_api', {
                url: apiUrl,
                method: apiMethod,
                headers,
                body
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

    const handleUpload = async (e) => {
        e.preventDefault();
        if (!file) return;
        setUploadStatus('Uploading...');
        const formData = new FormData();
        formData.append('file', file);

        try {
            await axios.post('http://localhost:8000/ingest_knowledge', formData, {
                headers: {
                    'Content-Type': 'multipart/form-data'
                }
            });
            setUploadStatus('Upload successful!');
            setFile(null);
        } catch (err) {
            setUploadStatus('Upload failed.');
        }
    };

    return (
        <div className="min-h-screen bg-gray-900 text-white font-sans selection:bg-blue-500/30">
            {/* Navigation */}
            <nav className="border-b border-gray-800 bg-gray-900/50 backdrop-blur-xl sticky top-0 z-50">
                <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
                    <div className="flex items-center justify-between h-16">
                        <div className="flex items-center gap-3">
                            <div className="w-8 h-8 bg-gradient-to-br from-blue-500 to-purple-600 rounded-lg flex items-center justify-center">
                                <Workflow className="w-5 h-5 text-white" />
                            </div>
                            <span className="text-xl font-bold bg-clip-text text-transparent bg-gradient-to-r from-white to-gray-400">
                                DevConsole
                            </span>
                        </div>

                        <div className="flex items-center gap-4">
                            <div className="flex bg-gray-800 rounded-lg p-1">
                                {[
                                    { id: 'knowledge', icon: Database, label: 'Knowledge' },
                                    { id: 'review', icon: Search, label: 'Agent Review' },
                                    { id: 'monitor', icon: Activity, label: 'Monitor' }
                                ].map((tab) => (
                                    <button
                                        key={tab.id}
                                        onClick={() => setActiveTab(tab.id)}
                                        className={`flex items-center gap-2 px-4 py-2 rounded-md transition-all text-sm font-medium ${activeTab === tab.id
                                            ? 'bg-blue-600 text-white shadow-lg shadow-blue-500/25'
                                            : 'text-gray-400 hover:text-white hover:bg-gray-700'
                                            }`}
                                    >
                                        <tab.icon className="w-4 h-4" />
                                        {tab.label}
                                    </button>
                                ))}
                            </div>
                        </div>
                    </div>
                </div>
            </nav>

            {/* Main Content */}
            <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
                <div className="h-[calc(100vh-8rem)]">

                    {/* --- KNOWLEDGE TAB --- */}
                    {activeTab === 'knowledge' && (
                        <div className="max-w-2xl mx-auto">
                            <h2 className="text-2xl font-bold mb-6 flex items-center gap-2">
                                <Database className="text-blue-400" /> Knowledge Base Ingestion
                            </h2>

                            {/* Ingestion Type Tabs */}
                            <div className="flex gap-2 mb-6 p-1 rounded-lg border border-gray-700 bg-gray-800 w-fit">
                                {['docs', 'web', 'api'].map(type => (
                                    <button
                                        key={type}
                                        onClick={() => setIngestTab(type)}
                                        className={`px-4 py-1.5 rounded-md text-sm font-medium transition-all ${ingestTab === type
                                            ? 'bg-gray-700 text-white shadow-sm'
                                            : 'text-gray-400 hover:text-white'
                                            }`}
                                    >
                                        {type === 'docs' ? 'Documents' : type === 'web' ? 'Website' : 'API Endpoint'}
                                    </button>
                                ))}
                            </div>

                            <div className="p-6 rounded-xl border border-gray-700 bg-gray-800/50">
                                {/* 1. DOCUMENT UPLOAD */}
                                {ingestTab === 'docs' && (
                                    <form onSubmit={handleUpload} className="space-y-4">
                                        <div className="border-2 border-dashed border-gray-600 rounded-lg p-8 text-center hover:bg-gray-700/50 transition-colors">
                                            <input
                                                type="file"
                                                onChange={(e) => setFile(e.target.files[0])}
                                                className="hidden"
                                                id="doc-upload"
                                                accept=".pdf,.txt,.md,.docx"
                                            />
                                            <label htmlFor="doc-upload" className="cursor-pointer flex flex-col items-center gap-2">
                                                <Upload size={32} className="text-gray-400" />
                                                <span className="text-gray-400">{file ? file.name : "Click to upload files"}</span>
                                            </label>
                                        </div>
                                        <button
                                            type="submit"
                                            disabled={!file || isUploading}
                                            className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-50 transition-colors"
                                        >
                                            {isUploading ? 'Uploading...' : 'Upload Document'}
                                        </button>
                                    </form>
                                )}

                                {/* 2. WEBSITE CRAWL */}
                                {ingestTab === 'web' && (
                                    <form onSubmit={handleWebIngest} className="space-y-4">
                                        <div>
                                            <label className="block text-xs font-semibold uppercase text-gray-500 mb-1">Website URL</label>
                                            <input
                                                type="url"
                                                placeholder="https://example.com/docs"
                                                value={webUrl}
                                                onChange={(e) => setWebUrl(e.target.value)}
                                                className="w-full px-3 py-2 rounded-lg border border-gray-600 bg-gray-900 focus:outline-none focus:border-blue-500"
                                                required
                                            />
                                        </div>
                                        <button
                                            type="submit"
                                            disabled={!webUrl || isUploading}
                                            className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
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
                                                <label className="block text-xs font-semibold uppercase text-gray-500 mb-1">Method</label>
                                                <select
                                                    value={apiMethod}
                                                    onChange={(e) => setApiMethod(e.target.value)}
                                                    className="w-full px-3 py-2 rounded-lg border border-gray-600 bg-gray-900 focus:outline-none focus:border-blue-500"
                                                >
                                                    <option value="GET">GET</option>
                                                    <option value="POST">POST</option>
                                                </select>
                                            </div>
                                            <div className="flex-1">
                                                <label className="block text-xs font-semibold uppercase text-gray-500 mb-1">API Endpoint</label>
                                                <input
                                                    type="url"
                                                    placeholder="https://api.example.com/v1/data"
                                                    value={apiUrl}
                                                    onChange={(e) => setApiUrl(e.target.value)}
                                                    className="w-full px-3 py-2 rounded-lg border border-gray-600 bg-gray-900 focus:outline-none focus:border-blue-500"
                                                    required
                                                />
                                            </div>
                                        </div>

                                        <div>
                                            <label className="block text-xs font-semibold uppercase text-gray-500 mb-1">Headers (JSON)</label>
                                            <textarea
                                                placeholder='{"Authorization": "Bearer token"}'
                                                value={apiHeaders}
                                                onChange={(e) => setApiHeaders(e.target.value)}
                                                className="w-full px-3 py-2 rounded-lg border border-gray-600 bg-gray-900 focus:outline-none focus:border-blue-500 font-mono text-sm h-20"
                                            />
                                        </div>

                                        <div>
                                            <label className="block text-xs font-semibold uppercase text-gray-500 mb-1">Body (JSON - Optional)</label>
                                            <textarea
                                                placeholder='{"query": "data"}'
                                                value={apiBody}
                                                onChange={(e) => setApiBody(e.target.value)}
                                                className="w-full px-3 py-2 rounded-lg border border-gray-600 bg-gray-900 focus:outline-none focus:border-blue-500 font-mono text-sm h-20"
                                            />
                                        </div>

                                        <button
                                            type="submit"
                                            disabled={!apiUrl || isUploading}
                                            className="w-full py-2 rounded-lg bg-blue-600 hover:bg-blue-500 text-white disabled:opacity-50 transition-colors flex items-center justify-center gap-2"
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

                    {/* --- AGENT REVIEW TAB --- */}
                    {activeTab === 'review' && (
                        <div className="h-full flex flex-col max-w-4xl mx-auto">
                            <div className="flex justify-between items-center mb-6">
                                <h2 className="text-xl font-bold text-white flex items-center gap-2">
                                    <Search className="w-5 h-5 text-yellow-400" />
                                    Agent Review Queue
                                </h2>
                                <button
                                    onClick={fetchReviewQueries}
                                    className="p-2 hover:bg-gray-800 rounded-lg transition-colors text-gray-400 hover:text-white"
                                    title="Refresh"
                                >
                                    <RefreshCw className={`w-4 h-4 ${reviewLoading ? 'animate-spin' : ''}`} />
                                </button>
                            </div>

                            <div className="flex-1 overflow-y-auto space-y-4 pr-2">
                                {reviewQueries.length === 0 && !reviewLoading ? (
                                    <div className="text-center py-12 text-gray-500 border border-gray-800 rounded-xl bg-gray-800/30">
                                        <CheckCircle className="w-12 h-12 mx-auto mb-3 opacity-50 text-green-500" />
                                        <p>All queries resolved! Great job.</p>
                                    </div>
                                ) : (
                                    reviewQueries.map((q) => (
                                        <div
                                            key={q.id}
                                            className={`p-4 rounded-lg border transition-all ${q.status === 'resolved'
                                                ? 'bg-green-900/10 border-green-500/30'
                                                : 'bg-gray-800 border-gray-700'
                                                }`}
                                        >
                                            <div className="flex justify-between items-start mb-2">
                                                <span className={`px-2 py-1 rounded text-xs font-bold uppercase tracking-wider ${q.status === 'resolved'
                                                    ? 'bg-green-500/20 text-green-400'
                                                    : 'bg-yellow-500/20 text-yellow-400'
                                                    }`}>
                                                    {q.status}
                                                </span>
                                                <span className="text-xs text-gray-500 font-mono">
                                                    {new Date(q.created_at).toLocaleString()}
                                                </span>
                                            </div>

                                            <p className="text-lg font-medium text-gray-200 mb-2">"{q.query}"</p>

                                            <div className="flex flex-col gap-1 mb-3 text-sm text-gray-400 pl-2 border-l-2 border-gray-700">
                                                {q.user_id && (
                                                    <div className="flex items-center gap-2">
                                                        <span className="text-gray-500 text-xs uppercase font-bold">User</span>
                                                        <span className="text-gray-300">{q.user_id}</span>
                                                    </div>
                                                )}
                                                {q.bot_response && (
                                                    <div className="flex flex-col gap-1 mt-1">
                                                        <span className="text-gray-500 text-xs uppercase font-bold">Bot Answer</span>
                                                        <p className="text-gray-300 italic line-clamp-2 hover:line-clamp-none cursor-pointer transition-all bg-gray-900/50 p-2 rounded">{q.bot_response}</p>
                                                    </div>
                                                )}
                                            </div>

                                            {q.resolution_details && (
                                                <div className="mt-3 p-3 bg-green-900/20 border border-green-500/20 rounded-lg flex items-start gap-3">
                                                    <CheckCircle className="w-5 h-5 text-green-500 mt-0.5 shrink-0" />
                                                    <div>
                                                        <p className="text-sm font-semibold text-green-400">Auto-Resolved</p>
                                                        <p className="text-sm text-green-300/80">{q.resolution_details}</p>
                                                    </div>
                                                </div>
                                            )}
                                        </div>
                                    ))
                                )}
                            </div>
                        </div>
                    )}

                    {/* --- MONITOR TAB --- */}
                    {activeTab === 'monitor' && (
                        <div className="h-full bg-gray-800 rounded-xl border border-gray-700 overflow-hidden">
                            <iframe
                                src="http://localhost:3001/d/llm-overview/llm-service-overview?orgId=1&refresh=5s&kiosk"
                                width="100%"
                                height="100%"
                                frameBorder="0"
                                title="Grafana Dashboard"
                            />
                        </div>
                    )}

                </div>
            </main>
        </div>
    );
};

export default DevDashboard;
