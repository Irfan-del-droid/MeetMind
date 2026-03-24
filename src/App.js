import React, { useState, useRef, useEffect, useCallback } from 'react';
import './App.css';

const WS_URL = process.env.REACT_APP_WS_URL || 'ws://localhost:8080/ws';

function App() {
  const [isListening, setIsListening] = useState(false);
  const [transcript, setTranscript] = useState([]);
  const [actionItems, setActionItems] = useState([]);
  const [decisions, setDecisions] = useState([]);
  const [responses, setResponses] = useState([]);
  const [status, setStatus] = useState('idle'); // idle | connecting | live | error
  const [interruptText, setInterruptText] = useState('');
  const [pulseLevel, setPulseLevel] = useState(0);

  const wsRef = useRef(null);
  const mediaStreamRef = useRef(null);
  const audioContextRef = useRef(null);
  const processorRef = useRef(null);
  const transcriptEndRef = useRef(null);

  useEffect(() => {
    transcriptEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [transcript]);

  const connectWebSocket = useCallback(() => {
    return new Promise((resolve, reject) => {
      const ws = new WebSocket(WS_URL);
      wsRef.current = ws;

      ws.onopen = () => {
        setStatus('live');
        resolve(ws);
      };

      ws.onmessage = (event) => {
        try {
          const msg = JSON.parse(event.data);
          if (msg.type === 'update') {
            const d = msg.data;
            if (d.transcript) {
              setTranscript(prev => [...prev, { text: d.transcript, time: new Date().toLocaleTimeString() }]);
            }
            if (d.action_items?.length) {
              setActionItems(prev => [...prev, ...d.action_items.map(a => ({ text: a, done: false, id: Date.now() + Math.random() }))]);
            }
            if (d.decisions?.length) {
              setDecisions(prev => [...prev, ...d.decisions.map(d => ({ text: d, id: Date.now() + Math.random() }))]);
            }
            if (d.response) {
              setResponses(prev => [...prev, { text: d.response, time: new Date().toLocaleTimeString() }]);
            }
          }
        } catch (e) { console.error('Parse error', e); }
      };

      ws.onerror = () => { setStatus('error'); reject(); };
      ws.onclose = () => { if (status !== 'idle') setStatus('idle'); };
    });
  }, [status]);

  const startListening = async () => {
    try {
      setStatus('connecting');
      const ws = await connectWebSocket();

      const stream = await navigator.mediaDevices.getUserMedia({ audio: { sampleRate: 16000, channelCount: 1 } });
      mediaStreamRef.current = stream;

      const audioContext = new AudioContext({ sampleRate: 16000 });
      audioContextRef.current = audioContext;

      const source = audioContext.createMediaStreamSource(stream);
      const processor = audioContext.createScriptProcessor(4096, 1, 1);
      processorRef.current = processor;

      processor.onaudioprocess = (e) => {
        if (ws.readyState !== WebSocket.OPEN) return;
        const inputData = e.inputBuffer.getChannelData(0);
        const rms = Math.sqrt(inputData.reduce((s, v) => s + v * v, 0) / inputData.length);
        setPulseLevel(Math.min(1, rms * 20));

        const pcm16 = new Int16Array(inputData.length);
        for (let i = 0; i < inputData.length; i++) {
          pcm16[i] = Math.max(-32768, Math.min(32767, inputData[i] * 32768));
        }
        const bytes = new Uint8Array(pcm16.buffer);
        let binary = '';
        bytes.forEach(b => binary += String.fromCharCode(b));
        const base64 = btoa(binary);
        ws.send(JSON.stringify({ type: 'audio', data: base64 }));
      };

      source.connect(processor);
      processor.connect(audioContext.destination);
      setIsListening(true);
    } catch (err) {
      console.error(err);
      setStatus('error');
    }
  };

  const stopListening = () => {
    processorRef.current?.disconnect();
    audioContextRef.current?.close();
    mediaStreamRef.current?.getTracks().forEach(t => t.stop());
    wsRef.current?.close();
    setIsListening(false);
    setStatus('idle');
    setPulseLevel(0);
  };

  const sendInterrupt = () => {
    if (!interruptText.trim() || wsRef.current?.readyState !== WebSocket.OPEN) return;
    wsRef.current.send(JSON.stringify({ type: 'text', data: interruptText }));
    setInterruptText('');
  };

  const toggleAction = (id) => {
    setActionItems(prev => prev.map(a => a.id === id ? { ...a, done: !a.done } : a));
  };

  const clearAll = () => {
    setTranscript([]);
    setActionItems([]);
    setDecisions([]);
    setResponses([]);
  };

  const statusColor = { idle: '#555', connecting: '#f0a500', live: '#00e676', error: '#ff4444' }[status];
  const statusLabel = { idle: 'Ready', connecting: 'Connecting...', live: 'LIVE', error: 'Error' }[status];

  return (
    <div className="app">
      <header className="header">
        <div className="logo">
          <span className="logo-icon">◈</span>
          <span className="logo-text">MeetMind</span>
          <span className="logo-sub">AI Co-Pilot</span>
        </div>
        <div className="status-bar">
          <span className="status-dot" style={{ background: statusColor, boxShadow: `0 0 8px ${statusColor}` }}></span>
          <span className="status-label">{statusLabel}</span>
        </div>
        <button className="clear-btn" onClick={clearAll}>Clear Session</button>
      </header>

      <div className="controls">
        <button
          className={`mic-btn ${isListening ? 'mic-active' : ''}`}
          onClick={isListening ? stopListening : startListening}
          style={{ '--pulse': pulseLevel }}
        >
          <span className="mic-icon">{isListening ? '⏹' : '🎙'}</span>
          <span>{isListening ? 'Stop Meeting' : 'Start Meeting'}</span>
          {isListening && <span className="live-badge">LIVE</span>}
        </button>

        <div className="interrupt-bar">
          <input
            className="interrupt-input"
            placeholder="Ask MeetMind something... (e.g. 'What did we decide about budget?')"
            value={interruptText}
            onChange={e => setInterruptText(e.target.value)}
            onKeyDown={e => e.key === 'Enter' && sendInterrupt()}
            disabled={!isListening}
          />
          <button className="send-btn" onClick={sendInterrupt} disabled={!isListening}>Ask ↵</button>
        </div>
      </div>

      <div className="panels">
        {/* Transcript Panel */}
        <div className="panel panel-transcript">
          <div className="panel-header">
            <span className="panel-icon">📝</span>
            <span>Live Transcript</span>
            <span className="panel-count">{transcript.length}</span>
          </div>
          <div className="panel-body">
            {transcript.length === 0 && <div className="empty-state">Transcript will appear here as the meeting progresses...</div>}
            {transcript.map((t, i) => (
              <div key={i} className="transcript-item">
                <span className="transcript-time">{t.time}</span>
                <span className="transcript-text">{t.text}</span>
              </div>
            ))}
            <div ref={transcriptEndRef} />
          </div>
        </div>

        {/* Action Items Panel */}
        <div className="panel panel-actions">
          <div className="panel-header">
            <span className="panel-icon">✅</span>
            <span>Action Items</span>
            <span className="panel-count">{actionItems.filter(a => !a.done).length} open</span>
          </div>
          <div className="panel-body">
            {actionItems.length === 0 && <div className="empty-state">Action items will be detected automatically...</div>}
            {actionItems.map(a => (
              <div key={a.id} className={`action-item ${a.done ? 'done' : ''}`} onClick={() => toggleAction(a.id)}>
                <span className="checkbox">{a.done ? '☑' : '☐'}</span>
                <span>{a.text}</span>
              </div>
            ))}
          </div>
        </div>

        {/* Decisions Panel */}
        <div className="panel panel-decisions">
          <div className="panel-header">
            <span className="panel-icon">⚡</span>
            <span>Key Decisions</span>
            <span className="panel-count">{decisions.length}</span>
          </div>
          <div className="panel-body">
            {decisions.length === 0 && <div className="empty-state">Key decisions made in the meeting will appear here...</div>}
            {decisions.map(d => (
              <div key={d.id} className="decision-item">
                <span className="decision-bullet">▸</span>
                <span>{d.text}</span>
              </div>
            ))}
          </div>
        </div>

        {/* MeetMind Responses */}
        <div className="panel panel-responses">
          <div className="panel-header">
            <span className="panel-icon">◈</span>
            <span>MeetMind Answers</span>
            <span className="panel-count">{responses.length}</span>
          </div>
          <div className="panel-body">
            {responses.length === 0 && <div className="empty-state">Ask MeetMind questions and it will answer here...</div>}
            {responses.map((r, i) => (
              <div key={i} className="response-item">
                <span className="response-time">{r.time}</span>
                <span className="response-text">{r.text}</span>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
