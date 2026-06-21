import React from 'react';

export default function RiskGauge({ score }) {
  const getColor = (value) => {
    if (value >= 70) return 'from-red-500 to-red-600';
    if (value >= 30) return 'from-yellow-500 to-yellow-600';
    return 'from-emerald-500 to-emerald-600';
  };

  const getGaugeColor = (value) => {
    if (value >= 70) return '#ef4444';
    if (value >= 30) return '#eab308';
    return '#10b981';
  };

  const rotation = (score / 100) * 180 - 90;

  return (
    <div className="flex flex-col items-center gap-4">
      <div className="relative w-32 h-32">
        {/* Background Arc */}
        <svg className="w-full h-full" viewBox="0 0 120 120">
          {/* Base arc */}
          <defs>
            <linearGradient id="arcGradient" x1="0%" y1="0%" x2="100%" y2="100%">
              <stop offset="0%" stopColor="#ef4444" />
              <stop offset="50%" stopColor="#eab308" />
              <stop offset="100%" stopColor="#10b981" />
            </linearGradient>
          </defs>
          
          {/* Background circle */}
          <circle cx="60" cy="60" r="50" fill="none" stroke="#334155" strokeWidth="8" />
          
          {/* Gradient arc */}
          <circle
            cx="60"
            cy="60"
            r="50"
            fill="none"
            stroke="url(#arcGradient)"
            strokeWidth="8"
            strokeDasharray={`${(score / 100) * 314.159} 314.159`}
            strokeLinecap="round"
            style={{
              transform: 'rotate(-90deg)',
              transformOrigin: '60px 60px',
              transition: 'stroke-dasharray 0.5s ease'
            }}
          />
          
          {/* Center circle */}
          <circle cx="60" cy="60" r="35" fill="#1e293b" stroke="#334155" strokeWidth="2" />
          
          {/* Score text */}
          <text
            x="60"
            y="65"
            textAnchor="middle"
            className="font-bold text-2xl"
            fill="#ffffff"
            style={{ pointerEvents: 'none' }}
          >
            {Math.round(score)}%
          </text>
        </svg>
      </div>

      {/* Risk Level Label */}
      <div className="text-center">
        <p className="text-xs text-slate-400 mb-1">Risk Level</p>
        <p className={`text-sm font-bold ${
          score >= 70 ? 'text-red-400' : score >= 30 ? 'text-yellow-400' : 'text-emerald-400'
        }`}>
          {score >= 70 ? '🚨 HIGH' : score >= 30 ? '⚠️ MEDIUM' : '✅ LOW'}
        </p>
      </div>
    </div>
  );
}
