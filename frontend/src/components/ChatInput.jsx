import React, { useRef, useEffect } from 'react';

const ChatInput = ({ input, setInput, onSubmit, isGenerating, onStop }) => {
  const textareaRef = useRef(null);

  useEffect(() => {
    if (textareaRef.current) {
      textareaRef.current.style.height = 'auto';
      textareaRef.current.style.height = `${Math.min(textareaRef.current.scrollHeight, 200)}px`;
    }
  }, [input]);

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      if (input.trim() && !isGenerating) {
        onSubmit(e);
      }
    }
  };

  return (
    <div className="relative w-full max-w-3xl mx-auto mb-6 px-4">
      <form
        onSubmit={onSubmit}
        className="relative flex items-end w-full p-1 bg-white border border-zinc-200 shadow-[0_2px_12px_rgba(0,0,0,0.04)] rounded-2xl focus-within:ring-2 focus-within:ring-zinc-200 focus-within:border-zinc-300 transition-all duration-200"
      >
        <textarea
          ref={textareaRef}
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Message PKOS..."
          className="w-full max-h-[200px] min-h-[44px] py-3 pl-4 pr-12 bg-transparent border-0 focus:ring-0 resize-none text-[15px] sm:text-base text-zinc-900 placeholder-zinc-400 outline-none overflow-y-auto"
          rows={1}
          disabled={isGenerating}
        />
        <div className="absolute right-2 bottom-2">
          {isGenerating ? (
            <button
              type="button"
              onClick={onStop}
              className="p-2 text-zinc-500 hover:text-zinc-800 transition-colors rounded-lg bg-zinc-100 hover:bg-zinc-200"
              aria-label="Stop generating"
            >
              <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="currentColor">
                <rect x="6" y="6" width="12" height="12" rx="2" />
              </svg>
            </button>
          ) : (
            <button
              type="submit"
              disabled={!input.trim()}
              className={`p-2 rounded-lg transition-all ${
                input.trim()
                  ? 'bg-zinc-900 text-white hover:bg-zinc-800 shadow-sm'
                  : 'bg-zinc-100 text-zinc-300 cursor-not-allowed'
              }`}
              aria-label="Send message"
            >
              <svg xmlns="http://www.w3.org/2000/svg" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M5 12h14" />
                <path d="m12 5 7 7-7 7" />
              </svg>
            </button>
          )}
        </div>
      </form>
      <div className="text-center mt-2">
        <span className="text-[11px] text-zinc-400">
          AI can make mistakes. Verify important information.
        </span>
      </div>
    </div>
  );
};

export default ChatInput;
