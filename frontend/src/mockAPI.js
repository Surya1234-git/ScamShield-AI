// Mock API Responses for Testing
// Use these to test the frontend without a backend

export const mockResponses = {
  text: {
    high_risk: {
      risk_score: 95,
      risk_level: 'HIGH',
      explanation: 'This message exhibits multiple characteristics of a phishing scam. It uses urgent language, asks for verification of account information, and contains a suspicious URL.',
      red_flags: [
        'Urgent language pressuring immediate action ("immediately")',
        'Request to verify sensitive account information',
        'Suspicious domain (newly registered)',
        'Generic greeting (not personalized)',
        'Threatening consequences (account blocked)',
        'Request to click external link',
        'Impersonation of legitimate bank'
      ],
      recommendations: [
        'DO NOT click the link - mark as spam and delete',
        'Contact your bank directly using the official number on your card',
        'Report to your bank\'s fraud department',
        'Enable two-factor authentication if not already active',
        'Check your bank statement for unauthorized transactions',
        'Never share OTP, password, or personal details via link'
      ]
    },
    medium_risk: {
      risk_score: 45,
      risk_level: 'MEDIUM',
      explanation: 'This message has some suspicious characteristics but may not be a scam. It requests information but lacks some typical scam indicators.',
      red_flags: [
        'Request for personal information',
        'Slightly urgent tone',
        'Generic greeting'
      ],
      recommendations: [
        'Verify sender identity through official channels',
        'Be cautious about sharing personal details',
        'Check official website or call directly to confirm'
      ]
    },
    low_risk: {
      risk_score: 15,
      risk_level: 'LOW',
      explanation: 'This message appears to be legitimate. It lacks common scam indicators and uses professional language.',
      red_flags: [],
      recommendations: [
        'This appears to be a legitimate message',
        'However, always verify important requests directly with the sender'
      ]
    }
  },
  
  url: {
    malicious: {
      risk_score: 88,
      risk_level: 'HIGH',
      explanation: 'This URL shows multiple warning signs of a phishing attempt. The domain mimics a legitimate service but is designed to deceive users.',
      red_flags: [
        'Domain registered less than 30 days ago',
        'Missing SSL certificate (not HTTPS)',
        'Registered with privacy proxy (hidden WHOIS)',
        'Similar to legitimate domain (typosquatting)',
        'Poor domain reputation'
      ],
      recommendations: [
        'Do not visit this URL',
        'Report to the legitimate service (e.g., Amazon, PayPal)',
        'Report to anti-phishing organizations',
        'Check your credit card for unauthorized charges',
        'Enable alerts on your accounts'
      ]
    },
    suspicious: {
      risk_score: 52,
      risk_level: 'MEDIUM',
      explanation: 'This URL has some characteristics that warrant caution, though it may not be definitively malicious.',
      red_flags: [
        'Recently registered domain',
        'Unusual URL structure',
        'Mixed reputation signals'
      ],
      recommendations: [
        'Proceed with caution',
        'Verify through official channels before entering credentials',
        'Check the site\'s security certificate'
      ]
    },
    safe: {
      risk_score: 8,
      risk_level: 'LOW',
      explanation: 'This URL appears to be safe. It has a legitimate domain, proper SSL certificate, and good reputation.',
      red_flags: [],
      recommendations: [
        'This appears to be a safe URL',
        'Always use strong passwords and enable 2FA for important accounts',
        'Keep browser and software updated'
      ]
    }
  },

  screenshot: {
    high_risk: {
      risk_score: 92,
      risk_level: 'HIGH',
      extracted_text: 'Your PayPal account has been locked. Verify your identity immediately at paypal-verify-now.com. Click here to unlock.',
      explanation: 'The screenshot shows a fake PayPal login page designed to steal user credentials. The URL is fraudulent and uses official PayPal branding.',
      red_flags: [
        'Fake PayPal login interface',
        'Fraudulent domain in button',
        'Urgency creating pressure',
        'Professional appearance designed to deceive',
        'Request for login credentials'
      ],
      recommendations: [
        'Do not enter any credentials',
        'Delete the message/page immediately',
        'Report to PayPal security team',
        'Check your PayPal account for unauthorized access',
        'Consider changing your password from a safe device'
      ]
    }
  },

  voice: {
    high_risk: {
      risk_score: 89,
      risk_level: 'HIGH',
      transcription: 'Hello, this is the IRS calling about your tax refund. Your account has been flagged. Press 1 to speak with an agent immediately. Your case number is 5429. Press 1 now.',
      explanation: 'This is a classic IRS scam. The IRS never calls taxpayers about unpaid taxes. The threatening language and urgency are manipulation tactics.',
      red_flags: [
        'Impersonation of government agency (IRS)',
        'Threat of legal action',
        'Demand for immediate action',
        'Vague case number for verification',
        'Threatens arrest or seizure',
        'Requests payment via wire transfer'
      ],
      recommendations: [
        'Hang up immediately - this is a scam',
        'Never provide personal information to unsolicited callers',
        'Report to FTC at reportfraud.ftc.gov',
        'Do not press any buttons or follow instructions',
        'If you owe taxes, contact IRS directly at irs.gov'
      ]
    }
  },

  chat: {
    phishing_question: {
      response: 'Phishing emails are fraudulent messages designed to trick you into revealing sensitive information. Here are key signs to watch for:\n\n1. **Urgent language** - "Your account will be closed!"\n2. **Suspicious links** - Hover over links to see the real URL\n3. **Generic greetings** - "Dear Customer" instead of your name\n4. **Grammar errors** - Professional companies proofread\n5. **Requests for credentials** - Banks never ask for passwords\n\nAlways verify by calling the company directly using the official number.'
    },
    scam_phrases: {
      response: 'Common scam phrases include:\n\n- "Verify your account immediately"\n- "Your account has been compromised"\n- "Congratulations! You\'ve won a prize"\n- "Confirm your password"\n- "Update your payment information"\n- "Unusual activity detected"\n- "Your package cannot be delivered"\n- "Tax refund waiting for you"\n\nIf a message uses urgent language and asks for personal info, it\'s likely a scam.'
    },
    otp_safety: {
      response: 'OTP (One-Time Password) sharing is NEVER safe:\n\n**NEVER share OTP for:**\n- Account verification\n- Payment confirmation\n- Login purposes\n\n**Only you should see your OTP.** If someone asks for it:\n1. They are trying to access YOUR account\n2. No legitimate service asks for OTP via phone/email\n3. Report this attempt to the service provider\n\nIf compromised, change your password immediately and enable 2FA.'
    }
  }
};

// Function to simulate API delay
export const simulateAPIDelay = (ms = 1500) => {
  return new Promise(resolve => setTimeout(resolve, ms));
};

// Mock API function for testing
export async function mockAnalyzeText(text) {
  await simulateAPIDelay();
  
  const lowerText = text.toLowerCase();
  
  if (lowerText.includes('bank') || lowerText.includes('verify') || lowerText.includes('immediately')) {
    return mockResponses.text.high_risk;
  } else if (lowerText.includes('confirm') || lowerText.includes('click')) {
    return mockResponses.text.medium_risk;
  } else {
    return mockResponses.text.low_risk;
  }
}

export async function mockAnalyzeURL(url) {
  await simulateAPIDelay();
  
  if (url.includes('fake') || url.includes('verify') || url.includes('confirm')) {
    return mockResponses.url.malicious;
  } else if (url.includes('.xyz') || url.includes('.tk')) {
    return mockResponses.url.suspicious;
  } else {
    return mockResponses.url.safe;
  }
}

export async function mockAnalyzeScreenshot(image) {
  await simulateAPIDelay();
  return mockResponses.screenshot.high_risk;
}

export async function mockAnalyzeVoice(audio) {
  await simulateAPIDelay();
  return mockResponses.voice.high_risk;
}

export async function mockChat(query) {
  await simulateAPIDelay(800);
  
  const lowerQuery = query.toLowerCase();
  
  if (lowerQuery.includes('phishing')) {
    return mockResponses.chat.phishing_question;
  } else if (lowerQuery.includes('scam') || lowerQuery.includes('phrase')) {
    return mockResponses.chat.scam_phrases;
  } else if (lowerQuery.includes('otp') || lowerQuery.includes('password')) {
    return mockResponses.chat.otp_safety;
  } else {
    return {
      response: 'I can help with questions about scams, phishing, security, and fraud detection. Ask me anything about staying safe online!'
    };
  }
}
