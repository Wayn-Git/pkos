import React, { useState } from "react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Check, Copy, Terminal, Download } from "lucide-react";
import clsx from "clsx";

interface CodeBlockProps {
  language?: string;
  value: string;
}

const CodeBlock: React.FC<CodeBlockProps> = ({ language, value }) => {
  const [copied, setCopied] = useState(false);

  const handleCopy = () => {
    navigator.clipboard.writeText(value);
    setCopied(true);
    setTimeout(() => setCopied(false), 1800);
  };

  return (
    <div className="my-4 rounded-2xl border border-[#222232] bg-[#0c0c12] overflow-hidden shadow-beautiful-sm">
      <div className="flex items-center justify-between px-4 py-2 border-b border-[#1c1c28] bg-[#12121a] text-xs text-jet">
        <div className="flex items-center gap-2 font-mono text-[11px] font-medium text-jet">
          <Terminal size={12} className="text-jet" />
          <span>{language || "code"}</span>
        </div>
        <button
          onClick={handleCopy}
          className="flex items-center gap-1.5 text-[11px] text-jet hover:text-platinum transition-colors py-1 px-2.5 rounded-lg hover:bg-[#1a1a26] active:scale-95 font-mono"
        >
          {copied ? (
            <>
              <Check size={12} className="text-emerald-400" />
              <span className="text-emerald-400 font-medium">Copied</span>
            </>
          ) : (
            <>
              <Copy size={12} />
              <span>Copy</span>
            </>
          )}
        </button>
      </div>
      <div className="p-4 overflow-x-auto text-xs font-mono leading-relaxed text-platinum bg-vampire">
        <pre className="m-0 bg-transparent p-0">
          <code>{value}</code>
        </pre>
      </div>
    </div>
  );
};

interface MarkdownRendererProps {
  content: string;
  className?: string;
}

export const MarkdownRenderer: React.FC<MarkdownRendererProps> = ({ content, className }) => {
  // Normalize pipe table formatting if compressed onto single line
  const cleanContent = React.useMemo(() => {
    if (!content) return "";
    return content.replace(/\|\s*\|\s*([^|\n]+)/g, "|\n| $1");
  }, [content]);

  return (
    <div className={clsx("markdown-content text-sm leading-relaxed text-platinum space-y-3", className)}>
      <ReactMarkdown
        remarkPlugins={[remarkGfm]}
        components={{
          // Headings
          h1: ({ node, ...props }) => (
            <h1 className="text-xl font-bold text-platinum mt-6 mb-3 pb-1 border-b border-[#222230]" {...props} />
          ),
          h2: ({ node, ...props }) => (
            <h2 className="text-lg font-semibold text-platinum mt-5 mb-2" {...props} />
          ),
          h3: ({ node, ...props }) => (
            <h3 className="text-base font-semibold text-platinum mt-4 mb-2" {...props} />
          ),
          h4: ({ node, ...props }) => (
            <h4 className="text-sm font-semibold text-platinum mt-3 mb-1" {...props} />
          ),

          // Paragraphs
          p: ({ node, ...props }) => <p className="my-2 leading-relaxed text-jet" {...props} />,

          // Lists
          ul: ({ node, ...props }) => <ul className="my-3 ml-5 list-disc space-y-1.5 text-jet" {...props} />,
          ol: ({ node, ...props }) => <ol className="my-3 ml-5 list-decimal space-y-1.5 text-jet" {...props} />,
          li: ({ node, ...props }) => <li className="leading-relaxed" {...props} />,

          // Blockquote
          blockquote: ({ node, ...props }) => (
            <blockquote
              className="my-3 border-l-2 border-jet bg-[#121218] px-4 py-2.5 rounded-r-xl italic text-jet shadow-sm"
              {...props}
            />
          ),

          // Horizontal rule
          hr: ({ node, ...props }) => <hr className="my-5 border-[#222230]" {...props} />,

          // Links & File Download Badges
          a: ({ node, href, children, ...props }) => {
            const isFileDownload = href?.includes("/api/files/download/");
            const targetUrl = href?.startsWith("/") ? `http://localhost:8000${href}` : href;

            if (isFileDownload) {
              return (
                <a
                  href={targetUrl}
                  download
                  className="inline-flex items-center gap-2 px-3.5 py-1.5 my-1 rounded-xl bg-jet/10 hover:bg-jet/20 active:scale-95 text-jet border border-jet/30 text-xs font-semibold transition-all shadow-beautiful-sm group"
                  target="_blank"
                  rel="noopener noreferrer"
                  {...props}
                >
                  <Download size={13} className="group-hover:translate-y-0.5 transition-transform" />
                  <span>{children}</span>
                </a>
              );
            }

            return (
              <a
                href={targetUrl}
                className="text-jet hover:text-orange-300 underline underline-offset-2 transition-colors font-medium"
                target="_blank"
                rel="noopener noreferrer"
                {...props}
              >
                {children}
              </a>
            );
          },

          // Tables (GFM)
          table: ({ node, ...props }) => (
            <div className="my-4 overflow-x-auto rounded-2xl border border-[#222232] bg-[#0c0c12] shadow-beautiful-sm">
              <table className="w-full text-left text-xs border-collapse" {...props} />
            </div>
          ),
          thead: ({ node, ...props }) => (
            <thead className="bg-[#12121a] border-b border-[#222232] text-platinum font-semibold uppercase tracking-wider text-[11px] font-mono" {...props} />
          ),
          tbody: ({ node, ...props }) => <tbody className="divide-y divide-[#181824]" {...props} />,
          tr: ({ node, ...props }) => (
            <tr className="hover:bg-[#14141e] transition-colors" {...props} />
          ),
          th: ({ node, ...props }) => <th className="px-4 py-3 font-semibold text-jet" {...props} />,
          td: ({ node, ...props }) => <td className="px-4 py-3 text-jet" {...props} />,

          // Code
          code({ node, className: codeClassName, children, ...props }: any) {
            const match = /language-(\w+)/.exec(codeClassName || "");
            const codeText = String(children).replace(/\n$/, "");
            const isInline = !codeClassName && !String(children).includes("\n");

            if (isInline) {
              return (
                <code
                  className="bg-[#181824] text-orange-300 px-1.5 py-0.5 rounded-md font-mono text-xs border border-[#28283c]"
                  {...props}
                >
                  {children}
                </code>
              );
            }

            return <CodeBlock language={match ? match[1] : undefined} value={codeText} />;
          },
        }}
      >
        {cleanContent}
      </ReactMarkdown>
    </div>
  );
};
