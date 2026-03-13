const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? 'http://localhost:8000';

export async function* streamLocalSimulation(
  history: { role: string; content: string }[],
  message: string
): AsyncGenerator<string> {
  const messages = [...history, { role: 'user', content: message }];

  const response = await fetch(`${BACKEND_URL}/chat/stream`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ messages, use_rag: false }),
  });

  if (!response.ok || !response.body) {
    throw new Error(`Backend error: ${response.status}`);
  }

  const reader = response.body.getReader();
  const decoder = new TextDecoder();

  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    const chunk = decoder.decode(value, { stream: true });
    if (chunk) yield chunk;
  }
}

// Lokale PII-Detection — kein externer Call, kein Datenaustritt
export function analyzeCompliance(text: string): {
  piiDetected: boolean;
  summary: string;
} {
  const patterns = [
    /\b[A-ZÄÖÜ][a-zäöü]+ [A-ZÄÖÜ][a-zäöü]+\b/,
    /\b[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-z]{2,}\b/,
    /\b(\+49|0049|0)[1-9][0-9\s\-\/]{7,14}\b/,
    /\b\d{2}\.\d{2}\.\d{4}\b/,
    /\b\d{5}\b/,
    /\b(IBAN|DE)\d{2}[ ]?\d{4}/,
  ];
  const matched = patterns.some(p => p.test(text));
  return { piiDetected: matched, summary: matched ? 'PII erkannt' : 'Kein PII' };
}