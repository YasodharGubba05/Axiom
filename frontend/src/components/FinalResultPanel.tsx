import {
  AlertOctagon,
  CheckCircle2,
  FileSearch,
  Lightbulb,
  SkipForward,
  Terminal,
} from 'lucide-react';
import type { RunRecord } from '../types/agentops';
import { RunStatusBadge } from './StatusBadge';

interface FinalResultPanelProps {
  run: RunRecord;
  onInspectTrace: () => void;
}

function renderFormattedText(text: string) {
  // Lightweight safe formatter for **bold** and `code` spans without raw HTML injection
  return text.split('\n\n').map((paragraph, pIdx) => {
    const tokens = paragraph.split(/(\*\*[^*]+\*\*|`[^`]+`)/g);
    return (
      <p key={pIdx} className="text-sm leading-relaxed text-slate-200">
        {tokens.map((tok, tIdx) => {
          if (tok.startsWith('**') && tok.endsWith('**')) {
            return (
              <strong key={tIdx} className="font-semibold text-white">
                {tok.slice(2, -2)}
              </strong>
            );
          }
          if (tok.startsWith('`') && tok.endsWith('`')) {
            return (
              <code
                key={tIdx}
                className="rounded border border-slate-700/80 bg-slate-900 px-1.5 py-0.5 font-mono text-xs text-indigo-300"
              >
                {tok.slice(1, -1)}
              </code>
            );
          }
          return <span key={tIdx}>{tok}</span>;
        })}
      </p>
    );
  });
}

export function FinalResultPanel({ run, onInspectTrace }: FinalResultPanelProps) {
  if (!run.final_result) return null;

  const { summary, completed_actions, failed_actions, skipped_actions, recommendations } =
    run.final_result;

  return (
    <section
      className={`rounded-xl border bg-[#0f131c] p-5 ${
        run.status === 'failed'
          ? 'border-rose-500/35'
          : run.status === 'completed'
          ? 'border-emerald-500/35'
          : 'border-slate-800'
      }`}
    >
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <FileSearch className="h-4 w-4 text-indigo-400" />
          <h2 className="text-sm font-semibold text-white">Final Result</h2>
          <RunStatusBadge status={run.status} />
        </div>

        <button
          type="button"
          onClick={onInspectTrace}
          className="inline-flex items-center gap-1.5 rounded-lg border border-slate-700 bg-slate-900 px-3 py-1.5 text-xs font-medium text-slate-200 transition hover:border-indigo-500/50 hover:bg-slate-800"
        >
          <Terminal className="h-3.5 w-3.5 text-indigo-400" />
          Inspect Execution Trace
        </button>
      </div>

      <div className="space-y-3 rounded-lg border border-slate-800/80 bg-[#090b10] p-4">
        {renderFormattedText(summary)}
      </div>

      <div className="mt-4 grid gap-4 md:grid-cols-2">
        {completed_actions.length > 0 && (
          <div className="rounded-lg border border-emerald-500/20 bg-emerald-500/5 p-3.5">
            <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-emerald-300">
              <CheckCircle2 className="h-3.5 w-3.5" />
              Completed Actions ({completed_actions.length})
            </h3>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {completed_actions.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-emerald-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {failed_actions.length > 0 && (
          <div className="rounded-lg border border-rose-500/25 bg-rose-500/5 p-3.5">
            <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-rose-300">
              <AlertOctagon className="h-3.5 w-3.5" />
              Failures & Declined Actions ({failed_actions.length})
            </h3>
            <ul className="space-y-1.5 text-xs text-rose-200/90">
              {failed_actions.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-rose-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {skipped_actions.length > 0 && (
          <div className="rounded-lg border border-slate-700/70 bg-slate-900/50 p-3.5">
            <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-slate-300">
              <SkipForward className="h-3.5 w-3.5 text-slate-400" />
              Skipped Steps ({skipped_actions.length})
            </h3>
            <ul className="space-y-1.5 text-xs text-slate-400">
              {skipped_actions.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-500" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}

        {recommendations.length > 0 && (
          <div className="rounded-lg border border-indigo-500/20 bg-indigo-500/5 p-3.5">
            <h3 className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-indigo-300">
              <Lightbulb className="h-3.5 w-3.5" />
              Recommended Next Steps
            </h3>
            <ul className="space-y-1.5 text-xs text-slate-300">
              {recommendations.map((item, idx) => (
                <li key={idx} className="flex items-start gap-2">
                  <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-indigo-400" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </section>
  );
}
