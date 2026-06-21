/**
 * URLFormatter.js
 * Utility functions for detecting and formatting URLs in text
 */

// Function to extract all URLs from text
export const extractURLs = (text) => {
  if (!text) return [];
  
  // Regex pattern to match URLs
  const urlRegex = /(https?:\/\/[^\s]+)/g;
  const urls = text.match(urlRegex);
  
  // Return unique URLs (remove duplicates)
  return urls ? [...new Set(urls)] : [];
};

// Function to format URLs in text as clickable links (for HTML)
export const formatURLsInText = (text) => {
  if (!text) return text;
  
  const urlRegex = /(https?:\/\/[^\s]+)/g;
  
  return text.replace(urlRegex, (url) => {
    return `<a href="${url}" target="_blank" rel="noopener noreferrer" class="text-blue-400 underline hover:text-blue-300">${url}</a>`;
  });
};

// Function to check if a text contains any suspicious URL patterns
export const containsSuspiciousURLs = (text) => {
  if (!text) return false;
  
  const urls = extractURLs(text);
  const suspiciousPatterns = [
    'bit.ly',
    'tinyurl',
    'short.link',
    'verify-account',
    'confirm-identity',
    'update-payment',
    'secure-login',
    'admin-panel',
  ];
  
  return urls.some(url => 
    suspiciousPatterns.some(pattern => url.toLowerCase().includes(pattern))
  );
};

// Function to get domain from URL
export const getDomain = (url) => {
  try {
    const urlObj = new URL(url);
    return urlObj.hostname;
  } catch (e) {
    return null;
  }
};

// Export all functions
export default {
  extractURLs,
  formatURLsInText,
  containsSuspiciousURLs,
  getDomain,
};