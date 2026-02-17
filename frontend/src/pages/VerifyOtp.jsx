import React, { useState } from 'react';
import { useLocation, useNavigate } from 'react-router-dom';
import axios from 'axios';

const VerifyOtp = () => {
    const location = useLocation();
    const navigate = useNavigate();
    const [email, setEmail] = useState(location.state?.email || '');
    const [otp, setOtp] = useState('');
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    const [isLoading, setIsLoading] = useState(false);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        setMessage('');
        setIsLoading(true);

        try {
            const response = await axios.post('/api/auth/verify-otp', {
                username: email,
                otp
            });

            localStorage.setItem('token', response.data.token);
            localStorage.setItem('role', response.data.role);

            setMessage('Verification successful! Redirecting to chat...');
            setTimeout(() => navigate('/'), 1000);
        } catch (err) {
            setError(err.response?.data?.message || 'Verification failed. Invalid OTP.');
        } finally {
            setIsLoading(false);
        }
    };

    const inputStyle = {
        backgroundColor: 'var(--bg-primary)',
        color: 'var(--text-primary)',
        borderColor: 'var(--border-secondary)',
    };

    return (
        <div className="flex items-center justify-center min-h-screen transition-colors" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <div className="w-full max-w-md p-8 space-y-6 rounded-xl shadow-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                <h2 className="text-3xl font-bold text-center" style={{ color: 'var(--text-primary)' }}>Verify OTP</h2>
                <p className="text-center" style={{ color: 'var(--text-secondary)' }}>Please enter the OTP sent to your email.</p>

                {error && <div className="p-3 text-sm text-red-500 bg-red-100/10 border border-red-500/20 rounded-lg">{error}</div>}
                {message && <div className="p-3 text-sm text-green-500 bg-green-100/10 border border-green-500/20 rounded-lg">{message}</div>}

                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Email</label>
                        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                            style={inputStyle} required disabled={!!location.state?.email} />
                    </div>
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>OTP</label>
                        <input type="text" value={otp} onChange={(e) => setOtp(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none tracking-widest text-center text-xl transition-colors"
                            style={inputStyle} required maxLength={6} />
                    </div>
                    <button type="submit" disabled={isLoading}
                        className="w-full px-4 py-2 font-bold text-white rounded-lg transition-colors disabled:opacity-50"
                        style={{ backgroundColor: 'var(--accent)' }}>
                        {isLoading ? 'Verifying...' : 'Verify Account'}
                    </button>
                </form>
            </div>
        </div>
    );
};

export default VerifyOtp;
