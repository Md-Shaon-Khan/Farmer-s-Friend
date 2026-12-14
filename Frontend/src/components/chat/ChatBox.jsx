// Frontend/src/components/chat/ChatBox.jsx
import { useEffect, useRef, useState } from 'react';
import { API_BASE_URL } from '../../config.js';

const SUGGESTIONS = {
  none: [
    'ধানের ব্লাস্ট রোগ কী?',
    'ধানের পাতায় বাদামি দাগ হলে কী করব?',
    'ধান গাছ সুস্থ রাখব কীভাবে?',
    'ব্লাস্ট আর বাদামি দাগ রোগের পার্থক্য কী?',
  ],
  disease: [
    'এই রোগের লক্ষণ কী?',
    'এই রোগ কীভাবে ছড়ায়?',
    'এই রোগের প্রতিকার কী?',
    'এই রোগ প্রতিরোধ করব কীভাবে?',
  ],
  normal: [
    'ধান গাছ সুস্থ রাখব কীভাবে?',
    'সুস্থ গাছে রোগ প্রতিরোধে কী করব?',
    'ধানের রোগ আগে বোঝার উপায় কী?',
  ],
  other: [
    'ধানের পাতায় সাধারণত কী কী রোগ হয়?',
    'ধান গাছ সুস্থ রাখব কীভাবে?',
    'পাতা হলুদ হওয়ার কারণ কী?',
  ],
};

function suggestionsFor(label) {
  if (!label) return SUGGESTIONS.none;
  if (label === 'normal') return SUGGESTIONS.normal;
  if (label === 'other') return SUGGESTIONS.other;
  return SUGGESTIONS.disease;
}

// Turn plain-text URLs into safe links (no HTML is ever injected).
const URL_SPLIT = /(https?:\/\/[^\s)]+)/g;

function Linkified({ text }) {
  return String(text)
    .split(URL_SPLIT)
    .map((part, i) =>
      /^https?:\/\//.test(part) ? (
        <a key={i} href={part} target="_blank" rel="noopener noreferrer">
          {part}
        </a>
      ) : (
        part
      )
    );
}

export default function ChatBox({ label = null, labelName = '' }) {
  const [messages, setMessages] = useState([]);
  const [input, setInput] = useState('');
  const [busy, setBusy] = useState(false);
  const logRef = useRef(null);

  // A new classification result starts a fresh conversation.
  useEffect(() => {
    setMessages([]);
  }, [label]);

  useEffect(() => {
    const el = logRef.current;
    if (el) el.scrollTop = el.scrollHeight;
  }, [messages, busy]);

  async function send(text) {
    const question = text.trim();
    if (question.length < 2 || busy) return;

    setMessages((m) => [...m, { role: 'user', text: question }]);
    setInput('');
    setBusy(true);

    try {
      const res = await fetch(`${API_BASE_URL}/api/chat`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ question, label }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        throw new Error(
          typeof data.detail === 'string'
            ? data.detail
            : 'উত্তর আনা যায়নি। একটু পরে আবার চেষ্টা করুন।'
        );
      }
      setMessages((m) => [
        ...m,
        {
          role: 'bot',
          text: data.answer,
          sources: data.sources || [],
          references: data.references || [],
        },
      ]);
    } catch (e) {
      const text =
        e instanceof TypeError
          ? 'সার্ভারের সাথে সংযোগ করা যায়নি।'
          : e.message;
      setMessages((m) => [...m, { role: 'bot', error: true, text }]);
    } finally {
      setBusy(false);
    }
  }

  function onSubmit(e) {
    e.preventDefault();
    send(input);
  }

  return (
    <section className="chatbox" aria-label="প্রশ্ন করুন">
      <header className="chat-head">
        <h2>প্রশ্ন করুন</h2>
        {label && (
          <p className="chat-topic">
            ছবির ফলাফল: {labelName || label} (মডেলের অনুমান, নিশ্চিত নয়)
          </p>
        )}
      </header>

      {messages.length === 0 && !busy && (
        <p className="chat-empty">
          নিচের প্রশ্নগুলোতে ক্লিক করুন, অথবা নিজের প্রশ্ন লিখুন।
        </p>
      )}

      {(messages.length > 0 || busy) && (
        <div className="chat-log" ref={logRef} aria-live="polite">
          {messages.map((m, i) => (
            <div key={i} className={`msg ${m.role}${m.error ? ' error' : ''}`}>
              <div className="msg-text">{m.text}</div>

              {m.role === 'bot' && m.sources?.length > 0 && (
                <div className="msg-src">তথ্য: {m.sources.join(', ')}</div>
              )}

              {m.role === 'bot' && m.references?.length > 0 && (
                <details className="msg-refs">
                  <summary>সূত্র</summary>
                  <ol>
                    {m.references.map((r, j) => (
                      <li key={j}>
                        <Linkified text={r} />
                      </li>
                    ))}
                  </ol>
                </details>
              )}
            </div>
          ))}

          {busy && <div className="msg bot typing">উত্তর তৈরি হচ্ছে…</div>}
        </div>
      )}

      <div className="chat-suggest">
        {suggestionsFor(label).map((s) => (
          <button key={s} type="button" disabled={busy} onClick={() => send(s)}>
            {s}
          </button>
        ))}
      </div>

      <form className="chat-form" onSubmit={onSubmit}>
        <input
          value={input}
          onChange={(e) => setInput(e.target.value)}
          maxLength={500}
          placeholder="আপনার প্রশ্ন লিখুন…"
          aria-label="প্রশ্ন"
        />
        <button type="submit" disabled={busy || input.trim().length < 2}>
          পাঠান
        </button>
      </form>
    </section>
  );
}