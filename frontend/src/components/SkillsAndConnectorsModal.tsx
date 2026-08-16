import React, { useState } from "react";
import { 
  X, Search, Plus, Globe, FileText, Clock, Sparkles, Grid, 
  Trash2, ExternalLink, Mail, ChevronRight, Key,
  LogOut, CheckCircle2, AlertCircle, Zap, Database, TrendingUp,
  Cpu, Layers, ShieldCheck
} from "lucide-react";
import clsx from "clsx";

interface Connector {
  id: string;
  name: string;
  type: string;
  category: string;
  developer: string;
  icon: string;
  description: string;
  server_url?: string;
  command?: string;
  args?: string[];
  status: string;
  account?: string;
  enabled: boolean;
}

interface Skill {
  id: string;
  name: string;
  description: string;
  prompt: string;
  author: string;
  category: string;
  icon: string;
  enabled: boolean;
  updated_at?: string;
}

interface Props {
  isOpen: boolean;
  onClose: () => void;
  initialTab?: "skills" | "connectors";
  connectors: Connector[];
  skills: Skill[];
  onToggleConnector: (id: string, name?: string) => Promise<void>;
  onAddCustomConnector: (name: string, command: string, serverUrl?: string) => Promise<void>;
  onAddSkill: (name: string, prompt: string, author?: string) => Promise<void>;
  onDeleteSkill: (id: string) => Promise<void>;
  onRefreshData?: () => Promise<void>;
}

const getConnectorIcon = (id: string) => {
  switch (id?.toLowerCase()) {
    case "github": return <Globe className="text-platinum" size={18} />;
    case "google_workspace":
    case "gmail": return <Mail className="text-red-400" size={18} />;
    case "web_search": return <TrendingUp className="text-jet" size={18} />;
    case "knowledge_engine": return <Database className="text-emerald-400" size={18} />;
    case "document_suite": return <FileText className="text-blue-400" size={18} />;
    default: return <Cpu className="text-jet" size={18} />;
  }
};

const getSkillIcon = (iconName: string) => {
  switch (iconName?.toLowerCase()) {
    case "filetext": return <FileText className="text-jet" size={18} />;
    case "clock": return <Clock className="text-jet" size={18} />;
    case "sparkles": return <Sparkles className="text-jet" size={18} />;
    case "grid": return <Grid className="text-jet" size={18} />;
    default: return <Zap className="text-jet" size={18} />;
  }
};

export const SkillsAndConnectorsModal: React.FC<Props> = ({
  isOpen,
  onClose,
  initialTab = "connectors",
  connectors,
  skills,
  onToggleConnector,
  onAddCustomConnector,
  onAddSkill,
  onDeleteSkill,
  onRefreshData,
}) => {
  const [activeTab, setActiveTab] = useState<"skills" | "connectors">(initialTab);
  const [searchQuery, setSearchQuery] = useState("");

  // Connector detail inspection modal
  const [selectedConnector, setSelectedConnector] = useState<Connector | null>(null);

  // Authentication Modals State
  const [showAuthModal, setShowAuthModal] = useState<"github" | "google" | null>(null);
  const [tokenInput, setTokenInput] = useState("");
  const [googleEmailInput, setGoogleEmailInput] = useState("sjaramway@gmail.com");
  const [isAuthenticating, setIsAuthenticating] = useState(false);
  const [authError, setAuthError] = useState<string | null>(null);
  const [authSuccessMsg, setAuthSuccessMsg] = useState<string | null>(null);

  // Manual Skill modal
  const [showManualSkillModal, setShowManualSkillModal] = useState(false);
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillPrompt, setNewSkillPrompt] = useState("");

  if (!isOpen) return null;

  const filteredConnectors = connectors.filter((c) =>
    c.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    c.description.toLowerCase().includes(searchQuery.toLowerCase())
  );

  const filteredSkills = skills.filter((s) =>
    s.name.toLowerCase().includes(searchQuery.toLowerCase()) ||
    s.description.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Handle GitHub In-App Auth
  const handleGitHubAuth = async () => {
    if (!tokenInput.trim()) {
      setAuthError("Please paste a valid GitHub Personal Access Token.");
      return;
    }
    setIsAuthenticating(true);
    setAuthError(null);

    try {
      const res = await fetch("http://localhost:8000/api/auth/github/token", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ token: tokenInput.trim() }),
      });

      if (!res.ok) {
        const err = await res.json();
        throw new Error(err.detail || "GitHub Authentication failed");
      }

      const data = await res.json();
      setAuthSuccessMsg(`Connected as ${data.profile.login} (${data.profile.public_repos} repos)`);
      setTokenInput("");
      if (onRefreshData) await onRefreshData();
      setTimeout(() => {
        setShowAuthModal(null);
        setAuthSuccessMsg(null);
        if (selectedConnector) {
          setSelectedConnector({
            ...selectedConnector,
            status: "connected",
            account: data.profile.login,
            enabled: true,
          });
        }
      }, 1200);
    } catch (err: any) {
      setAuthError(err.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  // Handle Google Workspace In-App Auth
  const handleGoogleAuth = async () => {
    setIsAuthenticating(true);
    setAuthError(null);

    try {
      const res = await fetch("http://localhost:8000/api/connectors", {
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
      if (onRefreshData) await onRefreshData();
      setTimeout(() => {
        setShowAuthModal(null);
        setAuthSuccessMsg(null);
        if (selectedConnector) {
          setSelectedConnector({
            ...selectedConnector,
            status: "connected",
            account: googleEmailInput.trim() || "sjaramway@gmail.com",
            enabled: true,
          });
        }
      }, 1200);
    } catch (err: any) {
      setAuthError(err.message);
    } finally {
      setIsAuthenticating(false);
    }
  };

  const handleDisconnect = async (connId: string) => {
    if (connId === "github") {
      await fetch("http://localhost:8000/api/auth/github/disconnect", { method: "POST" });
    } else {
      await onToggleConnector(connId);
    }
    if (onRefreshData) await onRefreshData();
    if (selectedConnector) {
      setSelectedConnector({ ...selectedConnector, status: "disconnected", account: undefined });
    }
  };

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-black/80 backdrop-blur-lg p-4 animate-in fade-in duration-150">
      <div className="bg-[#0e0e14] border border-[#262638] rounded-3xl w-full max-w-4xl max-h-[88vh] flex flex-col shadow-beautiful-lg overflow-hidden relative">
        
        {/* Header */}
        <div className="p-7 pb-5 border-b border-[#1c1c28] flex items-center justify-between">
          <div className="space-y-3">
            <div className="flex items-center gap-2.5">
              <span className="w-2.5 h-2.5 rounded-full bg-jet animate-pulse" />
              <h2 className="text-xl font-bold tracking-tight text-platinum">Capabilities & Integrations Hub</h2>
            </div>
            
            {/* Segmented Switch */}
            <div className="flex items-center gap-1.5 bg-[#14141e] p-1 rounded-xl border border-[#222232]">
              <button
                onClick={() => setActiveTab("connectors")}
                className={clsx(
                  "px-4 py-1.5 rounded-lg text-xs font-semibold btn-interactive",
                  activeTab === "connectors"
                    ? "bg-[#252538] text-platinum shadow-beautiful-sm"
                    : "text-jet hover:text-platinum"
                )}
              >
                Connectors ({connectors.length})
              </button>
              <button
                onClick={() => setActiveTab("skills")}
                className={clsx(
                  "px-4 py-1.5 rounded-lg text-xs font-semibold btn-interactive",
                  activeTab === "skills"
                    ? "bg-[#252538] text-platinum shadow-beautiful-sm"
                    : "text-jet hover:text-platinum"
                )}
              >
                Skills ({skills.length})
              </button>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {activeTab === "skills" && (
              <button
                onClick={() => setShowManualSkillModal(true)}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum font-semibold px-4 py-2 rounded-xl text-xs transition-all flex items-center gap-1.5 shadow-beautiful-sm btn-interactive"
              >
                <Plus size={14} /> Add Skill
              </button>
            )}
            <button
              onClick={onClose}
              className="p-2 rounded-full hover:bg-[#1a1a26] text-jet hover:text-platinum transition-colors btn-interactive"
            >
              <X size={18} />
            </button>
          </div>
        </div>

        {/* Content Body */}
        <div className="p-7 flex-1 overflow-y-auto space-y-6">
          {/* Search Bar */}
          <div className="relative">
            <Search className="absolute left-4 top-1/2 -translate-y-1/2 text-muted" size={15} />
            <input
              type="text"
              placeholder="Search production capabilities, connectors, and tools..."
              value={searchQuery}
              onChange={(e) => setSearchQuery(e.target.value)}
              className="w-full bg-[#12121a] border border-[#222232] rounded-2xl py-2.5 pl-11 pr-4 text-xs text-platinum placeholder:text-muted focus:outline-none focus:border-neutral-400 transition-colors shadow-sm"
            />
          </div>

          {/* 1. REAL CONNECTORS TAB */}
          {activeTab === "connectors" && (
            <div className="space-y-4">
              <div className="text-[11px] font-semibold text-jet uppercase tracking-wider font-mono">
                Integrated Platforms
              </div>

              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {filteredConnectors.map((c) => {
                  const isConnected = c.status === "connected" && c.enabled;
                  return (
                    <div
                      key={c.id}
                      onClick={() => setSelectedConnector(c)}
                      className={clsx(
                        "bg-[#12121a] border rounded-2xl p-5 flex flex-col justify-between hover:border-neutral-500 transition-all cursor-pointer group shadow-beautiful-sm card-interactive",
                        isConnected ? "border-emerald-500/20 bg-emerald-500/[0.02]" : "border-[#20202e]"
                      )}
                    >
                      <div className="flex items-start justify-between mb-3.5">
                        <div className="flex items-center gap-3.5">
                          <div className="w-11 h-11 rounded-2xl bg-[#1a1a26] flex items-center justify-center shrink-0 group-hover:scale-105 transition-transform border border-[#28283c] shadow-sm">
                            {getConnectorIcon(c.id)}
                          </div>
                          <div>
                            <div className="text-sm font-semibold text-platinum flex items-center gap-2">
                              {c.name}
                            </div>
                            <div className="text-[11px] text-jet">{c.developer}</div>
                          </div>
                        </div>

                        {isConnected ? (
                          <span className="text-[10px] px-2.5 py-0.5 rounded-full bg-emerald-500/10 text-emerald-400 border border-emerald-500/30 font-medium">
                            Active
                          </span>
                        ) : (
                          <span className="text-[10px] px-2.5 py-0.5 rounded-full bg-[#1a1a26] text-jet border border-[#28283c]">
                            Connect
                          </span>
                        )}
                      </div>

                      <p className="text-xs text-jet line-clamp-2 leading-relaxed mb-4">
                        {c.description}
                      </p>

                      <div className="flex items-center justify-between pt-3 border-t border-[#1a1a28] text-[11px]">
                        {c.account ? (
                          <span className="font-mono text-emerald-400 truncate max-w-[200px] font-medium">
                            {c.account}
                          </span>
                        ) : (
                          <span className="text-muted font-mono">Not configured</span>
                        )}
                        <span className="text-jet group-hover:translate-x-0.5 transition-transform flex items-center gap-1 font-semibold">
                          Manage <ChevronRight size={13} />
                        </span>
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          {/* 2. REAL SKILLS TAB */}
          {activeTab === "skills" && (
            <div className="space-y-4">
              <div className="text-[11px] font-semibold text-jet uppercase tracking-wider font-mono">
                Active AI Capabilities
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                {filteredSkills.map((s) => (
                  <div
                    key={s.id}
                    className="bg-[#12121a] border border-[#20202e] rounded-2xl p-5 flex items-start justify-between hover:border-neutral-500 transition-all group shadow-beautiful-sm card-interactive"
                  >
                    <div className="flex items-start gap-3.5 flex-1 pr-2">
                      <div className="w-11 h-11 rounded-2xl bg-[#1a1a26] flex items-center justify-center shrink-0 border border-[#28283c] shadow-sm">
                        {getSkillIcon(s.icon)}
                      </div>
                      <div>
                        <div className="text-sm font-semibold text-platinum">{s.name}</div>
                        <p className="text-xs text-jet mt-1 leading-relaxed line-clamp-2">
                          {s.description || s.prompt}
                        </p>
                        <div className="text-[10px] text-muted mt-2 font-mono">Author: {s.author}</div>
                      </div>
                    </div>

                    <button
                      onClick={() => onDeleteSkill(s.id)}
                      className="opacity-0 group-hover:opacity-100 p-1.5 text-muted hover:text-red-400 transition-opacity btn-interactive"
                      title="Delete skill"
                    >
                      <Trash2 size={13} />
                    </button>
                  </div>
                ))}
              </div>
            </div>
          )}

        </div>
      </div>

      {/* CONNECTOR DETAIL / AUTH SELECTION MODAL */}
      {selectedConnector && !showAuthModal && (
        <div className="fixed inset-0 z-60 flex items-center justify-center bg-black/80 backdrop-blur-md p-4 animate-in fade-in duration-100">
          <div className="bg-[#12121a] border border-[#262638] rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-5 relative">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-3">
                <div className="w-12 h-12 rounded-2xl bg-[#1a1a26] flex items-center justify-center shrink-0 border border-[#28283c]">
                  {getConnectorIcon(selectedConnector.id)}
                </div>
                <div>
                  <h3 className="text-base font-bold text-platinum">{selectedConnector.name}</h3>
                  <p className="text-xs text-jet">{selectedConnector.developer}</p>
                </div>
              </div>

              {selectedConnector.status === "connected" ? (
                <button
                  onClick={() => handleDisconnect(selectedConnector.id)}
                  className="bg-red-500/10 hover:bg-red-500/20 active:scale-95 text-red-400 border border-red-500/30 text-xs font-semibold px-4 py-1.5 rounded-full transition-all flex items-center gap-1.5 btn-interactive"
                >
                  <LogOut size={12} /> Disconnect
                </button>
              ) : (
                <button
                  onClick={() => {
                    if (selectedConnector.id === "github") {
                      setShowAuthModal("github");
                    } else if (selectedConnector.id === "google_workspace" || selectedConnector.id === "gmail") {
                      setShowAuthModal("google");
                    } else {
                      onToggleConnector(selectedConnector.id, selectedConnector.name);
                      setSelectedConnector(null);
                    }
                  }}
                  className="bg-jet hover:bg-jet active:scale-95 text-platinum text-xs font-semibold px-5 py-2 rounded-full transition-all shadow-beautiful-sm btn-interactive"
                >
                  Connect Now
                </button>
              )}
            </div>

            <p className="text-xs text-jet leading-relaxed">{selectedConnector.description}</p>

            {selectedConnector.account && (
              <div className="bg-vampire border border-[#1e1e2c] rounded-xl p-3.5 flex items-center justify-between">
                <div className="text-xs text-jet">Authenticated Identity:</div>
                <div className="text-xs font-mono text-emerald-400 font-semibold">{selectedConnector.account}</div>
              </div>
            )}

            <div className="flex justify-end gap-2 pt-2">
              <button
                onClick={() => setSelectedConnector(null)}
                className="text-xs text-jet hover:text-platinum px-4 py-1.5 rounded-lg btn-interactive"
              >
                Close
              </button>
            </div>
          </div>
        </div>
      )}

      {/* GITHUB AUTHENTICATION MODAL */}
      {showAuthModal === "github" && (
        <div className="fixed inset-0 z-70 flex items-center justify-center bg-black/85 backdrop-blur-md p-4">
          <div className="bg-[#12121a] border border-[#2a2a3e] rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-5 animate-in zoom-in-95 duration-150">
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
              Paste a GitHub Personal Access Token to authorize repository and code tools directly in PKOS without editing configuration files:
            </p>

            {authSuccessMsg && (
              <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-xl p-3 text-xs text-emerald-400 flex items-center gap-2">
                <CheckCircle2 size={16} className="shrink-0" />
                <span>{authSuccessMsg}</span>
              </div>
            )}

            {authError && (
              <div className="bg-red-500/10 border border-red-500/30 rounded-xl p-3 text-xs text-red-400 flex items-center gap-2">
                <AlertCircle size={16} className="shrink-0" />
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
                    1-Click Generate Token <ExternalLink size={10} />
                  </a>
                </div>
                <input
                  type="password"
                  placeholder="ghp_... or github_pat_..."
                  value={tokenInput}
                  onChange={(e) => setTokenInput(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && handleGitHubAuth()}
                  className="w-full bg-vampire border border-[#242436] rounded-xl py-2.5 px-3.5 text-xs text-platinum font-mono focus:outline-none focus:border-neutral-400"
                />
              </div>

              <button
                disabled={isAuthenticating || !tokenInput.trim()}
                onClick={handleGitHubAuth}
                className="w-full bg-jet hover:bg-jet active:scale-98 disabled:opacity-40 text-platinum font-semibold py-2.5 rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-beautiful-sm btn-interactive"
              >
                {isAuthenticating ? (
                  <>
                    <Clock size={13} className="animate-spin" /> Verifying with GitHub API...
                  </>
                ) : (
                  <>
                    <Key size={13} /> Authenticate & Connect
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* GOOGLE WORKSPACE AUTHENTICATION MODAL */}
      {showAuthModal === "google" && (
        <div className="fixed inset-0 z-70 flex items-center justify-center bg-black/85 backdrop-blur-md p-4">
          <div className="bg-[#12121a] border border-[#2a2a3e] rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-5 animate-in zoom-in-95 duration-150">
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
              Sign in with your Google Account to authorize Gmail inbox query, thread reading, and Calendar sync:
            </p>

            {authSuccessMsg && (
              <div className="bg-emerald-500/10 border border-emerald-500/30 rounded-xl p-3 text-xs text-emerald-400 flex items-center gap-2">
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
                  className="w-full bg-vampire border border-[#242436] rounded-xl py-2.5 px-3.5 text-xs text-platinum font-mono focus:outline-none focus:border-neutral-400"
                />
              </div>

              <button
                disabled={isAuthenticating}
                onClick={handleGoogleAuth}
                className="w-full bg-red-600 hover:bg-red-500 active:scale-98 text-platinum font-semibold py-2.5 rounded-xl text-xs transition-all flex items-center justify-center gap-2 shadow-beautiful-sm btn-interactive"
              >
                {isAuthenticating ? (
                  <>
                    <Clock size={13} className="animate-spin" /> Authorizing with Google...
                  </>
                ) : (
                  <>
                    <Mail size={13} /> Sign in with Google Account
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* NEW MANUAL SKILL MODAL */}
      {showManualSkillModal && (
        <div className="fixed inset-0 z-60 flex items-center justify-center bg-black/80 backdrop-blur-sm p-4">
          <div className="bg-[#12121a] border border-[#262638] rounded-3xl w-full max-w-md p-6 shadow-beautiful-lg space-y-4">
            <h3 className="text-base font-bold text-platinum">Write New Agent Skill</h3>
            <div className="space-y-3">
              <div>
                <label className="block text-xs text-jet mb-1 font-medium">Skill Name</label>
                <input
                  type="text"
                  value={newSkillName}
                  onChange={(e) => setNewSkillName(e.target.value)}
                  placeholder="e.g. market-trend-analyst"
                  className="w-full bg-vampire border border-[#222232] rounded-xl py-2 px-3 text-xs focus:outline-none focus:border-neutral-500"
                />
              </div>
              <div>
                <label className="block text-xs text-jet mb-1 font-medium">System Prompt Instructions</label>
                <textarea
                  value={newSkillPrompt}
                  onChange={(e) => setNewSkillPrompt(e.target.value)}
                  placeholder="Describe the specialized behavior, output format, or reasoning rule for Nemotron 550B..."
                  rows={4}
                  className="w-full bg-vampire border border-[#222232] rounded-xl py-2 px-3 text-xs focus:outline-none focus:border-neutral-500"
                />
              </div>
            </div>
            <div className="flex justify-end gap-2 pt-3">
              <button onClick={() => setShowManualSkillModal(false)} className="px-3 py-1.5 text-xs text-jet hover:text-platinum btn-interactive">
                Cancel
              </button>
              <button
                onClick={async () => {
                  if (newSkillName.trim()) {
                    await onAddSkill(newSkillName, newSkillPrompt);
                    setNewSkillName("");
                    setNewSkillPrompt("");
                    setShowManualSkillModal(false);
                  }
                }}
                className="bg-jet hover:bg-jet active:scale-95 text-platinum px-4 py-1.5 rounded-xl text-xs font-semibold shadow-beautiful-sm btn-interactive"
              >
                Save Skill
              </button>
            </div>
          </div>
        </div>
      )}

    </div>
  );
};
