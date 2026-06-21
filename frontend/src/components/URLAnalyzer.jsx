import React, { useState, useRef } from 'react';
import { Copy, Trash2, Zap, AlertCircle, CheckCircle } from 'lucide-react';
import ResultsDisplay from './ResultsDisplay';

export default function URLAnalyzer() {
  const [url, setUrl] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const inputRef = useRef(null);

  // =========================================================================
  // EXAMPLE URLS - CLICKABLE
  // =========================================================================
  const examples = [
    {
      title: '🎣 Fake Bank URL',
      url: 'https://secure-verify-bank.tk/verify?id=12345',
      color: 'hover:bg-red-900/30',
    },
    {
      title: '🔗 Shortened Phishing Link',
      url: 'https://bit.ly/verify-account-now',
      color: 'hover:bg-orange-900/30',
    },
    {
      title: '⚠️ Suspicious Domain',
      url: 'https://amaz0n-verify.xyz/login',
      color: 'hover:bg-yellow-900/30',
    },
    {
      title: '✅ Legitimate Site',
      url: 'https://www.google.com',
      color: 'hover:bg-green-900/30',
    },
    {
      title: '🎁 Prize Claim URL',
      url: 'https://claim-prize-now.xyz/winner',
      color: 'hover:bg-purple-900/30',
    },
    {
      title: '📱 OTP Verification Scam',
      url: 'https://verify-otp-secure.com/verify',
      color: 'hover:bg-indigo-900/30',
    },
  ];

  // =========================================================================
  // VALIDATE URL
  // =========================================================================
  const validateUrl = (urlString) => {
    try {
      new URL(urlString);
      return true;
    } catch {
      return false;
    }
  };

  // =========================================================================
  // LOAD EXAMPLE
  // =========================================================================
  const loadExample = (exampleUrl) => {
    setUrl(exampleUrl);
    setResult(null);
    setError(null);
  };

  // =========================================================================
  // ANALYZE URL
  // =========================================================================
  const onAnalyze = async () => {
    if (!url.trim()) {
      setError('Please enter a URL to analyze');
      return;
    }

    // Add https if missing
    let urlToAnalyze = url;
    if (!url.startsWith('http://') && !url.startsWith('https://')) {
      urlToAnalyze = 'https://' + url;
    }

    if (!validateUrl(urlToAnalyze)) {
      setError('Please enter a valid URL (e.g., https://example.com)');
      return;
    }

    try {
      setLoading(true);
      setError(null);

      console.log('📤 Analyzing URL:', urlToAnalyze);

      const response = await fetch('http://localhost:8000/analyze/url', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          url: urlToAnalyze,
          language: 'en',
        }),
      });

      console.log('Response status:', response.status);

      if (!response.ok) {
        const errorData = await response.json().catch(() => ({}));
        throw new Error(
          errorData.detail || `Server error: ${response.status}`
        );
      }

      const data = await response.json();
      console.log('✅ Analysis result:', data);

      setResult({
        ...data,
        analyzed_url: urlToAnalyze,
        input_type: 'url',
      });
      setError(null);
    } catch (error) {
      console.error('❌ URL analysis error:', error);

      let errorMessage = error.message;
      if (error.message.includes('Failed to fetch')) {
        errorMessage = 'Cannot connect to backend. Make sure it\'s running on http://localhost:8000';
      }

      setError(errorMessage);
      setResult(null);
    } finally {
      setLoading(false);
    }
  };

  // =========================================================================
  // COPY TO CLIPBOARD
  // =========================================================================
  const onCopy = () => {
    navigator.clipboard.writeText(url);
    alert('✅ URL copied to clipboard!');
  };

  // =========================================================================
  // CLEAR
  // =========================================================================
  const onClear = () => {
    setUrl('');
    setResult(null);
    setError(null);
  };

  const onReset = () => {
    onClear();
  };

  return (
    <div className="w-full">
      {/* ===================================================================
          INPUT SECTION
          =================================================================== */}
      <div className="bg-gray-800/50 border border-gray-700 rounded-lg p-6 mb-6">
        <h3 className="text-xl font-bold text-purple-100 mb-2">
          🔗 URL Scanner
        </h3>
        <p className="text-gray-300 mb-4">
          Paste a suspicious URL to check if it's safe or a phishing link
        </p>

        {/* URL Input */}
        <div className="relative mb-4">
          <input
            ref={inputRef}
            type="text"
            value={url}
            onChange={(e) => setUrl(e.target.value)}
            onKeyPress={(e) => e.key === 'Enter' && onAnalyze()}
            placeholder="https://example.com or paste URL..."
            className="w-full bg-gray-700 text-white rounded-lg p-4 border border-gray-600 focus:border-purple-500 focus:outline-none pr-12"
          />
          {url && (
            <div className="absolute right-4 top-1/2 transform -translate-y-1/2">
              {validateUrl(url.startsWith('http') ? url : 'https://' + url) ? (
                <CheckCircle className="w-6 h-6 text-green-400" />
              ) : (
                <AlertCircle className="w-6 h-6 text-red-400" />
              )}
            </div>
          )}
        </div>

        {/* Action Buttons */}
        <div className="flex justify-between items-center mb-4 flex-wrap gap-2">
          <p className="text-gray-400 text-sm">
            🔗 URL Length: {url.length} characters
          </p>
          <div className="flex gap-2">
            <button
              onClick={onCopy}
              disabled={!url.trim()}
              className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:opacity-50 text-gray-200 px-3 py-1 rounded text-sm transition-colors"
              title="Copy URL"
            >
              <Copy className="w-4 h-4" />
              Copy
            </button>
            <button
              onClick={onClear}
              disabled={!url.trim() && !result}
              className="flex items-center gap-2 bg-red-900/30 hover:bg-red-900/50 disabled:bg-gray-800 disabled:opacity-50 text-red-200 px-3 py-1 rounded text-sm transition-colors"
              title="Clear URL"
            >
              <Trash2 className="w-4 h-4" />
              Clear
            </button>
          </div>
        </div>

        {/* Analyze Button */}
        <button
          onClick={onAnalyze}
          disabled={loading || !url.trim()}
          className={`w-full py-3 px-4 rounded-lg font-bold transition-all flex items-center justify-center gap-2 ${
            loading || !url.trim()
              ? 'bg-purple-900/50 text-gray-400 cursor-not-allowed'
              : 'bg-purple-600 hover:bg-purple-700 text-white cursor-pointer'
          }`}
        >
          {loading ? (
            <>
              <div className="w-4 h-4 border-2 border-purple-300 border-t-white rounded-full animate-spin"></div>
              Analyzing...
            </>
          ) : (
            <>
              🔍 Scan URL
            </>
          )}
        </button>
      </div>

      {/* ===================================================================
          EXAMPLES SECTION
          =================================================================== */}
      <div className="bg-gray-800/30 border border-gray-700 rounded-lg p-6 mb-6">
        <div className="flex items-center gap-2 mb-4">
          <Zap className="w-5 h-5 text-yellow-400" />
          <h4 className="text-lg font-bold text-yellow-100">
            Quick Examples
          </h4>
          <span className="text-xs text-gray-400 ml-auto">
            Click any URL to scan it
          </span>
        </div>

        {/* Examples Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {examples.map((example, idx) => (
            <button
              key={idx}
              onClick={() => loadExample(example.url)}
              className={`text-left p-3 rounded-lg border border-gray-600 bg-gray-700/50 text-gray-200 hover:bg-gray-600 transition-all group ${example.color}`}
              title={example.url}
            >
              <div className="font-bold text-sm mb-1 group-hover:text-white">
                {example.title}
              </div>
              <div className="text-xs text-gray-400 truncate group-hover:text-gray-300">
                {example.url}
              </div>
              <div className="text-xs text-purple-300 opacity-0 group-hover:opacity-100 transition-opacity mt-1">
                → Click to scan
              </div>
            </button>
          ))}
        </div>

        <p className="text-xs text-gray-400 mt-4 text-center">
          These are real examples. Click any to see what a safe vs. suspicious URL looks like!
        </p>
      </div>

      {/* ===================================================================
          ERROR MESSAGE
          =================================================================== */}
      {error && (
        <div className="bg-red-900/30 border-2 border-red-500 rounded-lg p-4 mb-4">
          <div className="flex items-start gap-3">
            <AlertCircle className="w-5 h-5 text-red-400 mt-1 flex-shrink-0" />
            <div>
              <h4 className="font-bold text-red-200 mb-2">❌ Error:</h4>
              <p className="text-red-100 text-sm">{error}</p>
              <p className="text-red-200 text-xs mt-2">
                💡 Make sure backend is running:
                <code className="bg-black/30 px-2 py-1 rounded ml-1">
                  uvicorn main:app --reload
                </code>
              </p>
            </div>
          </div>
        </div>
      )}

      {/* ===================================================================
          RESULTS
          =================================================================== */}
      {result && !loading && (
        <ResultsDisplay result={result} onReset={onReset} />
      )}

      {/* ===================================================================
          LOADING STATE
          =================================================================== */}
      {loading && (
        <div className="flex items-center justify-center gap-2 py-8">
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce"></div>
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce delay-100"></div>
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce delay-200"></div>
          <span className="text-gray-300 ml-2">Scanning URL...</span>
        </div>
      )}
    </div>
  );
}