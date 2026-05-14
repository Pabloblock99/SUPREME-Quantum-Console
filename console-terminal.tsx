import React, { useState, useRef, useEffect } from "react";
import { useExecuteTerminalCommand } from "@workspace/api-client-react";
import { Terminal, Trash2, Loader2 } from "lucide-react";

interface TerminalLine {
  id: number;
  type: "input" | "output" | "error" | "system";
  content: string;
}

let lineCounter = 0;

const WELCOME: TerminalLine[] = [
  { id: ++lineCounter, type: "system", content: "Quantum Crypto Console v1.0.0" },
  { id: ++lineCounter, type: "system", content: "Quantum Simulation Engine ready | Type 'help' for commands" },
  { id: ++lineCounter, type: "system", content: "─────────────────────────────────────────────────" },
];

export function ConsoleTerminal() {
  const [lines, setLines] = useState<TerminalLine[]>(WELCOME);
  const [input, setInput] = useState("");
  const [history, setHistory] = useState<string[]>([]);
  const [historyIdx, setHistoryIdx] = useState(-1);
  const outputRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLInputElement>(null);

  const execMutation = useExecuteTerminalCommand();

  useEffect(() => {
    if (outputRef.current) {
      outputRef.current.scrollTop = outputRef.current.scrollHeight;
    }
  }, [lines]);

  const addLine = (type: TerminalLine["type"], content: string) => {
    setLines((prev) => [...prev, { id: ++lineCounter, type, content }]);
  };

  const parseCommand = (raw: string): { command: string; args: string[] } => {
    const parts = raw.trim().split(/\s+/);
    const command = parts[0] ?? "";
    const args = parts.slice(1);
    return { command, args };
  };

  const handleSubmit = async () => {
    const trimmed = input.trim();
    if (!trimmed) return;

    addLine("input", trimmed);
    setHistory((h) => [trimmed, ...h].slice(0, 50));
    setHistoryIdx(-1);
    setInput("");

    if (trimmed === "clear") {
      setLines(WELCOME);
      return;
    }

    const { command, args } = parseCommand(trimmed);

    execMutation.mutate(
      { data: { command, args } },
      {
        onSuccess: (res) => {
          if (res.output === "__CLEAR__") {
            setLines(WELCOME);
          } else {
            const outputLines = res.output.split("\n");
            outputLines.forEach((line) => addLine("output", line));
          }
        },
        onError: () => {
          addLine("error", `Command failed: "${trimmed}"`);
        },
      }
    );
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === "Enter") {
      handleSubmit();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      const newIdx = Math.min(historyIdx + 1, history.length - 1);
      setHistoryIdx(newIdx);
      setInput(history[newIdx] ?? "");
    } else if (e.key === "ArrowDown") {
      e.preventDefault();
      const newIdx = Math.max(historyIdx - 1, -1);
      setHistoryIdx(newIdx);
      setInput(newIdx === -1 ? "" : history[newIdx] ?? "");
    } else if (e.key === "Tab") {
      e.preventDefault();
      const cmds = ["help", "prices", "market", "trending", "quantum rng", "quantum qkd", "quantum grover", "quantum hash", "wallet create", "blockchain", "clear", "version", "uptime"];
      const match = cmds.find((c) => c.startsWith(input) && c !== input);
      if (match) setInput(match);
    }
  };

  const getLineColor = (type: TerminalLine["type"]) => {
    switch (type) {
      case "input": return "text-emerald-400";
      case "output": return "text-gray-300";
      case "error": return "text-red-400";
      case "system": return "text-indigo-400";
    }
  };

  const getLinePrefix = (type: TerminalLine["type"]) => {
    switch (type) {
      case "input": return "qcrypto> ";
      case "output": return "  ";
      case "error": return "  [ERR] ";
      case "system": return "  ";
    }
  };

  return (
    <div className="glass-panel rounded-xl flex flex-col">
      <div className="p-4 border-b border-white/10 flex justify-between items-center">
        <h2 className="text-lg font-bold flex items-center gap-2">
          <Terminal className="w-4 h-4 text-amber-400" />
          Console Terminal
        </h2>
        <button
          onClick={() => setLines(WELCOME)}
          className="text-muted-foreground hover:text-foreground transition-colors text-sm flex items-center gap-1.5 font-mono"
          data-testid="button-clear-terminal"
        >
          <Trash2 className="w-3.5 h-3.5" /> Clear
        </button>
      </div>

      <div
        ref={outputRef}
        className="bg-black/70 h-56 overflow-y-auto p-4 font-mono text-xs leading-relaxed scrollbar-thin scrollbar-thumb-white/20 scrollbar-track-transparent"
        style={{ scrollbarWidth: "thin" }}
        onClick={() => inputRef.current?.focus()}
      >
        {lines.map((line) => (
          <div key={line.id} className={`whitespace-pre-wrap ${getLineColor(line.type)}`}>
            <span className="opacity-60">{getLinePrefix(line.type)}</span>
            {line.content}
          </div>
        ))}
        {execMutation.isPending && (
          <div className="text-amber-400 flex items-center gap-2">
            <Loader2 className="w-3 h-3 animate-spin" />
            <span>Executing...</span>
          </div>
        )}
      </div>

      <div className="border-t border-white/10 px-4 py-3 flex items-center gap-2 bg-black/40">
        <span className="text-emerald-400 font-mono text-xs select-none">qcrypto&gt;</span>
        <input
          ref={inputRef}
          type="text"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={handleKeyDown}
          placeholder="Enter command... (Tab to autocomplete, ↑↓ for history)"
          className="flex-1 bg-transparent outline-none text-emerald-400 font-mono text-xs placeholder:text-muted-foreground/40 caret-emerald-400"
          disabled={execMutation.isPending}
          autoComplete="off"
          spellCheck={false}
          data-testid="input-terminal"
        />
      </div>
    </div>
  );
}
