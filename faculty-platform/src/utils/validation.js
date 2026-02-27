/**
 * Validation Utility for Faculty Recruitment Portal
 */

// REGEX PATTERNS
export const REGEX = {
    NAME: /^[A-Za-z\s.]+$/,
    EMAIL: /^[^\s@]+@[^\s@]+\.[^\s@]+$/,
    MOBILE: /^\d+$/,
    YEAR: /^\d{4}$/
};

// INPUT FILTERS (used in onChange or onInput to prevent invalid characters)
export const filters = {
    name: (val) => val.replace(/[^A-Za-z\s.]/g, ''),
    digits: (val, maxLen) => {
        const cleaned = val.replace(/\D/g, '');
        return maxLen ? cleaned.slice(0, maxLen) : cleaned;
    }
};

// VALIDATORS (used in onBlur or before Submit)
export const validators = {
    name: (val) => REGEX.NAME.test(val),
    email: (val) => REGEX.EMAIL.test(val),
    year: (val, min = 1900, max = new Date().getFullYear()) => {
        const year = parseInt(val);
        return !isNaN(year) && year >= min && year <= max;
    },
    mobile: (val, pattern) => {
        const regex = pattern || /^\d{10}$/;
        return regex.test(val);
    }
};
