import { useEffect, useRef, useState } from 'react';
import {
  Bot, Loader2, MessageCircle, MessageSquareText, Newspaper, Send, Sparkles, X,
} from 'lucide-react';
import { askAssistant, getDailyDigest } from '../api/client';

const STARTER_MESSAGE = {
  role: 'assistant',
  text: 'Hi! Ask me about current SKU risk, disruptions, campaign outcomes, or revenue recovery.',
};

const SUGGESTED_QUESTIONS = [
  'Which SKUs have the highest risk?',
  'How many disruptions were recorded today?',
  'What were the campaign results this week?',
];

function SourceLabel({ source }) {
  const isAi = source === 'llm';
  const isLocal = source === 'local';
  return (
    <span className="inline-flex items-center gap-1 text-[10px] text-text-secondary">
      {isAi ? <Sparkles className="h-3 w-3 text-accent-purple" /> : <Bot className="h-3 w-3 text-accent-teal" />}
      {isAi ? 'AI-assisted · data-grounded' : isLocal ? 'NexCart quick reply' : 'Standard fallback · data-grounded'}
    </span>
  );
}

export default function AssistantWidget() {
  const [open, setOpen] = useState(false);
  const [activeTab, setActiveTab] = useState('chat');
  const [messages, setMessages] = useState([STARTER_MESSAGE]);
  const [draft, setDraft] = useState('');
  const [chatPending, setChatPending] = useState(false);
  const [digest, setDigest] = useState(null);
  const [digestPending, setDigestPending] = useState(false);
  const [digestError, setDigestError] = useState('');
  const [chatError, setChatError] = useState('');
  const endOfMessages = useRef(null);
  const inputRef = useRef(null);

  useEffect(() => {
    endOfMessages.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages, chatPending]);

  useEffect(() => {
    if (!open) return undefined;
    const handleKeyDown = (event) => {
      if (event.key === 'Escape') setOpen(false);
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [open]);

  useEffect(() => {
    if (open && activeTab === 'chat') inputRef.current?.focus();
  }, [open, activeTab]);

  const sendMessage = async (event) => {
    event.preventDefault();
    const message = draft.trim();
    if (!message || chatPending) return;

    setDraft('');
    setChatError('');
    setMessages((current) => [...current, { role: 'user', text: message }]);
    setChatPending(true);
    try {
      const response = await askAssistant(message);
      setMessages((current) => [
        ...current,
        { role: 'assistant', text: response.answer, source: response.source, notice: response.notice },
      ]);
    } catch (error) {
      setChatError(error.response?.data?.detail || 'Unable to reach the assistant. Please try again.');
    } finally {
      setChatPending(false);
    }
  };

  const loadDigest = async () => {
    setDigestPending(true);
    setDigestError('');
    try {
      setDigest(await getDailyDigest());
    } catch (error) {
      setDigestError(error.response?.data?.detail || 'Unable to load the daily brief. Please try again.');
    } finally {
      setDigestPending(false);
    }
  };

  return (
    <>
      {open && (
        <section
          className="fixed bottom-24 right-4 z-[70] flex h-[min(36rem,calc(100dvh-8rem))] w-[min(25rem,calc(100vw-2rem))] flex-col overflow-hidden rounded-2xl border border-border bg-bg-card shadow-2xl shadow-black/50 animate-fade-in sm:right-6"
          role="dialog"
          aria-label="NexCart operations assistant"
          aria-modal="false"
        >
          <header className="border-b border-border bg-bg-card px-4 pb-3 pt-4">
            <div className="flex items-start justify-between gap-3">
              <div className="flex items-center gap-3">
                <span className="flex h-10 w-10 items-center justify-center rounded-xl bg-accent-purple/15 text-accent-purple">
                  <Bot className="h-5 w-5" />
                </span>
                <div>
                  <h2 className="text-sm font-semibold text-text-primary">NexCart Assistant</h2>
                  <p className="mt-0.5 text-[11px] text-text-secondary">Grounded in your operational data</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => setOpen(false)}
                className="rounded-lg p-2 text-text-secondary transition-colors hover:bg-bg-hover hover:text-text-primary"
                aria-label="Close assistant"
              >
                <X className="h-4 w-4" />
              </button>
            </div>
            <div className="mt-4 grid grid-cols-2 gap-1 rounded-xl bg-bg-base p-1" role="tablist" aria-label="Assistant tools">
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'chat'}
                onClick={() => setActiveTab('chat')}
                className={`flex items-center justify-center gap-2 rounded-lg px-2 py-2 text-xs font-medium transition-colors ${activeTab === 'chat' ? 'bg-bg-hover text-text-primary' : 'text-text-secondary hover:text-text-primary'}`}
              >
                <MessageSquareText className="h-3.5 w-3.5" /> Ask a question
              </button>
              <button
                type="button"
                role="tab"
                aria-selected={activeTab === 'digest'}
                onClick={() => setActiveTab('digest')}
                className={`flex items-center justify-center gap-2 rounded-lg px-2 py-2 text-xs font-medium transition-colors ${activeTab === 'digest' ? 'bg-bg-hover text-text-primary' : 'text-text-secondary hover:text-text-primary'}`}
              >
                <Newspaper className="h-3.5 w-3.5" /> Daily brief
              </button>
            </div>
          </header>

          {activeTab === 'chat' ? (
            <>
              <div className="flex-1 space-y-4 overflow-y-auto px-4 py-4" aria-live="polite">
                {messages.map((message, index) => (
                  <div key={`${message.role}-${index}`} className={`flex ${message.role === 'user' ? 'justify-end' : 'justify-start'}`}>
                    <div className={`max-w-[88%] rounded-2xl px-3.5 py-3 ${message.role === 'user' ? 'rounded-br-md bg-accent-purple text-white' : 'rounded-bl-md border border-border bg-bg-base text-text-primary'}`}>
                      <p className="whitespace-pre-wrap text-xs leading-relaxed">{message.text}</p>
                      {message.source && <div className="mt-2 border-t border-border/70 pt-2"><SourceLabel source={message.source} /></div>}
                      {message.notice && <p className="mt-2 text-[10px] leading-relaxed text-accent-amber" role="status">{message.notice}</p>}
                    </div>
                  </div>
                ))}
                {chatPending && (
                  <div className="flex items-center gap-2 text-xs text-text-secondary" role="status">
                    <Loader2 className="h-3.5 w-3.5 animate-spin text-accent-purple" /> Checking the current snapshot…
                  </div>
                )}
                {chatError && <p className="rounded-lg border border-accent-danger/30 bg-accent-danger/10 p-3 text-xs text-accent-danger" role="alert">{chatError}</p>}
                {messages.length === 1 && !chatPending && (
                  <div className="space-y-2 pt-1">
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-text-secondary">Try asking</p>
                    {SUGGESTED_QUESTIONS.map((question) => (
                      <button key={question} type="button" onClick={() => setDraft(question)} className="block w-full rounded-lg border border-border bg-bg-base px-3 py-2 text-left text-[11px] text-text-secondary transition-colors hover:border-accent-purple/40 hover:text-text-primary">
                        {question}
                      </button>
                    ))}
                  </div>
                )}
                <div ref={endOfMessages} />
              </div>
              <form onSubmit={sendMessage} className="border-t border-border p-3">
                <div className="flex items-end gap-2 rounded-xl border border-border bg-bg-base p-2 focus-within:border-accent-purple/50">
                  <textarea
                    ref={inputRef}
                    value={draft}
                    onChange={(event) => setDraft(event.target.value)}
                    onKeyDown={(event) => {
                      if (event.key === 'Enter' && !event.shiftKey) {
                        event.preventDefault();
                        event.currentTarget.form?.requestSubmit();
                      }
                    }}
                    maxLength={600}
                    rows={1}
                    placeholder="Ask about NexCart operations…"
                    aria-label="Ask the NexCart assistant"
                    className="max-h-24 min-h-9 flex-1 resize-none bg-transparent px-1 py-2 text-xs text-text-primary outline-none placeholder:text-text-secondary/60"
                  />
                  <button
                    type="submit"
                    disabled={!draft.trim() || chatPending}
                    aria-label="Send message"
                    className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-accent-purple text-white transition-colors hover:bg-accent-purple/80 disabled:cursor-not-allowed disabled:opacity-40"
                  >
                    {chatPending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
                  </button>
                </div>
                <p className="mt-2 px-1 text-[10px] text-text-secondary">Uses approved operational metrics only · no customer data</p>
              </form>
            </>
          ) : (
            <div className="flex-1 overflow-y-auto p-4">
              {!digest && !digestPending && (
                <div className="flex h-full flex-col items-center justify-center text-center">
                  <span className="flex h-12 w-12 items-center justify-center rounded-2xl bg-accent-purple/15 text-accent-purple"><Newspaper className="h-5 w-5" /></span>
                  <h3 className="mt-4 text-sm font-semibold text-text-primary">Your rolling 24-hour brief</h3>
                  <p className="mt-2 max-w-[19rem] text-xs leading-relaxed text-text-secondary">A concise snapshot of risk exposure, signals, disruptions, and campaign activity. It only uses recorded NexCart data.</p>
                  <button type="button" onClick={loadDigest} className="mt-5 rounded-xl bg-accent-purple px-4 py-2.5 text-xs font-semibold text-white transition-colors hover:bg-accent-purple/80">Generate daily brief</button>
                  {digestError && <p className="mt-4 text-xs text-accent-danger" role="alert">{digestError}</p>}
                </div>
              )}
              {digestPending && <div className="flex h-full items-center justify-center gap-2 text-xs text-text-secondary" role="status"><Loader2 className="h-4 w-4 animate-spin text-accent-purple" /> Preparing the brief…</div>}
              {digest && !digestPending && (
                <article className="space-y-4 animate-fade-in">
                  <div>
                    <p className="text-[10px] font-semibold uppercase tracking-wider text-accent-purple">Rolling 24 hours</p>
                    <h3 className="mt-2 text-base font-semibold leading-snug text-text-primary">{digest.headline}</h3>
                    <p className="mt-3 text-xs leading-relaxed text-text-secondary">{digest.summary}</p>
                  </div>
                  <div className="rounded-xl border border-border bg-bg-base p-3">
                    <h4 className="mb-3 text-[10px] font-semibold uppercase tracking-wider text-text-secondary">Operational highlights</h4>
                    <ul className="space-y-3">
                      {digest.highlights.map((highlight, index) => (
                        <li key={`${highlight}-${index}`} className="flex gap-2.5 text-xs leading-relaxed text-text-primary">
                          <span className="mt-1 h-1.5 w-1.5 shrink-0 rounded-full bg-accent-purple" />{highlight}
                        </li>
                      ))}
                    </ul>
                  </div>
                  <div className="flex items-center justify-between gap-2">
                    <SourceLabel source={digest.source} />
                    <span className="text-[10px] text-text-secondary">{new Date(digest.generated_at).toLocaleTimeString([], { hour: 'numeric', minute: '2-digit' })}</span>
                  </div>
                  {digest.notice && <p className="rounded-lg border border-accent-amber/20 bg-accent-amber/5 p-3 text-[11px] leading-relaxed text-accent-amber" role="status">{digest.notice}</p>}
                  {digestError && <p className="text-xs text-accent-danger" role="alert">{digestError}</p>}
                  <button type="button" onClick={loadDigest} className="w-full rounded-xl border border-border px-3 py-2 text-xs font-medium text-text-secondary transition-colors hover:border-accent-purple/40 hover:text-text-primary">Refresh brief</button>
                </article>
              )}
            </div>
          )}
        </section>
      )}

      <button
        type="button"
        onClick={() => setOpen((current) => !current)}
        aria-label={open ? 'Close NexCart assistant' : 'Open NexCart assistant'}
        aria-expanded={open}
        className="fixed bottom-5 right-4 z-[70] flex h-14 w-14 items-center justify-center rounded-full bg-accent-purple text-white shadow-xl shadow-accent-purple/25 transition-all hover:scale-105 hover:bg-accent-purple/90 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-accent-purple sm:bottom-6 sm:right-6"
      >
        {open ? <X className="h-5 w-5" /> : <MessageCircle className="h-6 w-6" />}
        {!open && (
          <span className="absolute -left-28 top-1/2 -translate-y-1/2 rounded-lg border border-border bg-bg-card px-2.5 py-1.5 text-[10px] font-medium text-text-primary shadow-lg">
            NexCart Assistant
          </span>
        )}
      </button>
    </>
  );
}
