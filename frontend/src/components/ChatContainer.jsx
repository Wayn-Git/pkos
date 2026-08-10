import React, { useRef, useEffect, useState } from 'react';
import ChatMessage from './ChatMessage';

const ChatContainer = ({ messages, isGenerating }) => {
  const bottomRef = useRef(null);
  const containerRef = useRef(null);
  const [userHasScrolledUp, setUserHasScrolledUp] = useState(false);

  // Handle scroll events to detect if user has scrolled up
  useEffect(() => {
    const handleScroll = () => {
      if (!containerRef.current) return;
      const { scrollTop, scrollHeight, clientHeight } = containerRef.current;
      // If we are at the bottom (with a small 50px buffer)
      const isAtBottom = scrollHeight - scrollTop - clientHeight < 50;
      setUserHasScrolledUp(!isAtBottom);
    };

    const container = containerRef.current;
    if (container) {
      container.addEventListener('scroll', handleScroll, { passive: true });
    }
    return () => {
      if (container) {
        container.removeEventListener('scroll', handleScroll);
      }
    };
  }, []);

  // Auto-scroll to bottom if not manually scrolled up
  useEffect(() => {
    if (!userHasScrolledUp && bottomRef.current) {
      bottomRef.current.scrollIntoView({ behavior: 'auto' }); // Use auto for snappy updates during streaming
    }
  }, [messages, isGenerating, userHasScrolledUp]);

  return (
    <div ref={containerRef} className="flex-1 overflow-y-auto w-full pt-10 pb-6 px-4">
      <div className="max-w-3xl mx-auto w-full">
        {messages.length === 0 ? (
          <div className="h-full flex flex-col items-center justify-center mt-32 mb-10 animate-fade-in-up">
            <div className="w-16 h-16 bg-zinc-100 rounded-2xl flex items-center justify-center mb-6 shadow-sm">
              <svg xmlns="http://www.w3.org/2000/svg" width="32" height="32" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" className="text-zinc-700">
                <path d="M12 8V4H8" />
                <rect width="16" height="12" x="4" y="8" rx="2" />
                <path d="M2 14h2" />
                <path d="M20 14h2" />
                <path d="M15 13v2" />
                <path d="M9 13v2" />
              </svg>
            </div>
            <h1 className="text-2xl sm:text-3xl font-semibold text-zinc-900 mb-3 tracking-tight text-center">
              Good evening
            </h1>
            <p className="text-zinc-500 text-base sm:text-lg text-center max-w-md">
              How can I help you today?
            </p>
          </div>
        ) : (
          <div className="flex flex-col">
            {messages.map((msg, index) => (
              <ChatMessage 
                key={index} 
                role={msg.role} 
                content={msg.content} 
                isStreaming={isGenerating && index === messages.length - 1 && msg.role === 'assistant'} 
              />
            ))}
            <div ref={bottomRef} className="h-10" />
          </div>
        )}
      </div>
    </div>
  );
};

export default ChatContainer;
