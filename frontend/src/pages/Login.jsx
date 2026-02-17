import React, { useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import axios from 'axios';

const Login = () => {
    const [email, setEmail] = useState('');
    const [password, setPassword] = useState('');
    const [error, setError] = useState('');
    const navigate = useNavigate();

    const handleSubmit = async (e) => {
        e.preventDefault();
        setError('');
        try {
            const response = await axios.post('/api/auth/login', {
                username: email,
                password
            });
            localStorage.setItem('token', response.data.token);
            localStorage.setItem('role', response.data.role);
            navigate('/');
        } catch (err) {
            setError('Invalid credentials');
        }
    };

    return (
        <div className="flex items-center justify-center min-h-screen transition-colors" style={{ backgroundColor: 'var(--bg-primary)' }}>
            <div className="w-full max-w-md p-8 space-y-6 rounded-xl shadow-lg border transition-colors" style={{ backgroundColor: 'var(--bg-card)', borderColor: 'var(--border-secondary)' }}>
                <h2 className="text-3xl font-bold text-center" style={{ color: 'var(--text-primary)' }}>Welcome Back</h2>
                {error && <div className="p-3 text-sm text-red-500 bg-red-100/10 border border-red-500/20 rounded-lg">{error}</div>}
                <form onSubmit={handleSubmit} className="space-y-4">
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Email</label>
                        <input
                            type="email"
                            value={email}
                            onChange={(e) => setEmail(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none transition-colors"
                            style={{ backgroundColor: 'var(--bg-primary)', color: 'var(--text-primary)', borderColor: 'var(--border-secondary)' }}
                            required
                        />
                    </div>
                    <div>
                        <label className="block text-sm font-medium" style={{ color: 'var(--text-secondary)' }}>Password</label>
                        <input
                            type="password"
                            value={password}
                            onChange={(e) => setPassword(e.target.value)}
                            className="w-full px-4 py-2 mt-1 border rounded-lg focus:ring-2 focus:ring-green-500 focus:border-transparent outline-none transition-colors"
                            style={{ backgroundColor: 'var(--bg-primary)', color: 'var(--text-primary)', borderColor: 'var(--border-secondary)' }}
                            required
                        />
                    </div>
                    <div className="flex justify-end">
                        <Link to="/forgot-password" style={{ color: 'var(--accent)' }} className="text-sm hover:underline">Forgot Password?</Link>
                    </div>
                    <button
                        type="submit"
                        className="w-full px-4 py-2 font-bold text-white rounded-lg transition-colors"
                        style={{ backgroundColor: 'var(--accent)' }}
                    >
                        Log In
                    </button>
                </form>
                <div className="text-center text-sm" style={{ color: 'var(--text-muted)' }}>
                    Don't have an account? <Link to="/signup" style={{ color: 'var(--accent)' }} className="hover:underline">Sign up</Link>
                </div>
            </div>
        </div>
    );
};

export default Login;
