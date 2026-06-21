import React, { useState } from 'react';
import { Shield, MessageSquare } from 'lucide-react';
import TextAnalyzer from './components/TextAnalyzer';
import URLAnalyzer from './components/URLAnalyzer';
import ScreenshotAnalyzer from './components/ScreenshotAnalyzer';
import VoiceAnalyzer from './components/VoiceAnalyzer';
import ChatBot from "./components/ChatBot";  // ✅ CORRECT
import ResultsDisplay from './components/ResultsDisplay';
import Header from './components/Header';
import FloatingChat from './components/FloatingChat';


export default function App() {
  const [activeTab, setActiveTab] = useState('text');
  const [analysisResult, setAnalysisResult] = useState(null);
  const [isLoading, setIsLoading] = useState(false);
  const [showChat, setShowChat] = useState(false);
  const [chatMessages, setChatMessages] = useState([]);
const API_BASE_URL = 'http://localhost:8000';

  const handleAnalysis = async (data) => {
    setIsLoading(true);
    try {
      const endpoint = `/analyze/${activeTab}`;
      const response = await fetch(`${API_BASE_URL}${endpoint}`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(data),
      });
      const result = await response.json();
      setAnalysisResult(result);
      
      // Scroll to results
      setTimeout(() => {
        document.getElementById('results')?.scrollIntoView({ behavior: 'smooth' });
      }, 100);
    } catch (error) {
      console.error('Analysis error:', error);
      setAnalysisResult({
        error: 'Failed to analyze. Please try again.',
        risk_score: 0,
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleChatMessage = async (message) => {
    // Add user message
    setChatMessages(prev => [...prev, { role: 'user', content: message }]);

    try {
      const response = await fetch(`${API_BASE_URL}/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ query: message }),
      });
      const data = await response.json();
      
      // Add bot response
      setChatMessages(prev => [...prev, { role: 'assistant', content: data.response }]);
    } catch (error) {
      setChatMessages(prev => [...prev, { 
        role: 'assistant', 
        content: 'Sorry, I could not process that. Please try again.' 
      }]);
    }
  };

  const tabs = [
    { id: 'text', label: 'Text Message', icon: '📝' },
    { id: 'url', label: 'URL Scanner', icon: '🔗' },
    { id: 'screenshot', label: 'Screenshot', icon: '📸' },
    { id: 'voice', label: 'Voice Call', icon: '🎙️' },
    { id: 'chat', label: 'Chat', icon: '💬' },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-900 via-indigo-900 to-slate-900">
      <Header />
      
      <main className="max-w-6xl mx-auto px-4 py-8">
        {/* Tab Navigation */}
        <div className="flex gap-3 mb-8 overflow-x-auto pb-2 scrollbar-hide">
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => {
                setActiveTab(tab.id);
                setAnalysisResult(null);
              }}
              className={`px-6 py-3 rounded-lg font-semibold whitespace-nowrap transition-all ${
                activeTab === tab.id
                  ? 'bg-indigo-600 text-white shadow-lg shadow-indigo-600/50'
                  : 'bg-slate-800 text-slate-300 hover:bg-slate-700'
              }`}
            >
              <span className="mr-2">{tab.icon}</span>
              {tab.label}
            </button>
          ))}
        </div>

        {/* Content Area */}
        <div className="bg-slate-800 rounded-xl shadow-2xl border border-slate-700 p-8 mb-8">
          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <div className="inline-block mb-4">
                  <div className="w-12 h-12 border-4 border-indigo-600 border-t-transparent rounded-full animate-spin"></div>
                </div>
                <p className="text-slate-300">Analyzing your content...</p>
              </div>
            </div>
          )}

          {!isLoading && (
            <>
              {activeTab === 'text' && <TextAnalyzer onAnalyze={handleAnalysis} />}
              {activeTab === 'url' && <URLAnalyzer onAnalyze={handleAnalysis} />}
              {activeTab === 'screenshot' && <ScreenshotAnalyzer onAnalyze={handleAnalysis} />}
              {activeTab === 'voice' && <VoiceAnalyzer onAnalyze={handleAnalysis} />}
              {activeTab === 'chat' && <ChatBot onSendMessage={handleChatMessage} messages={chatMessages} />}
            </>
          )}
        </div>

        {/* Results Display */}
        {analysisResult && !isLoading && (
          <div id="results">
            <ResultsDisplay result={analysisResult} />
          </div>
        )}
      </main>

      {/* Floating Chat Widget */}
      <FloatingChat 
        isOpen={showChat} 
        onToggle={() => setShowChat(!showChat)}
        onSendMessage={handleChatMessage}
        messages={chatMessages}
      />
    </div>
  );
}
