import React, { useState, useRef, useEffect } from "react";
import { 
  Plus, Upload, Clock, Globe, Settings, ChevronRight, Check, Sparkles, Mail, TrendingUp, Database, FileText
} from "lucide-react";
import clsx from "clsx";

interface Connector {
  id: string;
  name: string;
  status: string;
  enabled: boolean;
}

interface Skill {
  id: string;
  name: string;
  enabled: boolean;
}

interface Props {
  connectors: Connector[];
  skills: Skill[];
  onToggleConnector: (id: string) => Promise<void>;
  onToggleSkill: (id: string) => Promise<void>;
  onOpenManageModal: (tab: "skills" | "connectors") => void;
  onUploadFile: () => void;
}

export const ChatActionMenu: React.FC<Props> = ({
  connectors,
  skills,
  onToggleConnector,
  onToggleSkill,
  onOpenManageModal,
  onUploadFile,
}) => {
  const [isOpen, setIsOpen] = useState(false);
  const [activeSubmenu, setActiveSubmenu] = useState<"skills" | "connectors" | null>(null);
  const menuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (menuRef.current && !menuRef.current.contains(e.target as Node)) {
        setIsOpen(false);
        setActiveSubmenu(null);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  return (
    <div className="relative" ref={menuRef}>
      {/* Plus Trigger Button */}
      <button
        onClick={() => {
          setIsOpen(!isOpen);
          setActiveSubmenu(null);
        }}
        className={clsx(
          "p-2 rounded-xl text-jet hover:text-platinum transition-all flex items-center justify-center btn-interactive",
          isOpen ? "bg-[#252538] text-platinum shadow-beautiful-sm" : "hover:bg-[#181824]"
        )}
        title="Add files, tools, and capabilities"
      >
        <Plus size={16} />
      </button>

      {/* Main Popover Menu */}
      {isOpen && (
        <div className="absolute bottom-full left-0 mb-2.5 w-56 bg-[#12121a] border border-[#262638] rounded-2xl shadow-beautiful-lg p-1.5 z-40 text-xs font-medium animate-in fade-in zoom-in-95 duration-100">
          
          {/* Upload File */}
          <button
            onClick={() => {
              onUploadFile();
              setIsOpen(false);
            }}
            className="w-full flex items-center gap-2.5 px-3.5 py-2.5 rounded-xl text-jet hover:bg-[#1e1e2c] hover:text-platinum transition-colors text-left btn-interactive"
          >
            <Upload size={14} className="text-jet" />
            <span>Upload Document (.pdf/.docx)</span>
          </button>

          {/* Skills Submenu */}
          <button
            onMouseEnter={() => setActiveSubmenu("skills")}
            onClick={() => setActiveSubmenu(activeSubmenu === "skills" ? null : "skills")}
            className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-jet hover:bg-[#1e1e2c] hover:text-platinum transition-colors text-left btn-interactive"
          >
            <div className="flex items-center gap-2.5">
              <Sparkles size={14} className="text-jet" />
              <span>Skills ({skills.length})</span>
            </div>
            <ChevronRight size={13} className="text-muted" />
          </button>

          {/* Connectors Submenu */}
          <button
            onMouseEnter={() => setActiveSubmenu("connectors")}
            onClick={() => setActiveSubmenu(activeSubmenu === "connectors" ? null : "connectors")}
            className="w-full flex items-center justify-between px-3.5 py-2.5 rounded-xl text-jet hover:bg-[#1e1e2c] hover:text-platinum transition-colors text-left btn-interactive"
          >
            <div className="flex items-center gap-2.5">
              <Globe size={14} className="text-emerald-400" />
              <span>Connectors ({connectors.filter(c => c.status === "connected").length})</span>
            </div>
            <ChevronRight size={13} className="text-muted" />
          </button>

          {/* CONNECTORS SUBMENU FLYOUT */}
          {activeSubmenu === "connectors" && (
            <div className="absolute left-full bottom-0 ml-2 w-64 bg-[#12121a] border border-[#262638] rounded-2xl shadow-beautiful-lg p-2.5 z-50 space-y-1 animate-in fade-in zoom-in-95 duration-100">
              
              <div className="px-3 py-1 text-[10px] font-bold text-muted uppercase tracking-wider font-mono">
                Active Tool Toggles
              </div>

              {connectors.map((c) => {
                const isActive = c.status === "connected" && c.enabled;
                return (
                  <div
                    key={c.id}
                    className="flex items-center justify-between px-3 py-2 rounded-xl hover:bg-[#1e1e2c] text-platinum transition-colors"
                  >
                    <span className="text-xs font-medium truncate max-w-[130px]">{c.name}</span>

                    {/* Toggle Switch */}
                    <button
                      onClick={() => onToggleConnector(c.id)}
                      className={clsx(
                        "w-9 h-5 rounded-full transition-colors relative flex items-center px-0.5 btn-interactive",
                        isActive ? "bg-jet" : "bg-[#282838]"
                      )}
                    >
                      <span
                        className={clsx(
                          "w-4 h-4 rounded-full bg-white transition-transform duration-150 shadow-sm",
                          isActive ? "translate-x-4" : "translate-x-0"
                        )}
                      />
                    </button>
                  </div>
                );
              })}

              <div className="border-t border-[#1e1e2c] my-1.5" />

              <button
                onClick={() => {
                  onOpenManageModal("connectors");
                  setIsOpen(false);
                }}
                className="w-full flex items-center gap-2 px-3 py-1.5 rounded-xl text-jet hover:bg-[#1e1e2c] hover:text-platinum transition-colors text-left text-[11px] font-mono"
              >
                <Settings size={12} />
                <span>Configure integrations</span>
              </button>
            </div>
          )}

          {/* SKILLS SUBMENU FLYOUT */}
          {activeSubmenu === "skills" && (
            <div className="absolute left-full bottom-0 ml-2 w-60 bg-[#12121a] border border-[#262638] rounded-2xl shadow-beautiful-lg p-2.5 z-50 space-y-1 animate-in fade-in zoom-in-95 duration-100">
              <div className="px-3 py-1 text-[10px] font-bold text-muted uppercase tracking-wider font-mono">
                Active Skills
              </div>
              {skills.slice(0, 5).map((s) => (
                <button
                  key={s.id}
                  onClick={() => onToggleSkill(s.id)}
                  className="w-full flex items-center justify-between px-3 py-2 rounded-xl hover:bg-[#1e1e2c] text-platinum transition-colors text-left btn-interactive"
                >
                  <span className="text-xs truncate">{s.name}</span>
                  {s.enabled ? (
                    <Check size={13} className="text-emerald-400 shrink-0" />
                  ) : (
                    <span className="w-3 h-3 rounded-full border border-neutral-600 shrink-0" />
                  )}
                </button>
              ))}

              <div className="border-t border-[#1e1e2c] my-1.5" />

              <button
                onClick={() => {
                  onOpenManageModal("skills");
                  setIsOpen(false);
                }}
                className="w-full flex items-center gap-2 px-3 py-1.5 rounded-xl text-jet hover:bg-[#1e1e2c] hover:text-platinum transition-colors text-left text-[11px] font-mono"
              >
                <Settings size={12} />
                <span>Manage skills</span>
              </button>
            </div>
          )}

        </div>
      )}
    </div>
  );
};
