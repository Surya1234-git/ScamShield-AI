import React from 'react';

export default function LoadingSpinner() {
  return (
    <div className="flex items-center justify-center gap-2">
      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce"></div>
      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce delay-100"></div>
      <div className="w-2 h-2 bg-purple-400 rounded-full animate-bounce delay-200"></div>
      <span className="text-gray-300">Loading...</span>
    </div>
  );
}