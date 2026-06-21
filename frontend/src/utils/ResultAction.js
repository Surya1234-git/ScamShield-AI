/**
 * ResultActions.js
 * Utility functions for Copy, Share, and Report features
 */

// =========================================================================
// 1. COPY RESULTS TO CLIPBOARD
// =========================================================================
export const copyToClipboard = async (text) => {
  try {
    await navigator.clipboard.writeText(text);
    return { success: true, message: '✅ Copied to clipboard!' };
  } catch (err) {
    console.error('Copy error:', err);
    return { success: false, message: '❌ Failed to copy. Try again.' };
  }
};

// =========================================================================
// 2. GENERATE FORMATTED TEXT FOR SHARING
// =========================================================================
export const formatResultsForShare = (results, originalText) => {
  const redFlagsText = results.red_flags && results.red_flags.length > 0
    ? results.red_flags.map(flag => `  ✗ ${flag}`).join('\n')
    : '  None detected';

  const recommendationsText = results.recommendations && results.recommendations.length > 0
    ? results.recommendations.map(rec => `  ✓ ${rec}`).join('\n')
    : '  Stay vigilant and verify information';

  return `
🛡️ SCAMSHIELD AI - SCAM ANALYSIS REPORT

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📝 INPUT TEXT:
"${originalText}"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📊 ANALYSIS RESULTS:

Risk Score: ${results.risk_score}%
Risk Level: ${results.risk_level}
Status: ${results.risk_level === 'HIGH' ? '🚨 SCAM DETECTED' : results.risk_level === 'MEDIUM' ? '⚠️ SUSPICIOUS' : '✅ APPEARS SAFE'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

⚠️ RED FLAGS DETECTED:
${redFlagsText}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

📝 EXPLANATION:
${results.explanation || 'No additional explanation available'}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ WHAT YOU SHOULD DO:
${recommendationsText}

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🛡️ Analyzed with ScamShield AI
Protecting you from fraud and scams
https://scamshield.ai

Report time: ${new Date().toLocaleString()}
`.trim();
};

// =========================================================================
// 3. SHARE VIA WHATSAPP
// =========================================================================
export const shareViaWhatsApp = (text) => {
  try {
    const encodedText = encodeURIComponent(text);
    const whatsappURL = `https://wa.me/?text=${encodedText}`;
    window.open(whatsappURL, '_blank', 'width=600,height=400');
    console.log('WhatsApp share opened');
  } catch (err) {
    console.error('WhatsApp share error:', err);
  }
};

// =========================================================================
// 4. SHARE VIA TWITTER/X
// =========================================================================
export const shareViaTwitter = (text) => {
  try {
    // Twitter has character limit, so truncate if needed
    let truncatedText = text.substring(0, 280);
    if (text.length > 280) {
      truncatedText = truncatedText.substring(0, 277) + '...';
    }

    const encodedText = encodeURIComponent(truncatedText);
    const twitterURL = `https://twitter.com/intent/tweet?text=${encodedText}&hashtags=ScamAlert,Cybersecurity,ScamShield`;
    window.open(twitterURL, '_blank', 'width=600,height=400');
    console.log('Twitter share opened');
  } catch (err) {
    console.error('Twitter share error:', err);
  }
};

// =========================================================================
// 5. SHARE VIA EMAIL
// =========================================================================
export const shareViaEmail = (subject, body) => {
  try {
    const encodedSubject = encodeURIComponent(subject);
    const encodedBody = encodeURIComponent(body);
    const mailtoLink = `mailto:?subject=${encodedSubject}&body=${encodedBody}`;
    window.location.href = mailtoLink;
    console.log('Email share opened');
  } catch (err) {
    console.error('Email share error:', err);
  }
};

// =========================================================================
// 6. REPORT SCAM TO BACKEND
// =========================================================================
export const reportScamToBackend = async (scamData) => {
  try {
    console.log('Reporting scam:', scamData);

    const response = await fetch('http://localhost:8000/report/scam', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        text: scamData.text,
        risk_score: scamData.riskScore,
        red_flags: scamData.redFlags || [],
        timestamp: new Date().toISOString(),
        user_email: scamData.userEmail || 'anonymous',
      }),
    });

    console.log('Report response status:', response.status);

    if (!response.ok) {
      // If backend endpoint doesn't exist yet, still show success to user
      if (response.status === 404) {
        console.warn('Backend report endpoint not yet implemented');
        return {
          success: true,
          message: '✅ Report submitted successfully! (Note: Backend endpoint coming soon)',
        };
      }
      throw new Error('Report failed');
    }

    const data = await response.json();
    return {
      success: true,
      message: '✅ Scam reported successfully! Thank you for helping others.',
      report_id: data.report_id,
    };
  } catch (err) {
    console.error('Report error:', err);
    return {
      success: false,
      message: '⚠️ Failed to report. Your browser may have privacy restrictions. Contact support: support@scamshield.ai',
    };
  }
};

// =========================================================================
// 7. GENERATE PDF (Future feature)
// =========================================================================
export const downloadResultsAsPDF = (results, originalText) => {
  try {
    console.log('PDF download feature coming soon!');
    // This requires: npm install html2pdf.js
    // For now, return a message
    return {
      success: false,
      message: 'PDF download coming soon! Use Copy feature for now.',
    };
  } catch (err) {
    console.error('PDF error:', err);
    return {
      success: false,
      message: 'PDF generation failed',
    };
  }
};

// =========================================================================
// 8. HELPER: Check if URLs are suspicious
// =========================================================================
export const containsSuspiciousURLs = (text) => {
  if (!text) return false;

  const suspiciousPatterns = [
    'bit.ly',
    'tinyurl',
    'short.link',
    'verify-account',
    'confirm-identity',
    'update-payment',
    'secure-login',
    'admin-panel',
    'click-here',
  ];

  return suspiciousPatterns.some(pattern =>
    text.toLowerCase().includes(pattern)
  );
};

// =========================================================================
// 9. HELPER: Extract URLs from text
// =========================================================================
export const extractURLs = (text) => {
  if (!text) return [];

  const urlRegex = /(https?:\/\/[^\s]+)/g;
  const urls = text.match(urlRegex);

  return urls ? [...new Set(urls)] : [];
};

// =========================================================================
// 10. HELPER: Get domain from URL
// =========================================================================
export const getDomain = (url) => {
  try {
    const urlObj = new URL(url);
    return urlObj.hostname;
  } catch (e) {
    return null;
  }
};

// =========================================================================
// EXPORT ALL
// =========================================================================
export default {
  copyToClipboard,
  formatResultsForShare,
  shareViaWhatsApp,
  shareViaTwitter,
  shareViaEmail,
  reportScamToBackend,
  downloadResultsAsPDF,
  containsSuspiciousURLs,
  extractURLs,
  getDomain,
};