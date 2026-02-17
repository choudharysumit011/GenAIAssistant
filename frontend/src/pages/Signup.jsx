import React, { useState, useEffect } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';
import { Check, X, AlertCircle } from 'lucide-react';

const Signup = () => {
    const [name, setName] = useState('');
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [role, setRole] = useState('USER');
    const [teamName, setTeamName] = useState('');
    const [error, setError] = useState('');
    const [isLoading, setIsLoading] = useState(false);
    const navigate = useNavigate();

    const [passwordCriteria, setPasswordCriteria] = useState({
        length: false,
        upper: false,
        lower: false,
        special: false
    });

    useEffect(() => {
        setPasswordCriteria({
            length: password.length >= 8,
            upper: /[A-Z]/.test(password),
            lower: /[a-z]/.test(password),
            special: /[!@#$%^&*(),.?":{}|<>]/.test(password)
        });
    }, [password]);

    const isPasswordValid = Object.values(passwordCriteria).every(Boolean);

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');

        if (!isPasswordValid) {
            setError('Please meet all password requirements.');
            return;
        }

        const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
        if (!emailRegex.test(email)) {
            setError('Please enter a valid email address.');
            return;
        }

        setIsLoading(true);
        try {
            await axios.post('/api/auth/register', {
                username: email,
                password,
                role,
                teamName,
                name
            });
            navigate('/verify-otp', { state: { email } });
        } catch (err) {
            console.error("Signup error:", err);
            let errorMessage = 'Registration failed. Try again.';

            if (err.response && err.response.data) {
                if (typeof err.response.data === 'string') {
                    errorMessage = err.response.data;
                } else if (err.response.data.message) {
                    errorMessage = err.response.data.message;
                }
            }

            setError(errorMessage);

            if (errorMessage === 'User already exists') {
                setTimeout(() => navigate('/login'), 3000);
            }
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
            {/* Existing User Modal */}
            {error === 'User already exists' && (
                <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/50 backdrop-blur-sm">
                    <div className="w-full max-w-md p-8 rounded-xl shadow-2xl border transform scale-100 transition-transform" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                        <div className="flex flex-col items-center text-center space-y-4">
                            <div className="p-3 bg-yellow-500/10 rounded-full">
                                <AlertCircle size={48} className="text-yellow-500" />
                            </div>
                            <h3 className="text-2xl font-bold" style={{ color: 'var(--text-primary)' }}>User Already Registered</h3>
                            <p style={{ color: 'var(--text-secondary)' }}>
                                An account with this email already exists. <br />
                                <span style={{ color: 'var(--accent)' }}>Redirecting to login in 3 seconds...</span>
                            </p>
                            <Link
                                to="/login"
                                className="w-full px-6 py-3 font-bold text-white rounded-lg transition-colors"
                                style={{ backgroundColor: 'var(--accent)' }}
                            >
                                Go to Login Now
                            </Link>
                        </div>
                    </div>
                </div>
            )}

            <div className="w-full max-w-md p-8 space-y-6 rounded-xl shadow-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                <h2 className="text-3xl font-bold text-center" style={{ color: 'var(--text-primary)' }}>Create Account</h2>
                {error && error !== 'User already exists' && (
                    <div className="p-3 text-sm text-red-500 bg-red-100/10 border border-red-500/20 rounded-lg">{error}</div>
                )}
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Full Name</label>
                        <input type="text" value={name} onChange={(e) => setName(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                            style={inputStyle} required />
                    </div>
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Email</label>
                        <input type="email" value={email} onChange={(e) => setEmail(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                            style={inputStyle} required />
                    </div>
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Password</label>
                        <input type="password" value={password} onChange={(e) => setPassword(e.target.value)}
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
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Role</label>
                        <select value={role} onChange={(e) => setRole(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                            style={inputStyle}>
                            <option value="USER">User</option>
                            <option value="DEV">Developer</option>
                        </select>
                    </div>
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Team Name</label>
                        <input type="text" value={teamName} onChange={(e) => setTeamName(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 outline-none transition-colors"
                            style={inputStyle} required />
                    </div>
                    <button type="submit" disabled={isLoading}
                        className="w-full px-4 py-2 font-bold text-white rounded-lg transition-colors disabled:opacity-50"
                        style={{ backgroundColor: 'var(--accent)' }}>
                        {isLoading ? 'Creating Account...' : 'Sign Up'}
                    </button>
                </form>
                <div className="text-center text-sm" style={{ color: 'var(--text-muted)' }}>
                    Already have an account? <Link to="/login" style={{ color: 'var(--accent)' }} className="hover:underline">Log in</Link>
                </div>
            </div>
        </div>
    );
};

export default Signup;
