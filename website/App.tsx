import React, { useState } from 'react';
import { Navbar } from './components/Navbar';
import { Hero } from './components/Hero';
import { DemoChat } from './components/DemoChat';
import { RoiCalculator } from './components/RoiCalculator';
import { ErrorBoundary } from './components/ErrorBoundary';
import { Impressum } from './components/Impressum';
import { Datenschutz } from './components/Datenschutz';

function App() {
  const [activeTab, setActiveTab] = useState('home');

  return (
    <div className="min-h-screen bg-[#050505] text-white font-sans selection:bg-brand-500/30">
      <Navbar activeTab={activeTab} setActiveTab={setActiveTab} />
      
      <main className="fade-in">
        {activeTab === 'home' && (
          <>
            <Hero onStartDemo={() => setActiveTab('demo')} />
            {/* Value Props Section could go here */}
            <div className="max-w-7xl mx-auto px-4 py-20 border-t border-white/5">
                <div className="flex flex-col md:flex-row justify-between items-end mb-12">
                    <div>
                        <h2 className="text-3xl font-bold mb-2">Why Local Intelligence?</h2>
                        <p className="text-gray-400 max-w-lg">The EU AI Act classifies general purpose AI models with systemic risk. Hosting locally removes the risk of third-party data processing.</p>
                    </div>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                     <div className="p-8 rounded-2xl bg-gradient-to-br from-gray-900 to-black border border-white/10">
                        <h3 className="text-xl font-bold mb-4 text-emerald-400">The "Sentinell" Advantage</h3>
                        <ul className="space-y-3 text-gray-300">
                            <li className="flex items-center gap-2">✓ No per-token costs</li>
                            <li className="flex items-center gap-2">✓ Low latency (Running on LAN)</li>
                            <li className="flex items-center gap-2">✓ Finetunable on your specific documents</li>
                            <li className="flex items-center gap-2">✓ Runs on consumer hardware (RTX 3060+)</li>
                        </ul>
                     </div>
                     <div className="p-8 rounded-2xl bg-gradient-to-br from-gray-900 to-black border border-white/10 opacity-60">
                         <h3 className="text-xl font-bold mb-4 text-red-400">The Public Cloud Risk</h3>
                        <ul className="space-y-3 text-gray-500">
                            <li className="flex items-center gap-2">✗ Data used for training models</li>
                            <li className="flex items-center gap-2">✗ API downtime and rate limits</li>
                            <li className="flex items-center gap-2">✗ Unpredictable pricing tiers</li>
                            <li className="flex items-center gap-2">✗ Legal gray areas in EU</li>
                        </ul>
                     </div>
                </div>
            </div>
          </>
        )}
        
        {activeTab === 'demo' && (
          <ErrorBoundary>
            <DemoChat />
          </ErrorBoundary>
        )}
        
        {activeTab === 'roi' && <RoiCalculator />}
        {activeTab === 'impressum' && <Impressum />}
        {activeTab === 'datenschutz' && <Datenschutz />}
      </main>

      <footer className="border-t border-white/10 py-12 bg-black mt-12">
        <div className="max-w-7xl mx-auto px-4 flex flex-col md:flex-row justify-between items-center text-gray-500 text-sm">
            <p>© 2024 Sentinell.ai - Sovereign Intelligence Solutions.</p>
            <div className="flex gap-6 mt-4 md:mt-0">
                <button onClick={() => setActiveTab('impressum')} className="hover:text-white">Impressum</button>
                <button onClick={() => setActiveTab('datenschutz')} className="hover:text-white">Datenschutz</button>
                <a href="#" className="hover:text-white">Contact Sales</a>
            </div>
        </div>
      </footer>
    </div>
  );
}

export default App;