export interface ChatMessage {
  role: 'user' | 'model';
  text: string;
  timestamp: Date;
  metadata?: {
    latency?: number; // ms, gemessen per performance.now()
  };
}