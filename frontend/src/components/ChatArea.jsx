import React, { useState, useRef, useEffect } from 'react';
import { Paperclip, Loader2, X, ArrowUp } from 'lucide-react';
import Message from './Message';
import axios from 'axios';

const SUGGESTIONS = [
    "What's the onboarding process?",
    "Tell me about company policies",
    "How do I set up my workspace?",
    "Who should I contact for IT help?",
];

const ChatArea = ({ sessionId, setSessionId, onSessionCreated }) => {
    const [input, setInput] = useState('');
    const [messages, setMessages] = useState([]);
    const [isLoading, setIsLoading] = useState(false);
    const [attachments, setAttachments] = useState([]);
    const messagesEndRef = useRef(null);
    const fileInputRef = useRef(null);
    const textareaRef = useRef(null);

    const isEmpty = messages.length === 0;

    const scrollToBottom = () => {
        messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
    };

    useEffect(() => { scrollToBottom(); }, [messages]);

    useEffect(() => {
        if (sessionId) {
            fetchMessages(sessionId);
        } else {
            setMessages([]);
        }
    }, [sessionId]);

    const fetchMessages = async (id) => {
        try {
            const token = localStorage.getItem('token');
            const response = await axios.get(`/api/chat/sessions/${id}/messages`, {
                headers: { Authorization: `Bearer ${token}` }
            });
            setMessages(response.data.map(msg => ({
                id: msg.id, role: msg.role, content: msg.content, sources: []
            })));
        } catch (error) {
            console.error("Error fetching history:", error);
            if (error.response?.status === 404) onSessionCreated(null);
        }
    };

    const handleFileSelect = async (e) => {
        const files = Array.from(e.target.files);
        const newAttachments = [];
        for (const file of files) {
            const reader = new FileReader();
            reader.readAsDataURL(file);
            reader.onload = () => {
                newAttachments.push({ filename: file.name, content: reader.result.split(',')[1], type: file.type });
                if (newAttachments.length === files.length) setAttachments(prev => [...prev, ...newAttachments]);
            };
        }
    };

    const removeAttachment = (idx) => setAttachments(prev => prev.filter((_, i) => i !== idx));

    const handleSend = async (overrideText) => {
        const text = overrideText || input;
        if (!text.trim() && attachments.length === 0) return;

        setMessages(prev => [...prev, { role: 'user', content: text }]);
        setInput('');
        setIsLoading(true);

        try {
            const token = localStorage.getItem('token');
            const response = await axios.post('/api/chat', {
                message: text, sessionId, attachments
            }, { headers: { Authorization: `Bearer ${token}` } });

            const data = response.data;
            if (data.sessionId && data.sessionId !== sessionId) onSessionCreated(data.sessionId);

            setMessages(prev => [...prev, {
                id: data.messageId, role: 'assistant', content: data.answer, sources: data.citations || []
            }]);
            setAttachments([]);
        } catch (error) {
            console.error("Error sending message:", error);
        } finally {
            setIsLoading(false);
        }
    };

    const handleFeedback = async (messageId, rating, comment) => {
        try {
            const token = localStorage.getItem('token');
            await axios.post(`/api/chat/messages/${messageId}/feedback`,
                { rating, comment }, { headers: { Authorization: `Bearer ${token}` } });
        } catch (error) {
            console.error('Error submitting feedback:', error);
        }
    };

    const handleKeyDown = (e) => {
        if (e.key === 'Enter' && !e.shiftKey) { e.preventDefault(); handleSend(); }
    };

    useEffect(() => {
        if (textareaRef.current) {
            textareaRef.current.style.height = 'auto';
            textareaRef.current.style.height = Math.min(textareaRef.current.scrollHeight, 200) + 'px';
        }
    }, [input]);

    /* ── Shared Input ── */
    const renderInputBox = () => (
        <div className="w-full max-w-3xl mx-auto relative px-4">
            {attachments.length > 0 && (
                <div className="flex gap-2 mb-2 overflow-x-auto">
                    {attachments.map((att, idx) => (
                        <div key={idx} className="flex items-center gap-1 px-2.5 py-1 rounded-lg text-xs"
                            style={{ backgroundColor: 'var(--bg-tertiary)', color: 'var(--text-primary)' }}>
                            <span className="truncate max-w-[100px]">{att.filename}</span>
                            <button onClick={() => removeAttachment(idx)} className="hover:text-red-400"><X size={12} /></button>
                        </div>
                    ))}
                </div>
            )}
            <div
                className="flex items-end gap-3 px-4 py-3 rounded-2xl transition-all duration-200"
                style={{
                    backgroundColor: 'var(--bg-secondary)',
                    border: '1px solid var(--border-secondary)',
                    boxShadow: 'var(--shadow-soft)',
                }}
            >
                <button
                    onClick={() => fileInputRef.current?.click()}
                    className="p-1 rounded-lg transition-colors shrink-0"
                    style={{ color: 'var(--text-muted)' }}
                    onMouseEnter={e => e.currentTarget.style.color = 'var(--text-primary)'}
                    onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}
                >
                    <Paperclip size={18} />
                </button>
                <input type="file" ref={fileInputRef} onChange={handleFileSelect} className="hidden" multiple />
                <textarea
                    ref={textareaRef}
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={handleKeyDown}
                    placeholder="Message Onboard AI..."
                    className="flex-1 bg-transparent border-0 resize-none max-h-48 overflow-y-auto outline-none text-sm leading-6"
                    style={{ color: 'var(--text-primary)' }}
                    rows={1}
                />
                <button
                    onClick={() => handleSend()}
                    disabled={(!input.trim() && attachments.length === 0) || isLoading}
                    className="w-8 h-8 rounded-full flex items-center justify-center text-white disabled:opacity-20 disabled:cursor-not-allowed transition-all shrink-0"
                    style={{ backgroundColor: input.trim() ? 'var(--text-primary)' : 'var(--text-faint)' }}
                >
                    <ArrowUp size={16} strokeWidth={2.5} />
                </button>
            </div>
            <p className="text-center text-[11px] mt-2 leading-4" style={{ color: 'var(--text-faint)' }}>
                Onboard AI can make mistakes. Consider checking important information.
            </p>
        </div>
    );

    /* ── Empty State ── */
    if (isEmpty && !isLoading) {
        return (
            <div className="flex-1 flex flex-col items-center justify-center h-screen transition-colors duration-300"
                style={{ backgroundColor: 'var(--bg-primary)' }}>

                <div className="flex flex-col items-center mb-8 animate-fade-in">
                    <div
                        className="w-10 h-10 rounded-full flex items-center justify-center text-xs font-bold text-white mb-5"
                        style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}
                    >
                        SC
                    </div>
                    <h1 className="text-[22px] font-semibold" style={{ color: 'var(--text-primary)' }}>
                        How can I help you today?
                    </h1>
                </div>

                <div className="w-full max-w-3xl mb-4">
                    {renderInputBox()}
                </div>

                <div className="flex flex-wrap justify-center gap-2 max-w-2xl px-4 animate-fade-in-delay">
                    {SUGGESTIONS.map((s, i) => (
                        <button
                            key={i}
                            onClick={() => handleSend(s)}
                            className="px-3.5 py-2 rounded-xl text-[13px] border transition-all duration-200"
                            style={{
                                borderColor: 'var(--border-secondary)',
                                color: 'var(--text-secondary)',
                                backgroundColor: 'transparent',
                            }}
                            onMouseEnter={e => {
                                e.currentTarget.style.backgroundColor = 'var(--bg-hover)';
                                e.currentTarget.style.borderColor = 'var(--text-faint)';
                            }}
                            onMouseLeave={e => {
                                e.currentTarget.style.backgroundColor = 'transparent';
                                e.currentTarget.style.borderColor = 'var(--border-secondary)';
                            }}
                        >
                            {s}
                        </button>
                    ))}
                </div>
            </div>
        );
    }

    /* ── Active Chat ── */
    return (
        <div className="flex-1 flex flex-col h-screen transition-colors duration-300" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <div className="flex-1 overflow-y-auto">
                {messages.map((msg, idx) => (
                    <div key={idx} className="animate-msg-in" style={{ animationDelay: `${idx * 0.02}s` }}>
                        <Message {...msg} onFeedback={handleFeedback} />
                    </div>
                ))}
                {isLoading && (
                    <div className="w-full py-6 animate-msg-in">
                        <div className="max-w-3xl mx-auto flex gap-4 px-4">
                            <div className="w-7 h-7 rounded-full flex items-center justify-center text-[10px] font-bold text-white shrink-0"
                                style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}>
                                SC
                            </div>
                            <div className="flex-1">
                                <p className="text-sm font-semibold mb-2" style={{ color: 'var(--text-primary)' }}>Onboard AI</p>
                                <div className="flex items-center gap-1.5">
                                    <div className="w-1.5 h-1.5 rounded-full dot-pulse" style={{ backgroundColor: 'var(--text-muted)', animationDelay: '0s' }} />
                                    <div className="w-1.5 h-1.5 rounded-full dot-pulse" style={{ backgroundColor: 'var(--text-muted)', animationDelay: '0.2s' }} />
                                    <div className="w-1.5 h-1.5 rounded-full dot-pulse" style={{ backgroundColor: 'var(--text-muted)', animationDelay: '0.4s' }} />
                                </div>
                            </div>
                        </div>
                    </div>
                )}
                <div ref={messagesEndRef} />
            </div>

            <div className="w-full pb-4 pt-2 transition-colors" style={{ backgroundColor: 'var(--bg-primary)' }}>
                {renderInputBox()}
            </div>
        </div>
    );
};

export default ChatArea;
