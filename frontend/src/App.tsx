import { useState, useRef, useEffect } from "react";
import { Send, Bot, User, Wrench, Loader2 } from "lucide-react";
import ReactMarkdown from "react-markdown";

export default function App() {
  const [messages, setMessages] = useState<{ role: string; content: string }[]>([]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [tools, setTools] = useState<any[]>([]);
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Fetch available tools on load
    fetch("http://localhost:8000/api/mcp/tools")
      .then((res) => res.json())
      .then((data) => setTools(data))
      .catch((err) => console.error("Failed to load tools", err));
  }, []);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  const sendMessage = async () => {
    if (!input.trim() || isLoading) return;
    
    const newMsgs = [...messages, { role: "user", content: input }];
    setMessages(newMsgs);
    setInput("");
    setIsLoading(true);

    try {
      const res = await fetch("http://localhost:8000/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: newMsgs }),
      });
      const data = await res.json();
      setMessages([...newMsgs, { role: "assistant", content: data.reply }]);
    } catch (e) {
      setMessages([...newMsgs, { role: "assistant", content: "Error connecting to server." }]);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="flex h-screen bg-neutral-900 text-neutral-100 font-sans">
      {/* Sidebar: MCP Tools */}
      <div className="w-64 bg-neutral-950 border-r border-neutral-800 flex flex-col">
        <div className="p-4 border-b border-neutral-800 font-bold text-lg flex items-center gap-2">
          <Wrench size={18} /> MCP Hub
        </div>
        <div className="flex-1 overflow-y-auto p-4 space-y-2 text-sm">
          {tools.length === 0 ? (
            <div className="text-neutral-500 italic">No tools connected. Update .env and restart backend.</div>
          ) : (
            tools.map((t, i) => (
              <div key={i} className="bg-neutral-900 p-2 rounded border border-neutral-800">
                <div className="font-mono text-xs text-blue-400">{t.function.name}</div>
                <div className="text-neutral-400 text-xs mt-1 truncate">{t.function.description}</div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col">
        {/* Header */}
        <div className="h-14 border-b border-neutral-800 flex items-center px-6">
          <h1 className="font-semibold">PKOS Chat</h1>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-6 space-y-6" ref={scrollRef}>
          {messages.length === 0 && (
            <div className="h-full flex items-center justify-center text-neutral-500 flex-col gap-2">
              <Bot size={48} className="opacity-20" />
              <p>I am your PKOS Agent. What can I automate for you today?</p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={i} className={`flex gap-4 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
              {m.role === "assistant" && (
                <div className="w-8 h-8 rounded bg-blue-600/20 text-blue-400 flex items-center justify-center shrink-0">
                  <Bot size={18} />
                </div>
              )}
              <div className={`max-w-[75%] rounded-xl p-4 ${m.role === "user" ? "bg-blue-600 text-white" : "bg-neutral-800 text-neutral-200"}`}>
                <div className="prose prose-invert prose-sm">
                  <ReactMarkdown>{m.content}</ReactMarkdown>
                </div>
              </div>
            </div>
          ))}
          {isLoading && (
            <div className="flex gap-4 justify-start">
              <div className="w-8 h-8 rounded bg-blue-600/20 text-blue-400 flex items-center justify-center shrink-0">
                <Loader2 size={18} className="animate-spin" />
              </div>
            </div>
          )}
        </div>

        {/* Input Area */}
        <div className="p-4 border-t border-neutral-800">
          <div className="max-w-4xl mx-auto relative flex items-center">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && sendMessage()}
              placeholder="Message your agent..."
              className="w-full bg-neutral-800 border border-neutral-700 rounded-full py-3 pl-5 pr-12 text-sm focus:outline-none focus:border-blue-500 transition-colors"
            />
            <button 
              onClick={sendMessage}
              disabled={!input.trim() || isLoading}
              className="absolute right-2 p-2 rounded-full bg-blue-600 hover:bg-blue-500 disabled:opacity-50 disabled:hover:bg-blue-600 transition-colors text-white"
            >
              <Send size={16} />
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
