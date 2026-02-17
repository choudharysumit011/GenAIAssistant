import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Check, X } from 'lucide-react';

const ForgotPassword = () => {
    const [step, setStep] = useState(1);
    const [email, setEmail] = useState('');
    const [otp, setOtp] = useState('');
    const [newPassword, setNewPassword] = useState('');
    const [error, setError] = useState('');
    const [message, setMessage] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const navigate = useNavigate();

    const [passwordCriteria, setPasswordCriteria] = useState({
        length: false,
        upper: false,
        lower: false,
        special: false
    });

    React.useEffect(() => {
        setPasswordCriteria({
            length: newPassword.length >= 8,
            upper: /[A-Z]/.test(newPassword),
            lower: /[a-z]/.test(newPassword),
            special: /[!@#$%^&*(),.?":{}|<>]/.test(newPassword)
        });
    }, [newPassword]);

    const isPasswordValid = Object.values(passwordCriteria).every(Boolean);

    const handleSendOtp = async (e) => {
        e.preventDefault();
        setError('');
        setMessage('');
        setIsLoading(true);

        try {
            await axios.post('/api/auth/forgot-password', { email });
            setMessage('OTP sent to your email.');
            setStep(2);
        } catch (err) {
            setError(err.response?.data?.message || 'Failed to send OTP. Check email.');
        } finally {
            setIsLoading(false);
        }
    };

    const handleResetPassword = async (e) => {
        e.preventDefault();
        setError('');
        setMessage('');

        if (!isPasswordValid) {
            setError('Please meet all password requirements.');
            return;
        }

        setIsLoading(true);
        try {
            await axios.post('/api/auth/reset-password', {
                email,
                otp,
                newPassword
            });
            setMessage('Password reset successful! Redirecting to login...');
            setTimeout(() => navigate('/login'), 2000);
        } catch (err) {
            setError(err.response?.data?.message || 'Failed to reset password. Invalid OTP.');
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
                <h2 className="text-3xl font-bold text-center" style={{ color: 'var(--text-primary)' }}>Reset Password</h2>

                {error && <div className="p-3 text-sm text-red-500 bg-red-100/10 border border-red-500/20 rounded-lg">{error}</div>}
                {message && <div className="p-3 text-sm text-green-500 bg-green-100/10 border border-green-500/20 rounded-lg">{message}</div>}

                {step === 1 ? (
                    <form onSubmit={handleSendOtp} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Email</label>
                            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                                className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                                style={inputStyle} required />
                        </div>
                        <button type="submit" disabled={isLoading}
                            className="w-full px-4 py-2 font-bold text-white bg-blue-600 rounded-lg hover:bg-blue-700 transition-colors disabled:opacity-50">
                            {isLoading ? 'Sending OTP...' : 'Send OTP'}
                        </button>
                    </form>
                ) : (
                    <form onSubmit={handleResetPassword} className="space-y-4">
                        <div>
                            <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>OTP</label>
                            <input type="text" value={otp} onChange={(e) => setOtp(e.target.value)}
                                className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none tracking-widest text-center transition-colors"
                                style={inputStyle} required maxLength={6} />
                        </div>
                        <div>
                            <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>New Password</label>
                            <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)}
                                className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                                style={inputStyle} required />
                            <div className="mt-2 space-y-1 text-xs">
                                <p className={`flex items-center gap-1 ${passwordCriteria.length ? 'text-green-400' : 'text-gray-500'}`}>
                                    {passwordCriteria.length ? <Check size={12} /> : <X size={12} />} At least 8 characters
                                </p>
                                <p className={`flex items-center gap-1 ${passwordCriteria.upper ? 'text-green-400' : 'text-gray-500'}`}>
                                    {passwordCriteria.upper ? <Check size={12} /> : <X size={12} />} Uppercase letter
                                </p>
                                <p className={`flex items-center gap-1 ${passwordCriteria.lower ? 'text-green-400' : 'text-gray-500'}`}>
                                    {passwordCriteria.lower ? <Check size={12} /> : <X size={12} />} Lowercase letter
                                </p>
                                <p className={`flex items-center gap-1 ${passwordCriteria.special ? 'text-green-400' : 'text-gray-500'}`}>
                                    {passwordCriteria.special ? <Check size={12} /> : <X size={12} />} Special character
                                </p>
                            </div>
                        </div>
                        <button type="submit" disabled={isLoading}
                            className="w-full px-4 py-2 font-bold text-white rounded-lg transition-colors disabled:opacity-50"
                            style={{ backgroundColor: 'var(--accent)' }}>
                            {isLoading ? 'Resetting...' : 'Reset Password'}
                        </button>
                    </form>
                )}

                <div className="text-center text-sm" style={{ color: 'var(--text-muted)' }}>
                    <Link to="/login" className="text-blue-400 hover:underline">Back to Login</Link>
                </div>
            </div>
        </div>
    );
};

export default ForgotPassword;
