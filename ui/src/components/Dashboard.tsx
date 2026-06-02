import React, { useEffect, useMemo, useState } from 'react';
import {
  Activity,
  Brain,
  CheckCircle2,
  Cloud,
  Cpu,
  Database,
  GitBranch,
  GraduationCap,
  Network,
  Play,
  Send,
  ShieldCheck,
  Sparkles,
  Terminal,
} from 'lucide-react';
import { cosConfig } from '../config';
import { useWebSocket } from '../hooks/useWebSocket';

type ProviderStatus = {
  provider: string;
  model: string;
  base_url: string;
  healthy: boolean;
  requires_api_key?: boolean;
  api_key_configured?: boolean;
};

type AgentStatus = {
  id: string;
  name: string;
  role: string;
  state: string;
  trust: number;
  tier: string;
  domain: string;
  learning: string;
};

type RuntimeStatus = {
  uptime_seconds: number;
  cognitive_state: string;
  provider: ProviderStatus;
  agents: AgentStatus[];
  memory: Record<string, Record<string, number | string>>;
  projects: Array<{
    id: string;
    name: string;
    status: string;
    progress: number;
    tasks_total: number;
    tasks_done: number;
  }>;
  events: Array<{
    event: string;
    message: string;
    level: string;
  }>;
};

type TaskRunResult = {
  status: string;
  confidence: number;
  report: string;
  verification_gates: string[];
  steps: Array<{
    id: string;
    agent: string;
    title: string;
    status: string;
    result: string;
  }>;
};

const fallbackRuntime: RuntimeStatus = {
  uptime_seconds: 0,
  cognitive_state: 'connecting',
  provider: {
    provider: 'ollama',
    model: 'gemma4:latest',
    base_url: 'http://localhost:11434',
    healthy: false,
  },
  agents: [],
  memory: {},
  projects: [],
  events: [],
};

export const Dashboard: React.FC = () => {
  const { messages, status, sendMessage } = useWebSocket(cosConfig.wsUrl);
  const [input, setInput] = useState('Build a secure task planner and explain the agent steps.');
  const [runtime, setRuntime] = useState<RuntimeStatus>(fallbackRuntime);
  const [sendError, setSendError] = useState('');
  const [taskResult, setTaskResult] = useState<TaskRunResult | null>(null);
  const [taskRunning, setTaskRunning] = useState(false);

  useEffect(() => {
    let active = true;

    const loadRuntime = () => {
      fetch(`${cosConfig.apiBase}/api/runtime/status`)
        .then((response) => response.json())
        .then((data: RuntimeStatus) => {
          if (active) {
            setRuntime(data);
          }
        })
        .catch(() => {
          if (active) {
            setRuntime(fallbackRuntime);
          }
        });
    };

    loadRuntime();
    const timer = window.setInterval(loadRuntime, 4000);
    return () => {
      active = false;
      window.clearInterval(timer);
    };
  }, []);

  const websocketReady = status === 'Connected';
  const provider = runtime.provider;
  const liveEvents = useMemo(() => {
    const socketEvents = messages.slice(-4).map((message) => ({
      event: 'cos.event.websocket.message',
      message: JSON.stringify(message),
      level: 'success',
    }));
    return [...runtime.events, ...socketEvents].slice(-9);
  }, [messages, runtime.events]);

  const handleSend = () => {
    if (!input.trim()) {
      return;
    }

    const sent = sendMessage({ intent: input });
    if (sent) {
      setInput('');
      setSendError('');
    } else {
      setSendError('WebSocket is not connected.');
    }
  };

  const runDemoTask = () => {
    setTaskRunning(true);
    setTaskResult(null);
    fetch(`${cosConfig.apiBase}/api/tasks/run`, {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        intent: 'Prepare COS for a public GitHub release with Gemma-backed agents, reliable validation, and a polished dashboard.',
        domain: 'software release',
        complexity: 8,
        quality_required: 0.92,
      }),
    })
      .then((response) => {
        if (!response.ok) {
          throw new Error(`Task failed with ${response.status}`);
        }
        return response.json();
      })
      .then((data: TaskRunResult) => setTaskResult(data))
      .catch((error: Error) =>
        setTaskResult({
          status: 'failed',
          confidence: 0,
          report: error.message,
          verification_gates: [],
          steps: [],
        }),
      )
      .finally(() => setTaskRunning(false));
  };

  return (
    <div className="min-h-screen bg-dark text-gray-200 font-sans">
      <header className="border-b border-dark-border bg-dark-surface/95 px-5 py-4">
        <div className="flex flex-col gap-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-3">
            <div className="grid h-10 w-10 place-items-center rounded border border-blue-500/40 bg-blue-500/10">
              <Brain className="text-accent" size={22} />
            </div>
            <div>
              <h1 className="text-xl font-semibold tracking-tight text-white">Cognitive Operating System</h1>
              <p className="text-sm text-gray-400">Local-first multi-agent orchestration powered by Gemma/Ollama.</p>
            </div>
          </div>

          <div className="grid grid-cols-2 gap-2 text-xs sm:flex sm:items-center">
            <StatusPill label="API" ok={runtime.cognitive_state !== 'connecting'} />
            <StatusPill label="WebSocket" ok={websocketReady} />
            <StatusPill label={provider.model} ok={provider.healthy} />
            <span className="flex items-center gap-2 rounded border border-dark-border bg-dark px-3 py-2 text-gray-400">
              <Activity size={15} />
              {Math.round(runtime.uptime_seconds)}s uptime
            </span>
          </div>
        </div>
      </header>

      <main className="grid gap-4 p-4 xl:grid-cols-[320px_minmax(0,1fr)_360px]">
        <section className="space-y-4">
          <Panel title="AI Provider" icon={<Cpu size={16} />}>
            <div className="space-y-3 text-sm">
              <div className="flex items-center justify-between">
                <span className="flex items-center gap-2 text-gray-300">
                  {provider.provider === 'ollama' ? <Cpu size={15} /> : <Cloud size={15} />}
                  {provider.provider}
                </span>
                <span className={provider.healthy ? 'text-green-400' : 'text-yellow-400'}>
                  {provider.healthy ? 'Ready' : 'Waiting'}
                </span>
              </div>
              <div className="rounded border border-dark-border bg-dark p-3 font-mono text-xs text-blue-300">
                <div>{provider.model}</div>
                <div className="mt-1 break-all text-gray-500">{provider.base_url}</div>
              </div>
            </div>
          </Panel>

          <Panel title="Memory Systems" icon={<Database size={16} />}>
            <div className="space-y-3">
              {Object.entries(runtime.memory).map(([name, detail]) => (
                <div key={name} className="rounded border border-dark-border bg-dark p-3">
                  <div className="flex items-center justify-between text-sm">
                    <span className="capitalize text-gray-300">{name}</span>
                    <span className="text-green-400">{String(detail.status)}</span>
                  </div>
                  <div className="mt-2 flex gap-2 text-xs text-gray-500">
                    {Object.entries(detail)
                      .filter(([key]) => key !== 'status')
                      .map(([key, value]) => (
                        <span key={key} className="rounded bg-dark-border px-2 py-1">
                          {key}: {String(value)}
                        </span>
                      ))}
                  </div>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Project Progress" icon={<GitBranch size={16} />}>
            {runtime.projects.map((project) => (
              <div key={project.id} className="space-y-2 rounded border border-dark-border bg-dark p-3">
                <div className="flex items-center justify-between text-sm">
                  <span className="text-gray-200">{project.name}</span>
                  <span className="text-blue-300">{project.progress}%</span>
                </div>
                <div className="h-2 overflow-hidden rounded bg-dark-border">
                  <div className="h-full bg-accent" style={{ width: `${project.progress}%` }} />
                </div>
                <div className="text-xs text-gray-500">
                  {project.tasks_done}/{project.tasks_total} tasks completed
                </div>
              </div>
            ))}
          </Panel>

          <Panel title="Demo Task" icon={<Play size={16} />}>
            <button
              onClick={runDemoTask}
              disabled={taskRunning}
              className="flex w-full items-center justify-center gap-2 rounded bg-accent px-3 py-2 text-sm font-medium text-white transition-colors hover:bg-blue-600 disabled:cursor-not-allowed disabled:opacity-60"
            >
              <Play size={16} />
              {taskRunning ? 'Running COS task...' : 'Run release task'}
            </button>
            {taskResult && (
              <div className="mt-3 space-y-3 rounded border border-dark-border bg-dark p-3 text-sm">
                <div className="flex items-center justify-between">
                  <span className={taskResult.status === 'completed' ? 'text-green-400' : 'text-yellow-400'}>
                    {taskResult.status}
                  </span>
                  <span className="text-blue-300">{Math.round(taskResult.confidence * 100)}% confidence</span>
                </div>
                <div className="max-h-44 overflow-auto whitespace-pre-wrap text-xs text-gray-300">
                  {taskResult.report}
                </div>
                <div className="space-y-1">
                  {taskResult.steps.map((step) => (
                    <div key={step.id} className="rounded bg-black/20 px-2 py-1 text-xs text-gray-400">
                      {step.agent}: {step.title}
                    </div>
                  ))}
                </div>
              </div>
            )}
          </Panel>
        </section>

        <section className="flex min-h-[620px] flex-col overflow-hidden rounded border border-dark-border bg-dark-surface">
          <div className="border-b border-dark-border bg-black/20 p-4">
            <div className="flex items-center gap-2">
              <Terminal size={16} className="text-gray-400" />
              <h2 className="text-sm font-semibold uppercase tracking-wider text-gray-400">Live Cognition Console</h2>
            </div>
          </div>

          <div className="flex-1 space-y-3 overflow-auto p-4 font-mono text-sm">
            {liveEvents.map((item, index) => (
              <div key={`${item.event}-${index}`} className="rounded border border-dark-border bg-dark p-3">
                <div className="mb-1 flex items-center gap-2 text-xs text-gray-500">
                  {item.level === 'success' ? <CheckCircle2 size={14} className="text-green-400" /> : <Sparkles size={14} />}
                  {item.event}
                </div>
                <div className="break-words text-green-300">{item.message}</div>
              </div>
            ))}
            {liveEvents.length === 0 && <div className="text-gray-600">Awaiting runtime events...</div>}
          </div>

          <div className="border-t border-dark-border p-4">
            <div className="flex gap-2">
              <input
                type="text"
                value={input}
                onChange={(event) => setInput(event.target.value)}
                onKeyDown={(event) => event.key === 'Enter' && handleSend()}
                placeholder="Send an intent to COS..."
                className="min-w-0 flex-1 rounded border border-dark-border bg-dark px-3 py-2 text-sm text-white outline-none focus:border-accent"
              />
              <button
                onClick={handleSend}
                title="Send intent"
                className="grid h-10 w-10 place-items-center rounded bg-accent text-white transition-colors hover:bg-blue-600"
              >
                <Send size={18} />
              </button>
            </div>
            {sendError && <div className="mt-2 text-xs text-yellow-400">{sendError}</div>}
          </div>
        </section>

        <section className="space-y-4">
          <Panel title="Agent Ecology" icon={<Network size={16} />}>
            <div className="space-y-3">
              {runtime.agents.map((agent) => (
                <div key={agent.id} className="rounded border border-dark-border bg-dark p-3">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <div className="font-mono text-sm text-gray-100">{agent.name.toUpperCase()}</div>
                      <div className="mt-1 text-xs text-gray-500">{agent.role}</div>
                    </div>
                    <span className="rounded bg-dark-border px-2 py-1 text-xs text-blue-300">{agent.state}</span>
                  </div>
                  <div className="mt-3 grid grid-cols-3 gap-2 text-xs">
                    <Metric label="trust" value={agent.trust.toFixed(2)} />
                    <Metric label="tier" value={agent.tier} />
                    <Metric label="domain" value={agent.domain} />
                  </div>
                  <div className="mt-3 flex gap-2 rounded bg-black/20 p-2 text-xs text-gray-400">
                    <GraduationCap size={14} className="mt-0.5 shrink-0 text-green-400" />
                    <span>{agent.learning}</span>
                  </div>
                </div>
              ))}
            </div>
          </Panel>

          <Panel title="Release Posture" icon={<ShieldCheck size={16} />}>
            <div className="space-y-2 text-sm">
              <CheckLine text="Local LLM and hosted API providers are configurable." />
              <CheckLine text="Frontend build and lint pass with Tailwind 4." />
              <CheckLine text="Validation scripts cover Phase 1 and Phase 2 workflows." />
              <CheckLine text="Generated files and local environments are ignored for GitHub." />
            </div>
          </Panel>
        </section>
      </main>
    </div>
  );
};

const Panel = ({ title, icon, children }: { title: string; icon: React.ReactNode; children: React.ReactNode }) => (
  <section className="rounded border border-dark-border bg-dark-surface p-4">
    <h2 className="mb-4 flex items-center gap-2 text-sm font-semibold uppercase tracking-wider text-gray-400">
      {icon}
      {title}
    </h2>
    {children}
  </section>
);

const StatusPill = ({ label, ok }: { label: string; ok: boolean }) => (
  <span className="flex items-center gap-2 rounded border border-dark-border bg-dark px-3 py-2 text-gray-300">
    <span className={`h-2 w-2 rounded-full ${ok ? 'bg-green-400' : 'bg-yellow-400'}`} />
    {label}
  </span>
);

const Metric = ({ label, value }: { label: string; value: string }) => (
  <div className="min-w-0 rounded bg-dark-border p-2">
    <div className="text-gray-500">{label}</div>
    <div className="truncate text-gray-200">{value}</div>
  </div>
);

const CheckLine = ({ text }: { text: string }) => (
  <div className="flex gap-2 rounded border border-dark-border bg-dark p-2 text-gray-300">
    <CheckCircle2 size={15} className="mt-0.5 shrink-0 text-green-400" />
    <span>{text}</span>
  </div>
);
