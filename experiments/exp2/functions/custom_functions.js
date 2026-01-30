/**
 * Custom JSONata functions for LIF data transformations.
 *
 * These functions are registered with the JSONata evaluator and can be
 * called from expressions using $functionName() syntax.
 *
 * Usage in Node.js:
 *   const jsonata = require('jsonata');
 *   const { registerCustomFunctions } = require('./custom_functions');
 *   const expr = jsonata('$countryToISO(country)');
 *   registerCustomFunctions(expr);
 *   const result = await expr.evaluate(data);
 */

// ISO 3166-1 alpha-2 country codes (common countries)
const COUNTRY_TO_ISO = {
    'united states': 'US', 'usa': 'US', 'united states of america': 'US',
    'canada': 'CA',
    'mexico': 'MX',
    'united kingdom': 'GB', 'uk': 'GB', 'great britain': 'GB',
    'germany': 'DE',
    'france': 'FR',
    'spain': 'ES',
    'italy': 'IT',
    'china': 'CN',
    'japan': 'JP',
    'india': 'IN',
    'australia': 'AU',
    'brazil': 'BR',
    // Add more as needed
};

/**
 * Convert country name to ISO 3166-1 alpha-2 code.
 * @param {string} name - Country name (case-insensitive)
 * @returns {string} ISO code or original value if not found
 */
function countryToISO(name) {
    if (!name) return null;
    const normalized = String(name).toLowerCase().trim();
    return COUNTRY_TO_ISO[normalized] || name;
}

/**
 * Normalize date string to ISO8601 format (YYYY-MM-DD).
 * Handles common formats: YYYY-MM-DD, MM/DD/YYYY, DD-MM-YYYY
 * @param {string} dateStr - Input date string
 * @returns {string} ISO8601 date or null if invalid
 */
function normalizeDate(dateStr) {
    if (!dateStr) return null;
    const str = String(dateStr).trim();

    // Already ISO format
    if (/^\d{4}-\d{2}-\d{2}$/.test(str)) {
        return str;
    }

    // MM/DD/YYYY
    const mdyMatch = str.match(/^(\d{1,2})\/(\d{1,2})\/(\d{4})$/);
    if (mdyMatch) {
        const [, m, d, y] = mdyMatch;
        return `${y}-${m.padStart(2, '0')}-${d.padStart(2, '0')}`;
    }

    // DD-MM-YYYY
    const dmyMatch = str.match(/^(\d{1,2})-(\d{1,2})-(\d{4})$/);
    if (dmyMatch) {
        const [, d, m, y] = dmyMatch;
        return `${y}-${m.padStart(2, '0')}-${d.padStart(2, '0')}`;
    }

    return null;
}

/**
 * Convert gender code to full text.
 * @param {string} code - Gender code (M, F, X, U)
 * @returns {string} Full gender text
 */
function genderToText(code) {
    if (!code) return null;
    const map = {
        'M': 'Male',
        'F': 'Female',
        'X': 'Non-binary',
        'U': 'Unknown',
    };
    return map[String(code).toUpperCase()] || code;
}

/**
 * Convert ethnicity code to text.
 * @param {string} code - Ethnicity code
 * @returns {string} Full ethnicity text
 */
function ethnicityToText(code) {
    if (!code) return null;
    const map = {
        'H': 'Hispanic or Latino',
        'N': 'Not Hispanic or Latino',
        'U': 'Unknown',
    };
    return map[String(code).toUpperCase()] || code;
}

/**
 * Convert delivery method code to text.
 * @param {string} code - Delivery method code
 * @returns {string} Full delivery method text
 */
function deliveryMethodToText(code) {
    if (!code) return null;
    const map = {
        'F': 'Face-to-Face',
        'O': 'Online',
        'H': 'Hybrid',
        'B': 'Blended',
    };
    return map[String(code).toUpperCase()] || code;
}

/**
 * Register all custom functions with a JSONata expression.
 * @param {object} expr - JSONata expression object
 */
function registerCustomFunctions(expr) {
    expr.registerFunction('countryToISO', countryToISO);
    expr.registerFunction('normalizeDate', normalizeDate);
    expr.registerFunction('genderToText', genderToText);
    expr.registerFunction('ethnicityToText', ethnicityToText);
    expr.registerFunction('deliveryMethodToText', deliveryMethodToText);
}

module.exports = {
    countryToISO,
    normalizeDate,
    genderToText,
    ethnicityToText,
    deliveryMethodToText,
    registerCustomFunctions,
};
