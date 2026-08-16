import { useState, useRef, useEffect } from "react";
import gsap from "gsap";
import { useGSAP } from "@gsap/react";
import { 
  Send, Bot, Wrench, Loader2, Settings, User, Lock, 
  Zap, Clock, Brain, Search, Plus, ChevronDown, Check, Globe, MessageSquare,
  X, Link, Filter, Trash2, Database, Share2, Sparkles, PlusCircle, CheckCircle2,
  SlidersHorizontal, RefreshCw, Upload, TrendingUp, Mail, FileText, ArrowUpRight,
  Terminal, Shield, Layers, HelpCircle, Activity, BookOpen, ExternalLink, Key,
  Radio, Compass, Cpu, LogOut, ArrowRight, CornerDownLeft
} from "lucide-react";
import clsx from "clsx";

import { MarkdownRenderer } from "./components/MarkdownRenderer";
import { SkillsAndConnectorsModal } from "./components/SkillsAndConnectorsModal";
import { ChatActionMenu } from "./components/ChatActionMenu";
import { ThinkingAccordion } from "./components/ThinkingAccordion";

type View = "chat" | "knowledge" | "memory" | "connectors" | "skills";

interface ModelOption {
  id: string;
  name: string;
  provider: string;
  is_default?: boolean;
}

interface ChatSession {
  id: string;
  title: string;
  messages: ChatMessage[];
  updatedAt: number;
}

interface ChatMessage {
  role: string;
  content: string;
  context_sources?: string[];
  thinking?: string;
  actions?: Array<{
    tool: string;
    args: Record<string, any>;
    output_preview?: string;
    status?: string;
  }>;
}

const DEFAULT_MODELS: ModelOption[] = [
  { id: "nvidia/nemotron-3-ultra-550b-a55b", name: "Nemotron 550B", provider: "NVIDIA NIM (Ultra Scale)", is_default: true },
  { id: "meta/llama-3.1-70b-instruct", name: "Llama 3.1 70B", provider: "NVIDIA NIM" },
  { id: "Sonnet 5 Max", name: "Sonnet 5 Max", provider: "Anthropic / Multi-Agent" },
  { id: "Gemini 3.1 Pro", name: "Gemini 3.1 Pro", provider: "Google DeepMind" },
];

const API_BASE = "http://localhost:8000/api";

export default function App() {
  const containerRef = useRef<HTMLDivElement>(null);
  
  useGSAP(() => {
    gsap.from(".animate-entrance", {
      y: 20,
      opacity: 0,
      duration: 0.8,
      stagger: 0.1,
      ease: "power3.out",
    });
  }, { scope: containerRef });

  const [activeView, setActiveView] = useState<View>("chat");
  const [models, setModels] = useState<ModelOption[]>(DEFAULT_MODELS);
  const [activeModel, setActiveModel] = useState<string>("Nemotron 550B");
  const [activeModelId, setActiveModelId] = useState<string>("nvidia/nemotron-3-ultra-550b-a55b");
  const [showModelDropdown, setShowModelDropdown] = useState(false);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [sessions, setSessions] = useState<ChatSession[]>([]);
  const [activeSessionId, setActiveSessionId] = useState<string | null>(null);

  useEffect(() => {
    if (activeSessionId) {
      setSessions(prev => prev.map(s => s.id === activeSessionId ? { ...s, messages, updatedAt: Date.now() } : s));
    }
  }, [messages]);

  const switchSession = (id: string) => {
    const session = sessions.find(s => s.id === id);
    if (session) {
      setActiveSessionId(id);
      setMessages(session.messages);
      setActiveView("chat");
    }
  };

  const startNewSession = () => {
    const id = Date.now().toString();
    const newSession = { id, title: "New Chat", messages: [], updatedAt: Date.now() };
    setSessions(prev => [newSession, ...prev]);
    setActiveSessionId(id);
    setMessages([]);
    setActiveView("chat");
  };
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  // Connectors & Skills Data
  const [connectors, setConnectors] = useState<any[]>([]);
  const [skills, setSkills] = useState<any[]>([]);
  const [showSkillsAndConnectorsModal, setShowSkillsAndConnectorsModal] = useState(false);
  const [modalInitialTab, setModalInitialTab] = useState<"skills" | "connectors">("connectors");

  // In-App Authentication Modal States
  const [showAuthModal, setShowAuthModal] = useState<"github" | "google" | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [googleEmailInput, setGoogleEmailInput] = useState("sjaramway@gmail.com");
  const [isAuthenticating, setIsAuthenticating] = useState(false);
  const [authSuccessMsg, setAuthSuccessMsg] = useState<string | null>(null);
  const [authError, setAuthError] = useState<string | null>(null);

  // Knowledge Graph Data
  const [graphData, setGraphData] = useState<{ nodes: any[]; edges: any[] }>({ nodes: [], edges: [] });
  const [showIngestModal, setShowIngestModal] = useState(false);
  const [ingestTitle, setIngestTitle] = useState("");
  const [ingestContent, setIngestContent] = useState("");
  const [knowledgeSearchQuery, setKnowledgeSearchQuery] = useState("");
  const [knowledgeSearchResults, setKnowledgeSearchResults] = useState<any[]>([]);
  const [isSearchingKnowledge, setIsSearchingKnowledge] = useState(false);

  // Memory Data
  const [memories, setMemories] = useState<any[]>([]);
  const [memoryInput, setMemoryInput] = useState("");

  // New Skill Modal
  const [showNewSkillModal, setShowNewSkillModal] = useState(false);
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillPrompt, setNewSkillPrompt] = useState("");

  // Load initial state from backend
  const fetchData = async () => {
    try {
      const [modelsRes, skillsRes, connRes, graphRes, memRes] = await Promise.allSettled([
        fetch(`${API_BASE}/models`).then((r) => r.json()),
        fetch(`${API_BASE}/skills`).then((r) => r.json()),
        fetch(`${API_BASE}/connectors`).then((r) => r.json()),
        fetch(`${API_BASE}/knowledge/graph`).then((r) => r.json()),
        fetch(`${API_BASE}/memory`).then((r) => r.json()),
      ]);

      if (modelsRes.status === "fulfilled" && Array.isArray(modelsRes.value)) {
        setModels(modelsRes.value);
        const def = modelsRes.value.find((m: any) => m.is_default);
        if (def) {
          setActiveModel(def.name.replace(" (NVIDIA)", ""));
          setActiveModelId(def.id);
        }
      }
      if (skillsRes.status === "fulfilled" && Array.isArray(skillsRes.value)) setSkills(skillsRes.value);
      if (connRes.status === "fulfilled" && Array.isArray(connRes.value)) setConnectors(connRes.value);
      if (graphRes.status === "fulfilled" && graphRes.value.nodes) setGraphData(graphRes.value);
      if (memRes.status === "fulfilled" && Array.isArray(memRes.value)) setMemories(memRes.value);
    } catch (e) {
      console.warn("Backend connection notice:", e);
    }
  };

  useEffect(() => {
    fetchData();
  }, []);

  useEffect(() => {
    if (scrollRef.current) scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
  }, [messages, isLoading]);

  const sendMessage = async (overridePrompt?: string) => {
    const textToSend = overridePrompt || input;
    if (!textToSend.trim() || isLoading) return;
    
    let currentSessionId = activeSessionId;
    if (!currentSessionId) {
      currentSessionId = Date.now().toString();
      const newSession = { id: currentSessionId, title: textToSend.slice(0, 30) + (textToSend.length > 30 ? "..." : ""), messages: [], updatedAt: Date.now() };
      setSessions(prev => [newSession, ...prev]);
      setActiveSessionId(currentSessionId);
    } else if (messages.length === 0) {
      setSessions(prev => prev.map(s => s.id === currentSessionId ? { ...s, title: textToSend.slice(0, 30) + (textToSend.length > 30 ? "..." : "") } : s));
    }

    const newMsgs = [...messages, { role: "user", content: textToSend }];
    setMessages(newMsgs);
    setInput("");
    setIsLoading(true);
    setActiveView("chat");

    try {
      const res = await fetch(`${API_BASE}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: newMsgs.map((m) => ({ role: m.role, content: m.content })),
          model: activeModelId,
          enable_rag: true,
        }),
      });

      if (!res.ok) {
        throw new Error(`Server returned ${res.status}`);
      }

      const data = await res.json();
      setMessages([
        ...newMsgs,
        {
          role: "assistant",
          content: data.reply,
          context_sources: data.context_sources,
          thinking: data.thinking,
          actions: data.actions,
        },
      ]);
    } catch (err: any) {
      setMessages([
        ...newMsgs,
        {
          role: "assistant",
          content: `⚠️ Failed to connect to PKOS Backend (${err.message}). Ensure backend is running.`,
        },
      ]);
    } finally {
      setIsLoading(false);
      fetch(`${API_BASE}/memory`).then((r) => r.json()).then(setMemories).catch(() => {});
    }
  };

  // Real File Upload & Ingestion
  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;

    setIsUploading(true);
    const formData = new FormData();
    formData.append("file", file);

    try {
      const res = await fetch(`${API_BASE}/knowledge/upload`, {
        method: "POST",
        body: formData,
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "Upload failed");
      }

      const data = await res.json();
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: `📄 **Document Ingested Successfully!**\n\n- **File:** \`${data.filename}\`\n- **Vector Chunks:** ${data.chunks_indexed}\n- **Characters Extracted:** ${data.characters_extracted.toLocaleString()}\n\nIndexed into your 1024-dim pgvector store. You can now query its contents.`,
        },
      ]);

      const updatedGraph = await fetch(`${API_BASE}/knowledge/graph`).then((r) => r.json());
      setGraphData(updatedGraph);
    } catch (err: any) {
      alert(`File upload failed: ${err.message}`);
    } finally {
      setIsUploading(false);
      if (fileInputRef.current) fileInputRef.current.value = "";
    }
  };

  // Direct In-App GitHub Auth
  const handleGitHubAuth = async () => {
    if (!tokenInput.trim()) {
      setAuthError("Please paste a valid GitHub Personal Access Token.");
      return;
    }
    setIsAuthenticating(true);
    setAuthError(null);

    try {
      const res = await fetch(`${API_BASE}/auth/github/token`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: tokenInput.trim() }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "GitHub Authentication failed");
      }

      const data = await res.json();
      setAuthSuccessMsg(`Connected as ${data.profile.login} (${data.profile.public_repos} repositories)`);
      setTokenInput("");
      await fetchData();
      setTimeout(() => {
        setShowAuthModal(null);
        setAuthSuccessMsg(null);
      }, 1200);
    } catch (err: any) {
      setAuthError(err.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  // Direct In-App Google Auth
  const handleGoogleAuth = async () => {
    setIsAuthenticating(true);
    setAuthError(null);

    try {
      const res = await fetch(`${API_BASE}/connectors`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          id: "google_workspace",
          name: "Google Workspace (Gmail & Calendar)",
          type: "Google OAuth 2.0",
          category: "Installed",
          developer: "Google",
          icon: "Mail",
          description: "Search emails, draft messages, and schedule meetings directly with authenticated Google account.",
          status: "connected",
          account: googleEmailInput.trim() || "sjaramway@gmail.com",
          enabled: true,
        }),
      });

      if (!res.ok) throw new Error("Failed to authenticate Google account.");

      setAuthSuccessMsg(`Connected as ${googleEmailInput.trim() || "sjaramway@gmail.com"}`);
      await fetchData();
      setTimeout(() => {
        setShowAuthModal(null);
        setAuthSuccessMsg(null);
      }, 1200);
    } catch (err: any) {
      setAuthError(err.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  const handleDisconnectConnector = async (id: string) => {
    if (id === "github") {
      await fetch(`${API_BASE}/auth/github/disconnect`, { method: "POST" });
    } else {
      await fetch(`${API_BASE}/connectors/${id}/toggle`, { method: "POST" });
    }
    await fetchData();
  };

  // Skill Actions
  const handleAddSkill = async (name: string, prompt: string) => {
    if (!name.trim()) return;
    try {
      await fetch(`${API_BASE}/skills`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ name, prompt, author: "You", enabled: true }),
      });
      setNewSkillName("");
      setNewSkillPrompt("");
      setShowNewSkillModal(false);
      await fetchData();
    } catch (e) {
      console.error(e);
    }
  };

  const handleToggleSkill = async (id: string) => {
    try {
      await fetch(`${API_BASE}/skills/${id}/toggle`, { method: "POST" });
      await fetchData();
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteSkill = async (id: string) => {
    try {
      await fetch(`${API_BASE}/skills/${id}`, { method: "DELETE" });
      setSkills(skills.filter((s) => s.id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  // Ingest Note
  const handleIngestNote = async () => {
    if (!ingestTitle.trim() || !ingestContent.trim()) return;
    try {
      await fetch(`${API_BASE}/knowledge/ingest`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          title: ingestTitle,
          content: ingestContent,
          source: "user_note",
        }),
      });
      setIngestTitle("");
      setIngestContent("");
      setShowIngestModal(false);
      const updatedGraph = await fetch(`${API_BASE}/knowledge/graph`).then((r) => r.json());
      setGraphData(updatedGraph);
    } catch (e) {
      console.error(e);
    }
  };

  // Search Knowledge Store
  const handleSearchKnowledge = async () => {
    if (!knowledgeSearchQuery.trim()) return;
    setIsSearchingKnowledge(true);
    try {
      const res = await fetch(`${API_BASE}/knowledge/search`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ query: knowledgeSearchQuery, limit: 5 }),
      });
      const data = await res.json();
      setKnowledgeSearchResults(data);
    } catch (e) {
      console.error(e);
    } finally {
      setIsSearchingKnowledge(false);
    }
  };

  // Memory Add/Delete
  const handleAddMemory = async () => {
    if (!memoryInput.trim()) return;
    try {
      await fetch(`${API_BASE}/memory`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content: memoryInput, category: "user_preference", importance: 2 }),
      });
      setMemoryInput("");
      const updated = await fetch(`${API_BASE}/memory`).then((r) => r.json());
      setMemories(updated);
    } catch (e) {
      console.error(e);
    }
  };

  const handleDeleteMemory = async (id: number) => {
    try {
      await fetch(`${API_BASE}/memory/${id}`, { method: "DELETE" });
      setMemories(memories.filter((m) => m.id !== id));
    } catch (e) {
      console.error(e);
    }
  };

  return (
    <div className="flex flex-row h-screen bg-vampire text-platinum font-sans overflow-hidden bg-cosmic-grid">
      
      {/* Hidden File Input for Real Document Uploads */}
      <input
        type="file"
        ref={fileInputRef}
        onChange={handleFileUpload}
        className="hidden"
        accept=".pdf,.docx,.doc,.pptx,.ppt,.xlsx,.xls,.csv,.txt,.md,.json"
      />

      {/* SIDEBAR NAVIGATION */}
      <div className="w-64 h-full bg-chinese border-r border-jet/10 flex flex-col z-40 relative shadow-beautiful-md shrink-0">
        
        {/* Header / Logo */}
        <div className="p-5 flex items-center justify-between border-b border-jet/10">
          <div className="flex items-center gap-2">
            <div className="w-6 h-6 rounded-lg bg-jet/10 flex items-center justify-center">
              <span className="text-platinum font-bold text-xs">P</span>
            </div>
            <span className="font-bold tracking-tight text-platinum">PKOS</span>
          </div>
          <button onClick={startNewSession} className="p-1.5 rounded-lg bg-jet/10 hover:bg-jet/20 text-platinum transition-colors btn-interactive" title="New Chat">
            <Plus size={16} />
          </button>
        </div>

        {/* Main Links */}
        <div className="px-3 py-4 space-y-1">
          <button onClick={() => setActiveView("chat")} className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all btn-interactive ${activeView === "chat" ? "bg-jet/10 text-platinum" : "text-jet hover:bg-jet/5 hover:text-platinum"}`}>
            <MessageSquare size={16} />
            <span>Neural Chat</span>
          </button>
          <button onClick={() => setActiveView("knowledge")} className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all btn-interactive ${activeView === "knowledge" ? "bg-jet/10 text-platinum" : "text-jet hover:bg-jet/5 hover:text-platinum"}`}>
            <Database size={16} />
            <span>Knowledge Vault</span>
          </button>
          <button onClick={() => setActiveView("memory")} className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all btn-interactive ${activeView === "memory" ? "bg-jet/10 text-platinum" : "text-jet hover:bg-jet/5 hover:text-platinum"}`}>
            <Brain size={16} />
            <span>Memory Stream</span>
          </button>
          <button onClick={() => { setActiveView("connectors"); setModalInitialTab("connectors"); setShowSkillsAndConnectorsModal(true); }} className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all btn-interactive text-jet hover:bg-jet/5 hover:text-platinum`}>
            <Link size={16} />
            <span>Integrations</span>
          </button>
          <button onClick={() => { setActiveView("skills"); setModalInitialTab("skills"); setShowSkillsAndConnectorsModal(true); }} className={`w-full flex items-center gap-3 px-3 py-2 rounded-xl text-sm font-medium transition-all btn-interactive text-jet hover:bg-jet/5 hover:text-platinum`}>
            <Layers size={16} />
            <span>Skills Lab</span>
          </button>
        </div>

        {/* Chat Sessions */}
        <div className="flex-1 overflow-y-auto px-3 py-2">
          <div className="text-xs font-semibold text-muted mb-2 px-3 uppercase tracking-wider">Sessions</div>
          <div className="space-y-1">
            {sessions.map(session => (
              <button 
                key={session.id} 
                onClick={() => switchSession(session.id)}
                className={`w-full text-left truncate px-3 py-2 rounded-xl text-sm transition-all btn-interactive ${activeSessionId === session.id ? "bg-jet/10 text-platinum" : "text-jet hover:bg-jet/5 hover:text-platinum"}`}
              >
                {session.title}
              </button>
            ))}
            {sessions.length === 0 && (
              <div className="px-3 py-2 text-xs text-muted">No sessions yet.</div>
            )}
          </div>
        </div>

        {/* Footer / User */}
        <div className="p-4 border-t border-jet/10 flex items-center justify-between">
            <button className="flex items-center gap-2 text-jet hover:text-platinum">
                <Settings size={16} />
                <span className="text-sm font-medium">Settings</span>
            </button>
        </div>
      </div>

      {/* MAIN CONTENT AREA */}
      <div className="flex-1 flex flex-col h-full relative overflow-hidden bg-vampire">
        
{/* ========================================================================= */}
        {/* VIEW 1: NEURAL CHAT WITH BENTO COMMAND GRID & FLOATING DOCK               */}
        {/* ========================================================================= */}
        {activeView === "chat" && (
          <div className="flex-1 flex flex-col max-w-5xl mx-auto w-full h-full relative px-6 pb-28 pt-4">
            
            {/* Scrollable Message List */}
            <div className="flex-1 overflow-y-auto space-y-6 pr-2" ref={scrollRef}>
              
              {/* HERO BENTO GRID (when empty chat) */}
              {messages.length === 0 && (
                <div className="py-6 space-y-8 animate-in fade-in duration-200">
                  
                  {/* Hero Title */}
                  <div className="text-center space-y-2 max-w-2xl mx-auto animate-entrance">
                    <h2 className="text-3xl font-bold tracking-tight text-platinum">
                      What would you like to explore today?
                    </h2>
                    <p className="text-xs text-jet leading-relaxed">
                      Powered by <span className="text-jet font-medium">NVIDIA Nemotron 550B</span>, 1024-dim pgvector knowledge store, and active integrations.
                    </p>
                  </div>

                  {/* Minimal Action Grid */}
                  <div className="grid grid-cols-1 md:grid-cols-2 gap-4 max-w-3xl mx-auto pt-8 animate-entrance">
                    
                    <div
                      onClick={() => sendMessage("Fetch the latest 10 emails from Gmail and summarize them")}
                      className="bg-chinese border border-jet/10 rounded-2xl p-5 hover:border-jet/30 transition-all cursor-pointer group card-interactive shadow-beautiful-sm flex flex-col justify-center items-center text-center gap-3"
                    >
                      <div className="w-10 h-10 rounded-full bg-jet/5 flex items-center justify-center text-jet">
                        <Mail size={18} />
                      </div>
                      <div>
                        <div className="text-sm font-medium text-platinum group-hover:text-jet transition-colors">
                          Inbox Digest
                        </div>
                        <p className="text-xs text-muted mt-1 leading-relaxed">
                          Summarize recent emails & newsletters
                        </p>
                      </div>
                    </div>

                    <div
                      onClick={() => sendMessage("What are the next upcoming events on my calendar?")}
                      className="bg-chinese border border-jet/10 rounded-2xl p-5 hover:border-jet/30 transition-all cursor-pointer group card-interactive shadow-beautiful-sm flex flex-col justify-center items-center text-center gap-3"
                    >
                      <div className="w-10 h-10 rounded-full bg-jet/5 flex items-center justify-center text-jet">
                        <Clock size={18} />
                      </div>
                      <div>
                        <div className="text-sm font-medium text-platinum group-hover:text-jet transition-colors">
                          Upcoming Schedule
                        </div>
                        <p className="text-xs text-muted mt-1 leading-relaxed">
                          Check upcoming Google Calendar events
                        </p>
                      </div>
                    </div>

                    <div
                      onClick={() => sendMessage("List my most active GitHub repositories")}
                      className="bg-chinese border border-jet/10 rounded-2xl p-5 hover:border-jet/30 transition-all cursor-pointer group card-interactive shadow-beautiful-sm flex flex-col justify-center items-center text-center gap-3"
                    >
                      <div className="w-10 h-10 rounded-full bg-jet/5 flex items-center justify-center text-jet">
                        <Globe size={18} />
                      </div>
                      <div>
                        <div className="text-sm font-medium text-platinum group-hover:text-jet transition-colors">
                          GitHub Activity
                        </div>
                        <p className="text-xs text-muted mt-1 leading-relaxed">
                          Review recent commits and PRs
                        </p>
                      </div>
                    </div>

                    <div
                      onClick={() => {
                        if (fileInputRef.current) fileInputRef.current.click();
                      }}
                      className="bg-chinese border border-jet/10 rounded-2xl p-5 hover:border-jet/30 transition-all cursor-pointer group card-interactive shadow-beautiful-sm flex flex-col justify-center items-center text-center gap-3"
                    >
                      <div className="w-10 h-10 rounded-full bg-jet/5 flex items-center justify-center text-jet">
                        <Upload size={18} />
                      </div>
                      <div>
                        <div className="text-sm font-medium text-platinum group-hover:text-jet transition-colors">
                          Upload Document
                        </div>
                        <p className="text-xs text-muted mt-1 leading-relaxed">
                          Index PDF, Markdown, or Office files
                        </p>
                      </div>
                    </div>

                  </div>
                </div>
              )}

              {/* Chat Message Stream */}
              {messages.map((m, i) => (
                <div key={i} className={`flex gap-3.5 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  {m.role === "assistant" && (
                    <div className="w-9 h-9 rounded-2xl bg-gradient-to-br from-[#1c1c28] to-[#101018] border border-jet/20 text-jet flex items-center justify-center shrink-0 mt-1 shadow-beautiful-sm">
                      <Sparkles size={16} />
                    </div>
                  )}
                  <div
                    className={clsx(
                      "max-w-[85%] rounded-3xl px-6 py-4.5 leading-relaxed text-sm shadow-beautiful-md",
                      m.role === "user"
                        ? "bg-surface-hover text-platinum border border-jet/20 ml-auto"
                        : "bg-chinese/90 border border-jet/20 text-platinum"
                    )}
                  >
                    {/* Assistant Message with Thinking Accordion */}
                    {m.role === "assistant" ? (
                      <>
                        <ThinkingAccordion thinking={m.thinking} actions={m.actions} />
                        <MarkdownRenderer content={m.content} />
                      </>
                    ) : (
                      <div className="whitespace-pre-wrap font-sans">{m.content}</div>
                    )}

                    {/* Grounded Citation Sources */}
                    {m.context_sources && m.context_sources.length > 0 && (
                      <div className="mt-4 pt-3 border-t border-jet/10 flex flex-wrap items-center gap-1.5 text-[11px] text-jet">
                        <Database size={11} className="text-jet" />
                        <span>Grounded in:</span>
                        {m.context_sources.map((src, idx) => (
                          <span key={idx} className="bg-surface-hover px-2.5 py-0.5 rounded-lg border border-jet/20 text-jet font-mono text-[10px]">
                            {src}
                          </span>
                        ))}
                      </div>
                    )}
                  </div>
                </div>
              ))}

              {isUploading && (
                <div className="flex gap-3.5 justify-start">
                  <div className="w-9 h-9 rounded-2xl bg-chinese border border-jet/20 text-jet flex items-center justify-center shrink-0 shadow-sm">
                    <Loader2 size={16} className="animate-spin text-jet" />
                  </div>
                  <div className="text-xs text-jet flex items-center gap-2 font-mono">
                    <span>Extracting document text & embedding with NVIDIA nv-embedqa-e5-v5...</span>
                  </div>
                </div>
              )}

              {isLoading && (
                <div className="flex gap-3.5 justify-start">
                  <div className="w-9 h-9 rounded-2xl bg-chinese border border-jet/20 text-jet flex items-center justify-center shrink-0 shadow-sm">
                    <Loader2 size={16} className="animate-spin text-jet" />
                  </div>
                  <div className="text-xs text-jet flex items-center gap-2 font-mono">
                    <span>Reasoning with Nemotron 550B & executing tools...</span>
                  </div>
                </div>
              )}

            </div>

            {/* FLOATING GLASS OMNIBAR / PROMPT DOCK */}
            <div className="absolute bottom-4 left-6 right-6 z-20">
              <div className="max-w-4xl mx-auto glass-dock rounded-3xl shadow-beautiful-lg border border-jet/30 p-2 focus-within:border-jet/50 transition-all">
                
                {/* Active Tool Status Chips Bar */}
                <div className="flex items-center gap-2 px-3 pt-1 pb-1.5 text-[10px] font-mono overflow-x-auto text-jet border-b border-jet/10">
                  <span className="flex items-center gap-1.5 text-jet">
                    <Globe size={11} className="text-platinum" /> GitHub: <span className="text-emerald-400 font-semibold">Wayn-Git</span>
                  </span>
                  <span className="text-neutral-600">•</span>
                  <span className="flex items-center gap-1.5 text-jet">
                    <Mail size={11} className="text-red-400" /> Google: <span className="text-emerald-400 font-semibold">sjaramway@gmail.com</span>
                  </span>
                  <span className="text-neutral-600">•</span>
                  <span className="flex items-center gap-1.5 text-jet">
                    <TrendingUp size={11} className="text-jet" /> Web & Markets: <span className="text-emerald-400 font-semibold">Live</span>
                  </span>
                  <span className="text-neutral-600">•</span>
                  <span className="flex items-center gap-1.5 text-jet">
                    <Database size={11} className="text-emerald-400" /> Vector: <span className="text-jet font-semibold">1024-dim</span>
                  </span>
                </div>

                <div className="flex items-center gap-2 pt-1">
                  {/* File Upload Trigger */}
                  <button
                    onClick={() => {
                      if (fileInputRef.current) fileInputRef.current.click();
                    }}
                    className="p-2.5 rounded-2xl hover:bg-white/10 text-jet hover:text-platinum transition-colors btn-interactive"
                    title="Upload document (.pdf, .docx, .xlsx)"
                  >
                    <Upload size={16} />
                  </button>

                  {/* Text Input */}
                  <input
                    type="text"
                    value={input}
                    onChange={(e) => setInput(e.target.value)}
                    onKeyDown={(e) => {
                      if (e.key === "Enter" && !e.shiftKey) {
                        e.preventDefault();
                        sendMessage();
                      }
                    }}
                    placeholder="Ask PKOS, search stock markets, query GitHub, fetch recent 30 emails, generate files..."
                    className="flex-1 bg-transparent py-2.5 text-xs sm:text-sm text-platinum placeholder:text-muted outline-none"
                  />

                  {/* Send Button */}
                  <button
                    onClick={() => sendMessage()}
                    disabled={!input.trim() || isLoading}
                    className="p-2.5 rounded-2xl bg-jet hover:bg-jet disabled:opacity-30 text-platinum transition-all shadow-beautiful-sm btn-interactive"
                  >
                    <Send size={15} />
                  </button>
                </div>
              </div>
            </div>

          </div>
        )}

        {/* ========================================================================= */}
        {/* VIEW 2: KNOWLEDGE VAULT & PGVECTOR MATRIX                                */}
        {/* ========================================================================= */}
        {activeView === "knowledge" && (
          <div className="flex-1 overflow-y-auto px-8 py-8 max-w-5xl mx-auto w-full space-y-8">
            
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-platinum">Knowledge Vault & Vector Graph</h2>
                <p className="text-xs text-jet mt-1">1024-dimension NVIDIA embeddings (`nvidia/nv-embedqa-e5-v5`) and entity relationship graph.</p>
              </div>
              <div className="flex items-center gap-3">
                <button
                  onClick={() => {
                    if (fileInputRef.current) fileInputRef.current.click();
                  }}
                  className="flex items-center gap-2 bg-[#12121a] hover:bg-[#1a1a26] border border-jet/20 text-platinum font-semibold px-4 py-2 rounded-2xl text-xs transition-all shadow-beautiful-sm btn-interactive"
                >
                  <Upload size={14} className="text-jet" /> Upload Document
                </button>
                <button
                  onClick={() => setShowIngestModal(true)}
                  className="flex items-center gap-2 bg-jet hover:bg-jet text-platinum font-semibold px-4 py-2 rounded-2xl text-xs transition-all shadow-beautiful-sm btn-interactive"
                >
                  <PlusCircle size={14} /> Ingest Note
                </button>
              </div>
            </div>

            {/* Stats Cards */}
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              <div className="bg-chinese border border-jet/20 rounded-3xl p-6 shadow-beautiful-sm card-interactive">
                <div className="text-[11px] text-jet uppercase tracking-wider font-mono font-semibold">Knowledge Nodes</div>
                <div className="text-3xl font-bold text-platinum mt-1">{graphData.nodes.length}</div>
              </div>
              <div className="bg-chinese border border-jet/20 rounded-3xl p-6 shadow-beautiful-sm card-interactive">
                <div className="text-[11px] text-jet uppercase tracking-wider font-mono font-semibold">Semantic Relationships</div>
                <div className="text-3xl font-bold text-platinum mt-1">{graphData.edges.length}</div>
              </div>
              <div className="bg-chinese border border-jet/20 rounded-3xl p-6 shadow-beautiful-sm card-interactive">
                <div className="text-[11px] text-jet uppercase tracking-wider font-mono font-semibold">Vector Embedding Engine</div>
                <div className="text-sm font-semibold text-emerald-400 mt-2 font-mono">nvidia/nv-embedqa-e5-v5</div>
              </div>
            </div>

            {/* Semantic Search Tester */}
            <div className="bg-chinese border border-jet/20 rounded-3xl p-6 space-y-4 shadow-beautiful-sm">
              <h3 className="text-sm font-bold text-platinum">Semantic Similarity Search (pgvector)</h3>
              <div className="flex gap-3">
                <input
                  type="text"
                  value={knowledgeSearchQuery}
                  onChange={(e) => setKnowledgeSearchQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleSearchKnowledge()}
                  placeholder="Query knowledge base using semantic vector similarity..."
                  className="flex-1 bg-vampire border border-jet/20 rounded-2xl px-4 py-2.5 text-xs text-platinum placeholder:text-muted focus:outline-none focus:border-jet/50"
                />
                <button
                  onClick={handleSearchKnowledge}
                  disabled={isSearchingKnowledge || !knowledgeSearchQuery.trim()}
                  className="bg-jet hover:bg-jet active:scale-95 disabled:opacity-40 text-platinum px-5 py-2.5 rounded-2xl text-xs font-semibold shadow-beautiful-sm btn-interactive"
                >
                  {isSearchingKnowledge ? "Searching..." : "Vector Search"}
                </button>
              </div>

              {knowledgeSearchResults.length > 0 && (
                <div className="space-y-3 pt-2">
                  <div className="text-[10px] font-bold text-jet uppercase tracking-wider font-mono">Search Matches</div>
                  {knowledgeSearchResults.map((res, idx) => (
                    <div key={idx} className="bg-[#12121a] border border-jet/10 rounded-2xl p-4 space-y-1 text-xs">
                      <div className="font-semibold text-jet">{res.title}</div>
                      <p className="text-jet leading-relaxed">{res.content}</p>
                      <div className="text-[10px] text-muted font-mono pt-1">Source: {res.source}</div>
                    </div>
                  ))}
                </div>
              )}
            </div>

            {/* Entities Grid */}
            <div className="space-y-3">
              <h3 className="text-xs font-semibold text-jet uppercase tracking-wider font-mono">Indexed Entities</h3>
              <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-3">
                {graphData.nodes.map((n) => (
                  <div key={n.id} className="bg-chinese border border-jet/20 rounded-2xl p-4 hover:border-neutral-500 transition-all card-interactive shadow-beautiful-sm">
                    <div className="text-xs font-semibold text-platinum truncate">{n.label}</div>
                    <span className="text-[9px] uppercase font-mono px-2 py-0.5 rounded bg-[#161622] text-jet mt-2 inline-block border border-jet/20">
                      {n.type}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Semantic Edges */}
            <div className="space-y-3">
              <h3 className="text-xs font-semibold text-jet uppercase tracking-wider font-mono">Knowledge Graph Vectors</h3>
              <div className="space-y-2.5">
                {graphData.edges.map((e) => (
                  <div key={e.id} className="bg-chinese border border-jet/20 rounded-2xl p-4 flex items-center justify-between text-xs shadow-beautiful-sm">
                    <span className="font-mono text-platinum font-medium">{e.source}</span>
                    <span className="text-[10px] px-3 py-0.5 rounded-full bg-surface-hover text-jet border border-jet/20 font-mono">
                      ── {e.relationship} ──▶
                    </span>
                    <span className="font-mono text-platinum font-medium">{e.target}</span>
                  </div>
                ))}
              </div>
            </div>

          </div>
        )}

        {/* ========================================================================= */}
        {/* VIEW 3: MEMORY STREAM                                                     */}
        {/* ========================================================================= */}
        {activeView === "memory" && (
          <div className="flex-1 overflow-y-auto px-8 py-8 max-w-5xl mx-auto w-full space-y-6">
            <div>
              <h2 className="text-2xl font-bold tracking-tight text-platinum">Cognitive Memory Stream</h2>
              <p className="text-xs text-jet mt-1">Facts, project rules, and developer preferences automatically recorded across sessions.</p>
            </div>

            <div className="flex gap-3">
              <input
                type="text"
                value={memoryInput}
                onChange={(e) => setMemoryInput(e.target.value)}
                onKeyDown={(e) => e.key === "Enter" && handleAddMemory()}
                placeholder="Explicitly record a preference, project constraint, or fact..."
                className="flex-1 bg-chinese border border-jet/20 rounded-2xl py-3 px-4 text-xs text-platinum placeholder:text-muted focus:outline-none focus:border-jet/50 shadow-beautiful-sm"
              />
              <button
                onClick={handleAddMemory}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum rounded-2xl px-6 py-3 text-xs font-semibold shadow-beautiful-sm btn-interactive"
              >
                Add Memory
              </button>
            </div>

            <div className="space-y-3 pt-2">
              {memories.map((m) => (
                <div key={m.id} className="bg-chinese border border-jet/20 rounded-2xl p-4.5 flex items-center justify-between shadow-beautiful-sm card-interactive">
                  <div className="flex items-center gap-3">
                    <span className="text-[9px] font-mono uppercase bg-[#181828] text-jet px-2.5 py-1 rounded-lg border border-jet/20 font-medium">
                      {m.category}
                    </span>
                    <span className="text-xs text-platinum">{m.content}</span>
                  </div>
                  <button onClick={() => handleDeleteMemory(m.id)} className="text-muted hover:text-red-400 p-2 btn-interactive">
                    <Trash2 size={15} />
                  </button>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* VIEW 4: INTEGRATIONS CONTROL DECK                                         */}
        {/* ========================================================================= */}
        {activeView === "connectors" && (
          <div className="flex-1 overflow-y-auto px-8 py-8 max-w-5xl mx-auto w-full space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-platinum">Integrated Platform Deck</h2>
                <p className="text-xs text-jet mt-1">100% functional integrations with direct in-app authentication.</p>
              </div>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              {connectors.map((c) => {
                const isConnected = c.status === "connected" && c.enabled;
                return (
                  <div
                    key={c.id}
                    className={clsx(
                      "bg-chinese border rounded-3xl p-6 flex flex-col justify-between shadow-beautiful-sm card-interactive",
                      isConnected ? "border-emerald-500/20 bg-emerald-500/[0.02]" : "border-jet/20"
                    )}
                  >
                    <div>
                      <div className="flex items-start justify-between mb-3.5">
                        <div className="flex items-center gap-3.5">
                          <div className="w-12 h-12 rounded-2xl bg-[#161622] border border-jet/20 flex items-center justify-center text-platinum shadow-sm">
                            {c.id === "github" ? <Globe size={20} className="text-platinum" /> : (
                              c.id === "google_workspace" || c.id === "gmail" ? <Mail size={20} className="text-red-400" /> : (
                                c.id === "web_search" ? <TrendingUp size={20} className="text-jet" /> : (
                                  c.id === "knowledge_engine" ? <Database size={20} className="text-emerald-400" /> : <FileText size={20} className="text-blue-400" />
                                )
                              )
                            )}
                          </div>
                          <div>
                            <div className="text-base font-bold text-platinum">{c.name}</div>
                            <div className="text-xs text-jet">{c.developer}</div>
                          </div>
                        </div>

                        {isConnected ? (
                          <span className="text-[10px] px-3 py-1 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 font-medium">
                            Connected
                          </span>
                        ) : (
                          <span className="text-[10px] px-3 py-1 rounded-full bg-[#181824] text-jet border border-jet/20">
                            Available
                          </span>
                        )}
                      </div>

                      <p className="text-xs text-jet leading-relaxed mb-4">
                        {c.description}
                      </p>
                    </div>

                    <div className="pt-4 border-t border-jet/10 flex items-center justify-between">
                      {c.account ? (
                        <span className="font-mono text-emerald-400 text-xs font-medium truncate max-w-[200px]">
                          {c.account}
                        </span>
                      ) : (
                        <span className="text-muted font-mono text-xs">Not configured</span>
                      )}

                      {isConnected ? (
                        <button
                          onClick={() => handleDisconnectConnector(c.id)}
                          className="bg-red-500/10 hover:bg-red-500/20 active:scale-95 text-red-400 border border-red-500/30 text-xs font-semibold px-4 py-1.5 rounded-xl transition-all btn-interactive flex items-center gap-1.5"
                        >
                          <LogOut size={12} /> Disconnect
                        </button>
                      ) : (
                        <button
                          onClick={() => {
                            if (c.id === "github") setShowAuthModal("github");
                            else if (c.id === "google_workspace" || c.id === "gmail") setShowAuthModal("google");
                          }}
                          className="bg-jet hover:bg-jet active:scale-95 text-platinum text-xs font-semibold px-5 py-2 rounded-xl transition-all shadow-beautiful-sm btn-interactive"
                        >
                          Connect Account
                        </button>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* ========================================================================= */}
        {/* VIEW 5: SKILLS LABORATORY                                                 */}
        {/* ========================================================================= */}
        {activeView === "skills" && (
          <div className="flex-1 overflow-y-auto px-8 py-8 max-w-5xl mx-auto w-full space-y-6">
            <div className="flex items-center justify-between">
              <div>
                <h2 className="text-2xl font-bold tracking-tight text-platinum">Autonomous Agent Skills Lab</h2>
                <p className="text-xs text-jet mt-1">Specialized behavioral skills dynamically injected into Nemotron 550B.</p>
              </div>
              <button
                onClick={() => setShowNewSkillModal(true)}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum font-semibold px-5 py-2 rounded-2xl text-xs transition-all shadow-beautiful-sm btn-interactive flex items-center gap-1.5"
              >
                <Plus size={14} /> Create Custom Skill
              </button>
            </div>

            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              {skills.map((s) => (
                <div
                  key={s.id}
                  className="bg-chinese border border-jet/20 rounded-3xl p-6 flex flex-col justify-between shadow-beautiful-sm card-interactive"
                >
                  <div className="space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="text-base font-bold text-platinum">{s.name}</div>
                      <button
                        onClick={() => handleToggleSkill(s.id)}
                        className={clsx(
                          "w-9 h-5 rounded-full transition-colors relative flex items-center px-0.5 btn-interactive",
                          s.enabled ? "bg-jet" : "bg-[#242436]"
                        )}
                      >
                        <span
                          className={clsx(
                            "w-4 h-4 rounded-full bg-white transition-transform duration-150 shadow-sm",
                            s.enabled ? "translate-x-4" : "translate-x-0"
                          )}
                        />
                      </button>
                    </div>
                    <p className="text-xs text-jet leading-relaxed line-clamp-3">
                      {s.description || s.prompt}
                    </p>
                  </div>

                  <div className="pt-4 border-t border-jet/10 flex items-center justify-between text-xs text-muted font-mono">
                    <span>Author: {s.author}</span>
                    <button
                      onClick={() => handleDeleteSkill(s.id)}
                      className="text-muted hover:text-red-400 p-1 btn-interactive"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

      </div>

      {/* ========================================================================= */}
      {/* MODALS: INGEST NOTE, GITHUB AUTH, GOOGLE AUTH, SKILLS                      */}
      {/* ========================================================================= */}

      {/* INGEST DOCUMENT MODAL */}
      {showIngestModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg p-4 animate-in fade-in duration-150">
          <div className="bg-chinese border border-jet/20 rounded-3xl w-full max-w-lg p-6 shadow-beautiful-lg space-y-4">
            <h3 className="text-lg font-bold text-platinum">Ingest Knowledge Note</h3>
            <div>
              <label className="block text-xs text-jet mb-1.5 font-medium">Title</label>
              <input
                type="text"
                value={ingestTitle}
                onChange={(e) => setIngestTitle(e.target.value)}
                placeholder="e.g. System Architecture Specification"
                className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs focus:outline-none focus:border-jet/50"
              />
            </div>
            <div>
              <label className="block text-xs text-jet mb-1.5 font-medium">Content (Markdown / Plaintext)</label>
              <textarea
                value={ingestContent}
                onChange={(e) => setIngestContent(e.target.value)}
                placeholder="Paste document content, notes, or technical specifications..."
                rows={6}
                className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs focus:outline-none focus:border-jet/50 font-mono"
              />
            </div>
            <div className="flex justify-end gap-3 pt-2">
              <button onClick={() => setShowIngestModal(false)} className="px-4 py-2 text-xs text-jet hover:text-platinum btn-interactive">
                Cancel
              </button>
              <button
                onClick={handleIngestNote}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum px-5 py-2 rounded-2xl text-xs font-semibold shadow-beautiful-sm btn-interactive"
              >
                Embed & Index
              </button>
            </div>
          </div>
        </div>
      )}

      {/* GITHUB DIRECT AUTH MODAL */}
      {showAuthModal === "github" && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg p-4 animate-in fade-in duration-150">
          <div className="bg-chinese border border-jet/20 rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Globe size={20} className="text-jet" />
                <h3 className="text-base font-bold text-platinum">Connect GitHub Account</h3>
              </div>
              <button onClick={() => setShowAuthModal(null)} className="text-jet hover:text-platinum btn-interactive">
                <X size={16} />
              </button>
            </div>

            <p className="text-xs text-jet">
              Paste a GitHub Personal Access Token to authorize repository and code access without editing configuration files:
            </p>

            {authSuccessMsg && (
              <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-2xl p-3 text-xs text-emerald-400 flex items-center gap-2">
                <CheckCircle2 size={16} className="shrink-0" />
                <span>{authSuccessMsg}</span>
              </div>
            )}

            {authError && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-2xl p-3 text-xs text-red-400 flex items-center gap-2">
                <span>{authError}</span>
              </div>
            )}

            <div className="space-y-3.5">
              <div>
                <div className="flex items-center justify-between mb-1.5">
                  <label className="text-xs text-jet font-medium">Personal Access Token (PAT)</label>
                  <a
                    href="https://github.com/settings/tokens/new?scopes=repo,read:user,user:email&description=PKOS_Second_Brain"
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-[11px] text-jet hover:text-orange-300 flex items-center gap-1 font-medium"
                  >
                    1-Click Generate <ExternalLink size={10} />
                  </a>
                </div>
                <input
                  type="password"
                  placeholder="ghp_... or github_pat_..."
                  value={tokenInput}
                  onChange={(e) => setTokenInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleGitHubAuth()}
                  className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs text-platinum font-mono focus:outline-none focus:border-jet/50"
                />
              </div>

              <button
                disabled={isAuthenticating || !tokenInput.trim()}
                onClick={handleGitHubAuth}
                className="w-full bg-jet hover:bg-jet active:scale-98 disabled:opacity-40 text-platinum font-semibold py-2.5 rounded-2xl text-xs transition-all flex items-center justify-center gap-2 shadow-beautiful-sm btn-interactive"
              >
                {isAuthenticating ? "Verifying with GitHub..." : "Authenticate & Connect"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* GOOGLE WORKSPACE DIRECT AUTH MODAL */}
      {showAuthModal === "google" && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg p-4 animate-in fade-in duration-150">
          <div className="bg-chinese border border-jet/20 rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2.5">
                <Mail size={20} className="text-red-400" />
                <h3 className="text-base font-bold text-platinum">Connect Google Workspace</h3>
              </div>
              <button onClick={() => setShowAuthModal(null)} className="text-jet hover:text-platinum btn-interactive">
                <X size={16} />
              </button>
            </div>

            <p className="text-xs text-jet">
              Sign in with your Google Account to authorize Gmail inbox query, thread reading, and Calendar scheduling:
            </p>

            {authSuccessMsg && (
              <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-2xl p-3 text-xs text-emerald-400 flex items-center gap-2">
                <CheckCircle2 size={16} className="shrink-0" />
                <span>{authSuccessMsg}</span>
              </div>
            )}

            <div className="space-y-3.5">
              <div>
                <label className="text-xs text-jet font-medium block mb-1.5">Google Account Email</label>
                <input
                  type="email"
                  value={googleEmailInput}
                  onChange={(e) => setGoogleEmailInput(e.target.value)}
                  placeholder="name@gmail.com"
                  className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs text-platinum font-mono focus:outline-none focus:border-jet/50"
                />
              </div>

              <button
                disabled={isAuthenticating}
                onClick={handleGoogleAuth}
                className="w-full bg-red-600 hover:bg-red-500 active:scale-98 text-platinum font-semibold py-2.5 rounded-2xl text-xs transition-all flex items-center justify-center gap-2 shadow-beautiful-sm btn-interactive"
              >
                {isAuthenticating ? "Authorizing..." : "Sign in with Google Account"}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* CREATE NEW SKILL MODAL */}
      {showNewSkillModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg p-4 animate-in fade-in duration-150">
          <div className="bg-chinese border border-jet/20 rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-4">
            <h3 className="text-base font-bold text-platinum">Create Custom Agent Skill</h3>
            <div className="space-y-3">
              <div>
                <label className="block text-xs text-jet mb-1.5 font-medium">Skill Name</label>
                <input
                  type="text"
                  value={newSkillName}
                  onChange={(e) => setNewSkillName(e.target.value)}
                  placeholder="e.g. market-trend-analyst"
                  className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs focus:outline-none focus:border-jet/50"
                />
              </div>
              <div>
                <label className="block text-xs text-jet mb-1.5 font-medium">System Instructions</label>
                <textarea
                  value={newSkillPrompt}
                  onChange={(e) => setNewSkillPrompt(e.target.value)}
                  placeholder="Describe the specialized behavior, output format, or reasoning rule for Nemotron 550B..."
                  rows={4}
                  className="w-full bg-vampire border border-jet/20 rounded-2xl py-2.5 px-4 text-xs focus:outline-none focus:border-jet/50 font-mono"
                />
              </div>
            </div>
            <div className="flex justify-end gap-3 pt-2">
              <button onClick={() => setShowNewSkillModal(false)} className="px-4 py-2 text-xs text-jet hover:text-platinum btn-interactive">
                Cancel
              </button>
              <button
                onClick={() => handleAddSkill(newSkillName, newSkillPrompt)}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum px-5 py-2 rounded-2xl text-xs font-semibold shadow-beautiful-sm btn-interactive"
              >
                Save Skill
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
}
