import React, { createContext, useContext, useState, useEffect } from 'react';

const ThemeContext = createContext();

const THEMES = {
    dark: 'dark',
    light: 'light',
    read: 'read',
};

export const ThemeProvider = ({ children }) => {
    const [theme, setTheme] = useState(() => {
        return localStorage.getItem('app-theme') || THEMES.dark;
    });

    useEffect(() => {
        localStorage.setItem('app-theme', theme);
        // Set data attribute on the root element for CSS variable scoping
        document.documentElement.setAttribute('data-theme', theme);
    }, [theme]);

    const cycleTheme = () => {
        const order = [THEMES.dark, THEMES.light, THEMES.read];
        const idx = order.indexOf(theme);
        setTheme(order[(idx + 1) % order.length]);
    };

    return (
        <ThemeContext.Provider value={{ theme, setTheme, cycleTheme, THEMES }}>
            {children}
        </ThemeContext.Provider>
    );
};

export const useTheme = () => {
    const ctx = useContext(ThemeContext);
    if (!ctx) throw new Error('useTheme must be used within ThemeProvider');
    return ctx;
};

export default ThemeContext;
