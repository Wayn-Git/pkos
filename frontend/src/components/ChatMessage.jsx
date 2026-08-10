import React from 'react';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import TypingIndicator from './TypingIndicator';

const ChatMessage = ({ role, content, isStreaming }) => {
  const isUser = role === 'user';

  return (
    <div className={`py-6 flex gap-4 md:gap-6 animate-fade-in-up ${isUser ? '' : ''}`}>
      <div className="flex-shrink-0 mt-0.5">
        <div className={`w-8 h-8 sm:w-9 sm:h-9 flex items-center justify-center rounded-lg ${
          isUser ? 'bg-zinc-100 text-zinc-500' : 'bg-zinc-800 text-white'
        }`}>
          {isUser ? (
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M19 21v-2a4 4 0 0 0-4-4H9a4 4 0 0 0-4 4v2" />
              <circle cx="12" cy="7" r="4" />
            </svg>
          ) : (
            <svg xmlns="http://www.w3.org/2000/svg" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 8V4H8" />
              <rect width="16" height="12" x="4" y="8" rx="2" />
              <path d="M2 14h2" />
              <path d="M20 14h2" />
              <path d="M15 13v2" />
              <path d="M9 13v2" />
            </svg>
          )}
        </div>
      </div>
      
      <div className="flex-1 min-w-0 pt-1">
        <div className="text-zinc-900 text-[15px] sm:text-base">
          <div className="prose prose-zinc prose-p:leading-7 prose-p:sm:leading-8 prose-pre:bg-zinc-800 prose-pre:text-zinc-100 prose-code:text-zinc-800 prose-code:bg-zinc-100 prose-code:px-1.5 prose-code:py-0.5 prose-code:rounded-md max-w-none">
            <ReactMarkdown 
              remarkPlugins={[remarkGfm]}
              components={{
                table: ({node, ...props}) => <div className="overflow-x-auto my-6 border border-zinc-200 rounded-lg"><table className="w-full text-left text-sm" {...props} /></div>,
                th: ({node, ...props}) => <th className="bg-zinc-50 border-b border-zinc-200 px-4 py-3 font-semibold text-zinc-900" {...props} />,
                td: ({node, ...props}) => <td className="border-b border-zinc-100 px-4 py-3 text-zinc-700" {...props} />,
                h1: ({node, ...props}) => <h1 className="text-2xl font-bold mt-8 mb-4 tracking-tight" {...props} />,
                h2: ({node, ...props}) => <h2 className="text-xl font-semibold mt-8 mb-4 tracking-tight" {...props} />,
                h3: ({node, ...props}) => <h3 className="text-lg font-medium mt-6 mb-3" {...props} />,
                ul: ({node, ...props}) => <ul className="list-disc pl-5 my-4 space-y-2 marker:text-zinc-400" {...props} />,
                ol: ({node, ...props}) => <ol className="list-decimal pl-5 my-4 space-y-2 marker:text-zinc-400" {...props} />,
                li: ({node, ...props}) => <li className="pl-1" {...props} />,
                a: ({node, ...props}) => <a className="text-blue-600 hover:text-blue-800 underline decoration-blue-200 hover:decoration-blue-600 underline-offset-4 transition-colors" {...props} />,
                strong: ({node, ...props}) => <strong className="font-semibold text-zinc-900" {...props} />
              }}
            >
              {content}
            </ReactMarkdown>
          </div>
          {isStreaming && <TypingIndicator />}
        </div>
      </div>
    </div>
  );
};

export default ChatMessage;
