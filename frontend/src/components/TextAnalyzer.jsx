import React, { useState, useRef } from 'react';
import { Copy, Trash2, Zap, Mail, Share2, AlertCircle } from 'lucide-react';
import ResultsDisplay from './ResultsDisplay';

export default function TextAnalyzer() {
  const [text, setText] = useState('');
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState(null);
  const [emailStatus, setEmailStatus] = useState(null);
  const textareaRef = useRef(null);

  // =========================================================================
  // EXAMPLE MESSAGES - CLICKABLE
  // =========================================================================
  const examples = [
    {
      title: '🎣 Banking Phishing',
      text: 'Your account will be blocked in 24 hours! Verify your identity immediately at: https://secure-verify-bank.tk/verify?id=12345',
      color: 'hover:bg-red-900/30',
    },
    {
      title: '💼 Job Scam',
      text: 'Work from home! Earn ₹50,000/month! No experience needed. Send ₹5,000 registration fee to: 9876543210 (UPI: scammer@paytm)',
      color: 'hover:bg-orange-900/30',
    },
    {
      title: '💰 Investment Scam',
      text: 'Guaranteed 50% returns! Invest ₹10,000 now, earn ₹5,000 weekly! Limited slots available. WhatsApp: +91-98765-43210',
      color: 'hover:bg-yellow-900/30',
    },
    {
      title: '🎁 Prize Scam',
      text: 'Congratulations! You won ₹1,00,000 in our lucky draw! Claim now: https://claim-prize-now.xyz/winner/YOUR_ID. Click within 1 hour!',
      color: 'hover:bg-green-900/30',
    },
    {
      title: '📱 OTP Phishing',
      text: 'Do not share this OTP with anyone: 123456. Your bank account will be blocked if you do not verify within 5 minutes.',
      color: 'hover:bg-purple-900/30',
    },
    {
      title: '👤 Identity Theft',
      text: 'We detected unusual activity on your Aadhar account. Update your information: https://aadhar-update-secure.com/verify-id',
      color: 'hover:bg-indigo-900/30',
    },
  ];

  // =========================================================================
  // LOAD EXAMPLE
  // =========================================================================
  const loadExample = (exampleText) => {
    setText(exampleText);
    setResult(null);
    setError(null);
    setEmailStatus(null);
  };

  // =========================================================================
  // ANALYZE TEXT
  // =========================================================================
  const onAnalyze = async () => {
    if (!text.trim()) {
      setError('Please enter a message to analyze');
      return;
    }

    try {
      setLoading(true);
      setError(null);
      setEmailStatus(null);

      console.log('📤 Sending request to backend...');
      console.log('Text:', text);

      const response = await fetch('http://localhost:8000/analyze/text', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ 
          text: text,
          language: 'en'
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
      console.log('✅ Analysis received:', data);

      setResult({
        ...data,
        analyzed_text: text, // Store original text for email
      });
      setError(null);
    } catch (error) {
      console.error('❌ Analysis error:', error);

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
  // EMAIL FUNCTIONALITY
  // =========================================================================
  const sendEmail = async () => {
    if (!result) {
      alert('Please analyze a message first');
      return;
    }

    const userEmail = prompt('📧 Enter your email address:', '');
    if (!userEmail) return;

    // Validate email
    const emailRegex = /^[^\s@]+@[^\s@]+\.[^\s@]+$/;
    if (!emailRegex.test(userEmail)) {
      alert('❌ Invalid email address');
      return;
    }

    try {
      setEmailStatus('sending');

      // Create email content
      const emailContent = {
        to: userEmail,
        subject: `ScamShield AI Analysis Report - Risk Score: ${Math.round(result.risk_score)}%`,
        html: generateEmailHTML(result),
      };

      console.log('📧 Sending email...');

      // Try to send via backend (if endpoint exists)
      try {
        const emailResponse = await fetch('http://localhost:8000/send-email', {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(emailContent),
        });

        if (emailResponse.ok) {
          setEmailStatus('sent');
          alert('✅ Email sent successfully!');
          setTimeout(() => setEmailStatus(null), 3000);
          return;
        }
      } catch (e) {
        console.log('Backend email endpoint not available, using fallback...');
      }

      // Fallback: Use mailto (client-side)
      const subject = encodeURIComponent(
        `ScamShield AI Analysis Report - Risk Score: ${Math.round(result.risk_score)}%`
      );
      const body = encodeURIComponent(generateEmailText(result));

      window.location.href = `mailto:${userEmail}?subject=${subject}&body=${body}`;
      setEmailStatus('sent');
      alert('✅ Email client opened! Complete the email and send.');
      setTimeout(() => setEmailStatus(null), 3000);
    } catch (error) {
      console.error('Email error:', error);
      setEmailStatus('error');
      alert('❌ Error sending email. Try again.');
      setTimeout(() => setEmailStatus(null), 3000);
    }
  };

  // Generate HTML email
  const generateEmailHTML = (data) => {
    return `
      <html>
        <head>
          <style>
            body { font-family: Arial, sans-serif; color: #333; }
            .header { background: #4F46E5; color: white; padding: 20px; text-align: center; }
            .content { padding: 20px; }
            .risk-box { 
              background: ${getRiskBgColor(data.risk_level)};
              padding: 15px;
              border-radius: 8px;
              margin: 15px 0;
            }
            .section { margin: 20px 0; }
            .section h3 { color: #4F46E5; margin-bottom: 10px; }
            .flag { color: #EF4444; margin: 5px 0; }
            .recommendation { color: #10B981; margin: 5px 0; }
            footer { border-top: 1px solid #ccc; padding-top: 15px; margin-top: 20px; font-size: 12px; color: #666; }
          </style>
        </head>
        <body>
          <div class="header">
            <h2>🛡️ ScamShield AI Analysis Report</h2>
          </div>
          <div class="content">
            <div class="section">
              <h3>📊 Analysis Summary</h3>
              <div class="risk-box">
                <strong>Risk Score: ${Math.round(data.risk_score)}% - ${data.risk_level}</strong>
              </div>
            </div>

            <div class="section">
              <h3>⚠️ Red Flags Detected</h3>
              ${(data.red_flags || []).map(flag => `<div class="flag">• ${flag}</div>`).join('')}
            </div>

            <div class="section">
              <h3>📝 Explanation</h3>
              <p>${data.explanation || 'No detailed explanation available'}</p>
            </div>

            <div class="section">
              <h3>✅ Recommendations</h3>
              ${(data.recommendations || []).map(rec => `<div class="recommendation">• ${rec}</div>`).join('')}
            </div>

            <div class="section">
              <h3>💡 Safety Tips</h3>
              <ul>
                <li>Never click links in unsolicited messages</li>
                <li>Banks never ask for OTP via SMS or email</li>
                <li>Verify sender by calling official numbers</li>
                <li>Report suspicious messages to authorities</li>
                <li>Enable 2-factor authentication on all accounts</li>
              </ul>
            </div>

            <footer>
              <p>This report was generated by ScamShield AI at ${new Date().toLocaleString()}</p>
              <p>For more information, visit: http://localhost:5173</p>
            </footer>
          </div>
        </body>
      </html>
    `;
  };

  // Generate plain text email
  const generateEmailText = (data) => {
    return `
ScamShield AI Analysis Report
============================

Analysis Date: ${new Date().toLocaleString()}

RISK SCORE: ${Math.round(data.risk_score)}% - ${data.risk_level}

RED FLAGS DETECTED:
${(data.red_flags || []).map(flag => `• ${flag}`).join('\n')}

EXPLANATION:
${data.explanation || 'No detailed explanation available'}

WHAT YOU SHOULD DO:
${(data.recommendations || []).map(rec => `• ${rec}`).join('\n')}

SAFETY TIPS:
• Never click links in unsolicited messages
• Banks never ask for OTP via SMS or email
• Verify sender by calling official numbers
• Report suspicious messages to authorities
• Enable 2-factor authentication on all accounts

Generated by ScamShield AI
For more information: http://localhost:5173
    `;
  };

  const getRiskBgColor = (level) => {
    switch (level?.toUpperCase()) {
      case 'HIGH':
        return '#EF4444';
      case 'MEDIUM':
        return '#F59E0B';
      case 'LOW':
        return '#10B981';
      default:
        return '#6B7280';
    }
  };

  // =========================================================================
  // COPY TO CLIPBOARD
  // =========================================================================
  const onCopy = () => {
    navigator.clipboard.writeText(text);
    alert('✅ Copied to clipboard!');
  };

  // =========================================================================
  // SHARE
  // =========================================================================
  const onShare = async () => {
    if (!result) {
      alert('Please analyze a message first');
      return;
    }

    const shareText = `⚠️ ScamShield AI detected a ${result.risk_level} risk message!\nRisk Score: ${Math.round(result.risk_score)}%\n\nCheck it yourself: http://localhost:5173`;

    try {
      if (navigator.share) {
        await navigator.share({
          title: 'ScamShield AI Alert',
          text: shareText,
        });
      } else {
        navigator.clipboard.writeText(shareText);
        alert('✅ Share text copied! Paste anywhere to share.');
      }
    } catch (error) {
      console.error('Share error:', error);
    }
  };

  // =========================================================================
  // CLEAR
  // =========================================================================
  const onClear = () => {
    setText('');
    setResult(null);
    setError(null);
    setEmailStatus(null);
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
          📝 Text Message Analyzer
        </h3>
        <p className="text-gray-300 mb-4">
          Paste a suspicious message to check if it's a scam
        </p>

        {/* Textarea */}
        <textarea
          ref={textareaRef}
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Paste suspicious message here..."
          className="w-full h-40 bg-gray-700 text-white rounded-lg p-4 border border-gray-600 focus:border-purple-500 focus:outline-none resize-none"
        />

        {/* Character Count & Buttons */}
        <div className="flex justify-between items-center mt-3 flex-wrap gap-2">
          <p className="text-gray-400 text-sm">
            📄 Characters: {text.length}
          </p>
          <div className="flex gap-2 flex-wrap">
            <button
              onClick={onCopy}
              disabled={!text.trim()}
              className="flex items-center gap-2 bg-gray-700 hover:bg-gray-600 disabled:bg-gray-800 disabled:opacity-50 text-gray-200 px-3 py-1 rounded text-sm transition-colors"
              title="Copy text"
            >
              <Copy className="w-4 h-4" />
              Copy
            </button>
            <button
              onClick={onClear}
              disabled={!text.trim() && !result}
              className="flex items-center gap-2 bg-red-900/30 hover:bg-red-900/50 disabled:bg-gray-800 disabled:opacity-50 text-red-200 px-3 py-1 rounded text-sm transition-colors"
              title="Clear text"
            >
              <Trash2 className="w-4 h-4" />
              Clear
            </button>
          </div>
        </div>

        {/* Analyze Button */}
        <button
          onClick={onAnalyze}
          disabled={loading || !text.trim()}
          className={`w-full mt-4 py-3 px-4 rounded-lg font-bold transition-all flex items-center justify-center gap-2 ${
            loading || !text.trim()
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
              🔍 Analyze Message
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
            Click any example to load it
          </span>
        </div>

        {/* Examples Grid */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {examples.map((example, idx) => (
            <button
              key={idx}
              onClick={() => loadExample(example.text)}
              className={`text-left p-3 rounded-lg border border-gray-600 bg-gray-700/50 text-gray-200 hover:bg-gray-600 transition-all group ${example.color}`}
            >
              <div className="font-bold text-sm mb-1 group-hover:text-white">
                {example.title}
              </div>
              <div className="text-xs text-gray-400 line-clamp-2 group-hover:text-gray-300">
                {example.text.substring(0, 70)}...
              </div>
              <div className="text-xs text-purple-300 opacity-0 group-hover:opacity-100 transition-opacity mt-1">
                → Click to load
              </div>
            </button>
          ))}
        </div>

        <p className="text-xs text-gray-400 mt-4 text-center">
          These are real examples of common scams. Click any to test the analyzer!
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
          RESULTS WITH ACTION BUTTONS
          =================================================================== */}
      {result && !loading && (
        <>
          {/* Action Buttons */}
          <div className="flex gap-2 mb-4 flex-wrap">
            <button
              onClick={sendEmail}
              disabled={emailStatus === 'sending'}
              className="flex items-center gap-2 bg-blue-600 hover:bg-blue-700 disabled:bg-blue-800 text-white px-4 py-2 rounded-lg font-semibold transition-colors"
              title="Send analysis via email"
            >
              {emailStatus === 'sending' ? (
                <>
                  <div className="w-4 h-4 border-2 border-white border-t-transparent rounded-full animate-spin"></div>
                  Sending...
                </>
              ) : emailStatus === 'sent' ? (
                <>
                  <Mail className="w-5 h-5" />
                  ✅ Sent!
                </>
              ) : (
                <>
                  <Mail className="w-5 h-5" />
                  📧 Email Report
                </>
              )}
            </button>

            <button
              onClick={onShare}
              className="flex items-center gap-2 bg-green-600 hover:bg-green-700 text-white px-4 py-2 rounded-lg font-semibold transition-colors"
              title="Share analysis"
            >
              <Share2 className="w-5 h-5" />
              🔗 Share
            </button>

            <button
              onClick={onReset}
              className="flex items-center gap-2 bg-gray-600 hover:bg-gray-700 text-white px-4 py-2 rounded-lg font-semibold transition-colors ml-auto"
              title="Analyze another message"
            >
              <Trash2 className="w-4 h-4" />
              Clear & Analyze Another
            </button>
          </div>

          {/* Results Display */}
          <ResultsDisplay result={result} onReset={onReset} />
        </>
      )}

      {/* ===================================================================
          LOADING STATE
          =================================================================== */}
      {loading && (
        <div className="flex items-center justify-center gap-2 py-8">
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce"></div>
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce delay-100"></div>
          <div className="w-3 h-3 bg-purple-400 rounded-full animate-bounce delay-200"></div>
          <span className="text-gray-300 ml-2">Analyzing your message...</span>
        </div>
      )}
    </div>
  );
}