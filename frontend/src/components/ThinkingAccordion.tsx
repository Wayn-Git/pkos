import React, { useState } from "react";
import { ChevronDown, ChevronRight, Wrench, CheckCircle2, Terminal, Sparkles, Activity } from "lucide-react";
import clsx from "clsx";

interface ActionItem {
  tool: string;
  args: Record<string, any>;
  output_preview?: string;
  status?: string;
}

interface Props {
  thinking?: string;
  actions?: ActionItem[];
}

export const ThinkingAccordion: React.FC<Props> = ({ thinking, actions }) => {
  const [isOpen, setIsOpen] = useState(true);
  const [expandedActionIdx, setExpandedActionIdx] = useState<number | null>(null);

  if (!thinking && (!actions || actions.length === 0)) {
    return null;
  }

  const actionCount = actions?.length || 0;

  return (
    <div className="mb-4 border border-[#222232] bg-[#0c0c12] rounded-2xl overflow-hidden shadow-beautiful-sm transition-all text-xs">
      {/* Accordion Toggle Header */}
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between px-4 py-2.5 bg-[#12121a] hover:bg-[#181824] active:bg-[#1e1e2c] text-jet transition-colors text-left btn-interactive"
      >
        <div className="flex items-center gap-2.5">
          <div className="w-5 h-5 rounded-lg bg-jet/10 border border-jet/30 flex items-center justify-center text-jet">
            <Sparkles size={11} />
          </div>
          <span className="text-platinum font-semibold tracking-tight text-[11px]">
            Thought Process & Action Execution
          </span>
          {actionCount > 0 && (
            <span className="bg-jet/10 text-jet font-mono text-[10px] px-2 py-0.5 rounded-full border border-jet/20 font-medium">
              {actionCount} {actionCount === 1 ? "tool action" : "tool actions"}
            </span>
          )}
        </div>
        
        <div className="text-jet flex items-center gap-1.5 text-[11px] font-mono">
          <span>{isOpen ? "Collapse" : "Expand"}</span>
          <div className="transition-transform duration-200" style={{ transform: isOpen ? "rotate(0deg)" : "rotate(-90deg)" }}>
            <ChevronDown size={14} />
          </div>
        </div>
      </button>

      {/* Accordion Body */}
      {isOpen && (
        <div className="p-4 space-y-3.5 border-t border-[#1c1c28] text-jet text-[11px] leading-relaxed">
          {/* Thinking Summary */}
          {thinking && (
            <div className="space-y-1.5 font-sans bg-[#13131c] p-3 rounded-xl border border-[#222232] shadow-sm">
              <div className="text-[10px] font-bold text-jet uppercase tracking-wider font-mono flex items-center gap-1.5">
                <Activity size={11} /> Reasoning & Plan
              </div>
              <p className="whitespace-pre-line text-jet text-xs leading-relaxed">{thinking}</p>
            </div>
          )}

          {/* Action Execution Steps */}
          {actions && actions.length > 0 && (
            <div className="space-y-2.5 pt-1">
              <div className="text-[10px] font-bold text-jet uppercase tracking-wider font-mono">
                Tool Invocations ({actions.length})
              </div>

              {actions.map((act, idx) => (
                <div
                  key={idx}
                  className="bg-[#111118] border border-[#1e1e2c] rounded-xl p-3 space-y-2.5 hover:border-[#35354a] transition-all card-interactive"
                >
                  <div className="flex items-center justify-between">
                    <div className="flex items-center gap-2">
                      <div className="w-6 h-6 rounded-lg bg-[#191924] border border-[#2a2a3c] flex items-center justify-center text-jet">
                        <Wrench size={11} />
                      </div>
                      <span className="font-semibold text-platinum font-mono text-xs">{act.tool}</span>
                    </div>
                    <span className="text-[10px] flex items-center gap-1 text-emerald-400 font-medium px-2 py-0.5 rounded-full bg-emerald-500/10 border border-emerald-500/20">
                      <CheckCircle2 size={10} /> Executed
                    </span>
                  </div>

                  {/* Arguments payload */}
                  {act.args && Object.keys(act.args).length > 0 && (
                    <div className="bg-vampire p-2.5 rounded-lg border border-[#1a1a26] text-[10px] font-mono overflow-x-auto text-jet">
                      <span className="text-muted block mb-1">Parameters:</span>
                      <pre className="text-orange-300 whitespace-pre">{JSON.stringify(act.args, null, 2)}</pre>
                    </div>
                  )}

                  {/* Output Preview Toggle */}
                  {act.output_preview && (
                    <div>
                      <button
                        onClick={() => setExpandedActionIdx(expandedActionIdx === idx ? null : idx)}
                        className="text-[10px] text-jet hover:text-platinum flex items-center gap-1.5 transition-colors font-mono btn-interactive"
                      >
                        <Terminal size={10} className="text-jet" />
                        {expandedActionIdx === idx ? "Hide returned payload snippet" : "View returned payload snippet"}
                      </button>
                      {expandedActionIdx === idx && (
                        <pre className="mt-2 bg-vampire p-3 rounded-lg border border-[#1a1a26] text-[10px] font-mono overflow-x-auto text-jet whitespace-pre-wrap max-h-48 leading-relaxed">
                          {act.output_preview}
                        </pre>
                      )}
                    </div>
                  )}
                </div>
              ))}
            </div>
          )}
        </div>
      )}
    </div>
  );
};
