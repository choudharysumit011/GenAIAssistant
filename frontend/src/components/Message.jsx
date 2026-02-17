import React from 'react';
import ReactMarkdown from 'react-markdown';
import { ThumbsUp, ThumbsDown, Copy, Check } from 'lucide-react';

const Message = ({ id, role, content, sources, onFeedback }) => {
    const isBot = role === 'assistant';
    const [feedbackMode, setFeedbackMode] = React.useState(null);
    const [comment, setComment] = React.useState('');
    const [copied, setCopied] = React.useState(false);

    const handleCopy = () => {
        navigator.clipboard.writeText(content);
        setCopied(true);
        setTimeout(() => setCopied(false), 2000);
    };

    const handleFeedbackClick = (type) => {
        setFeedbackMode(type);
    };

    const handleSubmitFeedback = () => {
        onFeedback(id, feedbackMode, comment);
        setFeedbackMode(null);
        setComment('');
    };

    return (
        <div className="w-full py-6 transition-colors duration-200">
            <div className="max-w-3xl mx-auto flex gap-4 px-4">
                {/* Avatar */}
                <div className="shrink-0 pt-0.5">
                    {isBot ? (
                        <div
                            className="w-7 h-7 rounded-full flex items-center justify-center text-[10px] font-bold text-white"
                            style={{ background: 'linear-gradient(135deg, #10b981, #059669)' }}
                        >
                            SC
                        </div>
                    ) : (
                        <div
                            className="w-7 h-7 rounded-full flex items-center justify-center text-[10px] font-bold text-white"
                            style={{ background: 'linear-gradient(135deg, #6366f1, #4f46e5)' }}
                        >
                            U
                        </div>
                    )}
                </div>

                {/* Content */}
                <div className="flex-1 min-w-0">
                    {/* Name */}
                    <p className="text-sm font-semibold mb-1.5" style={{ color: 'var(--text-primary)' }}>
                        {isBot ? 'Onboard AI' : 'You'}
                    </p>

                    {/* Body */}
                    <div className="prose prose-sm max-w-none" style={{ color: 'var(--text-primary)', lineHeight: '1.7' }}>
                        {isBot ? (
                            <ReactMarkdown>{content}</ReactMarkdown>
                        ) : (
                            <p className="whitespace-pre-wrap">{content}</p>
                        )}
                    </div>

                    {/* Bot Actions */}
                    {isBot && (
                        <div className="flex flex-col gap-2 mt-3">
                            <div className="flex items-center gap-1.5">
                                <button
                                    onClick={handleCopy}
                                    className="p-1 rounded-md transition-colors"
                                    style={{ color: 'var(--text-muted)' }}
                                    onMouseEnter={e => e.currentTarget.style.color = 'var(--text-primary)'}
                                    onMouseLeave={e => e.currentTarget.style.color = 'var(--text-muted)'}
                                    title="Copy"
                                >
                                    {copied ? <Check size={15} /> : <Copy size={15} />}
                                </button>
                                <button
                                    onClick={() => handleFeedbackClick('LIKE')}
                                    className="p-1 rounded-md transition-colors"
                                    style={{ color: feedbackMode === 'LIKE' ? 'var(--accent)' : 'var(--text-muted)' }}
                                    onMouseEnter={e => { if (feedbackMode !== 'LIKE') e.currentTarget.style.color = 'var(--text-primary)'; }}
                                    onMouseLeave={e => { if (feedbackMode !== 'LIKE') e.currentTarget.style.color = 'var(--text-muted)'; }}
                                    title="Good response"
                                >
                                    <ThumbsUp size={15} />
                                </button>
                                <button
                                    onClick={() => handleFeedbackClick('DISLIKE')}
                                    className="p-1 rounded-md transition-colors"
                                    style={{ color: feedbackMode === 'DISLIKE' ? '#ef4444' : 'var(--text-muted)' }}
                                    onMouseEnter={e => { if (feedbackMode !== 'DISLIKE') e.currentTarget.style.color = 'var(--text-primary)'; }}
                                    onMouseLeave={e => { if (feedbackMode !== 'DISLIKE') e.currentTarget.style.color = 'var(--text-muted)'; }}
                                    title="Bad response"
                                >
                                    <ThumbsDown size={15} />
                                </button>
                            </div>

                            {feedbackMode && (
                                <div
                                    className="mt-1 p-3 rounded-xl border"
                                    style={{
                                        backgroundColor: 'var(--bg-secondary)',
                                        borderColor: 'var(--border-secondary)',
                                    }}
                                >
                                    <p className="text-xs font-medium mb-2" style={{ color: 'var(--text-secondary)' }}>
                                        Tell us more (optional):
                                    </p>
                                    <textarea
                                        value={comment}
                                        onChange={(e) => setComment(e.target.value)}
                                        className="w-full text-sm p-2.5 rounded-lg border outline-none resize-none"
                                        style={{
                                            backgroundColor: 'var(--bg-primary)',
                                            color: 'var(--text-primary)',
                                            borderColor: 'var(--border-secondary)',
                                        }}
                                        rows="2"
                                        placeholder="What was helpful or what went wrong?"
                                    />
                                    <div className="flex justify-end gap-2 mt-2">
                                        <button
                                            onClick={() => setFeedbackMode(null)}
                                            className="text-xs px-3 py-1.5 rounded-lg transition-colors"
                                            style={{ color: 'var(--text-muted)' }}
                                            onMouseEnter={e => e.currentTarget.style.backgroundColor = 'var(--bg-hover)'}
                                            onMouseLeave={e => e.currentTarget.style.backgroundColor = 'transparent'}
                                        >
                                            Cancel
                                        </button>
                                        <button
                                            onClick={handleSubmitFeedback}
                                            className="text-xs text-white px-3 py-1.5 rounded-lg transition-colors font-medium"
                                            style={{ backgroundColor: 'var(--accent)' }}
                                        >
                                            Submit
                                        </button>
                                    </div>
                                </div>
                            )}
                        </div>
                    )}
                </div>
            </div>
        </div>
    );
};

export default Message;
