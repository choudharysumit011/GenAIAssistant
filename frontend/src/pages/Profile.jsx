import React, { useState, useEffect } from 'react';
import axios from 'axios';
import { User, Mail, Shield, Key, MessageSquare, AlertCircle, Check } from 'lucide-react';

const Profile = () => {
    const [user, setUser] = useState(null);
    const [feedback, setFeedback] = useState([]);
    const [loading, setLoading] = useState(true);
    const [error, setError] = useState('');

    const [currentPassword, setCurrentPassword] = useState('');
    const [newPassword, setNewPassword] = useState('');
    const [confirmPassword, setConfirmPassword] = useState('');
    const [passwordMessage, setPasswordMessage] = useState({ type: '', text: '' });
    const [changingPassword, setChangingPassword] = useState(false);

    useEffect(() => {
        fetchProfileData();
    }, []);

    const fetchProfileData = async () => {
        try {
            const token = localStorage.getItem('token');
            const headers = { Authorization: `Bearer ${token}` };

            const [userRes, feedbackRes] = await Promise.all([
                axios.get('/api/auth/me', { headers }),
                axios.get('/api/chat/feedback', { headers })
            ]);

            setUser(userRes.data);
            setFeedback(feedbackRes.data);
        } catch (err) {
            console.error("Error fetching profile:", err);
            setError('Failed to load profile data.');
        } finally {
            setLoading(false);
        }
    };

    const handleChangePassword = async (e) => {
        e.preventDefault();
        setPasswordMessage({ type: '', text: '' });

        if (newPassword !== confirmPassword) {
            setPasswordMessage({ type: 'error', text: 'New passwords do not match.' });
            return;
        }

        if (newPassword.length < 8) {
            setPasswordMessage({ type: 'error', text: 'Password must be at least 8 characters.' });
            return;
        }

        setChangingPassword(true);
        try {
            const token = localStorage.getItem('token');
            await axios.post('/api/auth/change-password', {
                currentPassword,
                newPassword
            }, {
                headers: { Authorization: `Bearer ${token}` }
            });

            setPasswordMessage({ type: 'success', text: 'Password changed successfully!' });
            setCurrentPassword('');
            setNewPassword('');
            setConfirmPassword('');
        } catch (err) {
            setPasswordMessage({
                type: 'error',
                text: err.response?.data?.message || 'Failed to change password.'
            });
        } finally {
            setChangingPassword(false);
        }
    };

    if (loading) return (
        <div className="flex items-center justify-center h-full" style={{ color: 'var(--text-primary)' }}>
            Loading profile...
        </div>
    );

    return (
        <div className="max-w-4xl mx-auto p-6 space-y-8">
            <h1 className="text-3xl font-bold mb-8" style={{ color: 'var(--text-primary)' }}>My Profile</h1>

            {/* User Details Card */}
            <div className="rounded-xl p-6 shadow-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                <div className="flex items-center gap-4 mb-6">
                    <div className="w-16 h-16 rounded-full flex items-center justify-center text-2xl font-bold text-white" style={{ backgroundColor: 'var(--accent)' }}>
                        {user?.name?.charAt(0) || user?.username?.charAt(0)}
                    </div>
                    <div>
                        <h2 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>{user?.name || 'User'}</h2>
                        <p style={{ color: 'var(--text-muted)' }}>{user?.teamName || 'No Team'}</p>
                    </div>
                </div>

                <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                    <div className="space-y-1">
                        <label className="text-sm flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
                            <Mail size={16} /> Email
                        </label>
                        <p className="font-medium" style={{ color: 'var(--text-primary)' }}>{user?.username}</p>
                    </div>
                    <div className="space-y-1">
                        <label className="text-sm flex items-center gap-2" style={{ color: 'var(--text-muted)' }}>
                            <Shield size={16} /> Role
                        </label>
                        <span className={`inline-block px-2 py-1 rounded text-xs font-bold ${user?.role === 'DEV' ? 'bg-purple-500/20 text-purple-400' : 'bg-blue-500/20 text-blue-400'}`}>
                            {user?.role}
                        </span>
                    </div>
                </div>
            </div>

            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
                {/* Change Password Section */}
                <div className="rounded-xl p-6 shadow-lg border h-fit transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                    <h3 className="text-xl font-bold mb-4 flex items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                        <Key size={20} /> Change Password
                    </h3>

                    {passwordMessage.text && (
                        <div className={`p-3 rounded-lg mb-4 text-sm ${passwordMessage.type === 'success' ? 'bg-green-500/10 text-green-400' : 'bg-red-500/10 text-red-400'}`}>
                            {passwordMessage.text}
                        </div>
                    )}

                    <form onSubmit={handleChangePassword} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium mb-1" style={{ color: 'var(--text-secondary)' }}>Current Password</label>
                            <input
                                type="password"
                                value={currentPassword}
                                onChange={(e) => setCurrentPassword(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 outline-none transition-colors"
                                style={{
                                    backgroundColor: 'var(--bg-primary)',
                                    color: 'var(--text-primary)',
                                    borderColor: 'var(--border-secondary)',
                                }}
                                required
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium mb-1" style={{ color: 'var(--text-secondary)' }}>New Password</label>
                            <input
                                type="password"
                                value={newPassword}
                                onChange={(e) => setNewPassword(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 outline-none transition-colors"
                                style={{
                                    backgroundColor: 'var(--bg-primary)',
                                    color: 'var(--text-primary)',
                                    borderColor: 'var(--border-secondary)',
                                }}
                                required
                            />
                        </div>
                        <div>
                            <label className="block text-sm font-medium mb-1" style={{ color: 'var(--text-secondary)' }}>Confirm New Password</label>
                            <input
                                type="password"
                                value={confirmPassword}
                                onChange={(e) => setConfirmPassword(e.target.value)}
                                className="w-full px-4 py-2 border rounded-lg focus:ring-2 outline-none transition-colors"
                                style={{
                                    backgroundColor: 'var(--bg-primary)',
                                    color: 'var(--text-primary)',
                                    borderColor: 'var(--border-secondary)',
                                }}
                                required
                            />
                        </div>
                        <button
                            type="submit"
                            disabled={changingPassword}
                            className="w-full px-4 py-2 font-bold text-white rounded-lg transition-colors disabled:opacity-50"
                            style={{ backgroundColor: 'var(--accent)' }}
                        >
                            {changingPassword ? 'Updating...' : 'Update Password'}
                        </button>
                    </form>
                </div>

                {/* Feedback History Section */}
                <div className="rounded-xl p-6 shadow-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                    <h3 className="text-xl font-bold mb-4 flex items-center gap-2" style={{ color: 'var(--text-primary)' }}>
                        <MessageSquare size={20} /> My Feedback History
                    </h3>

                    <div className="space-y-4 max-h-[400px] overflow-y-auto pr-2">
                        {feedback.length === 0 ? (
                            <p className="text-center py-8" style={{ color: 'var(--text-muted)' }}>No feedback submitted yet.</p>
                        ) : (
                            feedback.map((msg) => (
                                <div key={msg.id} className="p-4 rounded-lg border transition-colors" style={{ backgroundColor: 'var(--bg-primary)', borderColor: 'var(--border-secondary)' }}>
                                    <div className="flex justify-between items-start mb-2">
                                        <span className={`text-xs px-2 py-1 rounded ${msg.feedback.rating ? 'bg-green-500/20 text-green-400' : 'bg-red-500/20 text-red-400'}`}>
                                            {msg.feedback.rating ? 'Helpful' : 'Not Helpful'}
                                        </span>
                                        <span className="text-xs" style={{ color: 'var(--text-faint)' }}>
                                            {new Date(msg.timestamp).toLocaleDateString()}
                                        </span>
                                    </div>
                                    <p className="text-sm mb-2" style={{ color: 'var(--text-secondary)' }}>
                                        <span style={{ color: 'var(--text-faint)' }}>Q:</span> {msg.userQuery}
                                    </p>
                                    {msg.feedback.comment && (
                                        <div className="text-sm italic border-l-2 pl-2" style={{ color: 'var(--text-muted)', borderColor: 'var(--border-secondary)' }}>
                                            "{msg.feedback.comment}"
                                        </div>
                                    )}
                                </div>
                            ))
                        )}
                    </div>
                </div>
            </div>
        </div>
    );
};

export default Profile;
