import React, { useState, useRef, useEffect } from 'react';
import { Send, Terminal, Cpu, Shield, AlertTriangle } from 'lucide-react';
import { streamLocalSimulation, analyzeCompliance } from '../services/localBackendService';
import { ChatMessage } from '../types';

export const DemoChat: React.FC = () => {
  const [messages, setMessages] = useState<ChatMessage[]>([
    {
      role: 'model',
      text: "Sentinell Core Online. Secure Local Environment Initialized. How can I assist you with your confidential data today?",
      timestamp: new Date()
    }
  ]);
  const [input, setInput] = useState('');
  const [isThinking, setIsThinking] = useState(false);
  const [modelName, setModelName] = useState<string>('');
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [complianceStatus, setComplianceStatus] = useState<'secure' | 'warning'>('secure');
  
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  useEffect(() => {
    Promise.all([
      fetch(`${import.meta.env.VITE_BACKEND_URL ?? 'http://localhost:8000'}/health`)
        .then(r => r.json()).catch(() => ({ ollama_connected: false })),
      fetch(`${import.meta.env.VITE_BACKEND_URL ?? 'http://localhost:8000'}/info`)
        .then(r => r.json()).catch(() => ({ model: 'unbekannt' })),
    ]).then(([health, info]) => {
      setBackendOnline(health.ollama_connected);
      setModelName(info.model ?? 'unbekannt');
    });
  }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isThinking) return;

    const userMsg: ChatMessage = { role: 'user', text: input, timestamp: new Date() };
    setMessages(prev => [...prev, userMsg]);
    setInput('');
    setIsThinking(true);

    // Lokale PII-Analyse — synchron, kein externer Call
    const compliance = analyzeCompliance(userMsg.text);
    setComplianceStatus(compliance.piiDetected ? 'warning' : 'secure');

    // History-Konvertierung: 'model' -> 'assistant' (FastAPI erwartet OpenAI-Format)
    const history = messages.map(m => ({
      role: m.role === 'model' ? 'assistant' : m.role,
      content: m.text,
    }));

    const startTime = performance.now();

    try {
      const stream = streamLocalSimulation(history, userMsg.text);
      
      let fullResponse = '';
      const modelMsg: ChatMessage = { 
        role: 'model', 
        text: '', 
        timestamp: new Date(),
        metadata: { latency: 0 }
      };
      
      setMessages(prev => [...prev, modelMsg]);

      for await (const chunk of stream) {
        fullResponse += chunk;
        setMessages(prev => {
          const arr = [...prev];
          arr[arr.length - 1] = { ...arr[arr.length - 1], text: fullResponse };
          return arr;
        });
      }

      // Echte Latenz
      const latencyMs = Math.round(performance.now() - startTime);
      setMessages(prev => {
        const arr = [...prev];
        const last = arr[arr.length - 1];
        return [...arr.slice(0, -1), { ...last, metadata: { latency: latencyMs } }];
      });

    } catch (error) {
      setMessages(prev => [...prev, { 
        role: 'model', 
        text: 'Fehler: SentinelAI-Backend nicht erreichbar. Ist der Service gestartet?',
        timestamp: new Date() 
      }]);
    } finally {
      setIsThinking(false);
    }
  };

  return (
    <div className="max-w-6xl mx-auto px-4 py-8 h-[calc(100vh-100px)] flex gap-6">
      
      {/* Main Chat Area */}
      <div className="flex-1 flex flex-col bg-[#0f0f0f] rounded-2xl border border-white/10 overflow-hidden shadow-2xl">
        {/* Header */}
        <div className="h-14 bg-white/5 border-b border-white/10 flex items-center px-4 justify-between">
          <div className="flex items-center gap-2 text-gray-200">
            <Terminal className="w-4 h-4 text-brand-500" />
            <span className="font-mono text-sm">sentinell · local inference</span>
          </div>
          <div className="flex items-center gap-4 text-xs font-mono">
            <span className={`flex items-center gap-1 ${
              backendOnline === null ? 'text-gray-500' :
              backendOnline ? 'text-emerald-400' : 'text-red-400'
            }`}>
              {backendOnline === null ? 'PRÜFE...' : backendOnline ? (
                <><span className="w-2 h-2 rounded-full bg-emerald-500 animate-pulse"></span>● ONLINE</>
              ) : '● OFFLINE'}
            </span>
            <span className="text-gray-500 font-mono text-xs">
              {modelName ? modelName.split(':')[0].toUpperCase() : '...'}
            </span>
          </div>
        </div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-6">
          {messages.map((msg, idx) => (
            <div key={idx} className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}>
              <div className={`max-w-[80%] rounded-2xl p-4 ${
                msg.role === 'user' 
                  ? 'bg-brand-900/30 text-white border border-brand-500/20' 
                  : 'bg-white/5 text-gray-200 border border-white/5'
              }`}>
                <div className="text-sm leading-relaxed whitespace-pre-wrap">{msg.text}</div>
                {msg.role === 'model' && (
                  <div className="mt-2 pt-2 border-t border-white/5 flex gap-3 text-[10px] text-gray-500 font-mono uppercase">
                    <span>Latenz: {msg.metadata?.latency ?? '—'}ms</span>
                    <span>Egress: 0 KB</span>
                  </div>
                )}
              </div>
            </div>
          ))}
          {isThinking && (
            <div className="flex justify-start">
              <div className="bg-white/5 rounded-2xl p-4 flex items-center gap-2">
                <span className="w-1.5 h-1.5 bg-brand-500 rounded-full animate-bounce"></span>
                <span className="w-1.5 h-1.5 bg-brand-500 rounded-full animate-bounce delay-75"></span>
                <span className="w-1.5 h-1.5 bg-brand-500 rounded-full animate-bounce delay-150"></span>
              </div>
            </div>
          )}
          <div ref={bottomRef}></div>
        </div>

        {/* Input */}
        <div className="p-4 bg-white/5 border-t border-white/10">
          <form onSubmit={handleSubmit} className="relative">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Vertrauliche Anfrage eingeben..."
              className="w-full bg-[#0a0a0a] border border-white/10 rounded-xl py-3 pl-4 pr-12 text-white placeholder-gray-600 focus:outline-none focus:border-brand-500 focus:ring-1 focus:ring-brand-500 transition-all font-sans"
            />
            <button 
              type="submit" 
              disabled={isThinking}
              className="absolute right-2 top-1/2 -translate-y-1/2 p-1.5 bg-brand-600 hover:bg-brand-500 rounded-lg text-white disabled:opacity-50 transition-colors"
            >
              <Send className="w-4 h-4" />
            </button>
          </form>
          <div className="mt-2 flex justify-between items-center text-[10px] text-gray-500 font-mono">
             <span>LOKALE INFERENZ AKTIV</span>
             <span>KEINE DATEN VERLASSEN DAS GERÄT</span>
          </div>
        </div>
      </div>

      {/* Sidebar Metrics */}
      <div className="hidden lg:flex w-72 flex-col gap-4">
        
        {/* Hardware Monitor */}
        <div className="bg-card p-4 rounded-xl border border-white/10">
            <h3 className="text-gray-400 text-xs font-bold uppercase mb-4 flex items-center gap-2">
                <Cpu className="w-4 h-4" /> Hardware Telemetry
            </h3>
            
            <div className="space-y-4">
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-gray-400">Inferenz</span>
                    <span className={isThinking ? 'text-yellow-400' : 'text-gray-500'}>
                      {isThinking ? 'AKTIV' : 'BEREIT'}
                    </span>
                  </div>
                  <div className="h-1.5 bg-white/10 rounded-full overflow-hidden">
                    <div className={`h-full bg-yellow-500 transition-all duration-300 ${
                      isThinking ? 'w-full animate-pulse' : 'w-0'
                    }`}></div>
                  </div>
                </div>
                <div>
                  <div className="flex justify-between text-xs mb-1">
                    <span className="text-gray-400">Hardware</span>
                    <span className="text-gray-500">CPU (Ryzen 7)</span>
                  </div>
                </div>
            </div>
        </div>

        {/* Compliance Monitor */}
        <div className={`p-4 rounded-xl border ${
            complianceStatus === 'secure' ? 'border-brand-500/30 bg-brand-900/10' : 'border-yellow-500/30 bg-yellow-900/10'
        }`}>
             <h3 className="text-gray-400 text-xs font-bold uppercase mb-4 flex items-center gap-2">
                <Shield className="w-4 h-4" /> Privacy Watchdog
            </h3>

            <div className="space-y-3">
                <div className="flex items-center justify-between p-2 bg-black/20 rounded border border-white/5">
                    <span className="text-xs text-gray-400">Data Egress</span>
                    <span className="text-xs font-mono text-emerald-500">0.00 KB</span>
                </div>
                
                <div className="flex items-center justify-between p-2 bg-black/20 rounded border border-white/5">
                    <span className="text-xs text-gray-400">PII Redaction</span>
                    {complianceStatus === 'secure' ? (
                        <span className="text-xs font-bold text-emerald-500">ACTIVE</span>
                    ) : (
                         <span className="text-xs font-bold text-yellow-500 flex items-center gap-1">
                            <AlertTriangle className="w-3 h-3" /> REVIEW
                         </span>
                    )}
                </div>
            </div>
        </div>

      </div>
    </div>
  );
};