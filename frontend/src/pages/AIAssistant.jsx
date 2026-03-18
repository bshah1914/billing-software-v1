import React, { useState, useRef, useEffect } from 'react';
import { useMutation } from '@tanstack/react-query';
import {
  PaperAirplaneIcon,
  SparklesIcon,
  UserIcon,
  DocumentTextIcon,
  CurrencyRupeeIcon,
  ChartBarIcon,
  LightBulbIcon,
} from '@heroicons/react/24/outline';
import { aiAPI } from '../services/api';
import LoadingSpinner from '../components/common/LoadingSpinner';

const QUICK_PROMPTS = [
  { icon: DocumentTextIcon, label: 'Create an invoice', prompt: 'Create an invoice for my last client', color: 'brand' },
  { icon: CurrencyRupeeIcon, label: 'Unpaid invoices', prompt: 'Show me all unpaid and overdue invoices', color: 'amber' },
  { icon: ChartBarIcon, label: 'Revenue forecast', prompt: 'What is the revenue forecast for next quarter?', color: 'emerald' },
  { icon: LightBulbIcon, label: 'Business insights', prompt: 'Give me insights about my business performance', color: 'blue' },
];

const COLOR_MAP = {
  brand: { bg: 'bg-brand-50', icon: 'text-brand-500', hover: 'hover:bg-brand-100 hover:border-brand-200' },
  amber: { bg: 'bg-amber-50', icon: 'text-amber-500', hover: 'hover:bg-amber-100 hover:border-amber-200' },
  emerald: { bg: 'bg-emerald-50', icon: 'text-emerald-500', hover: 'hover:bg-emerald-100 hover:border-emerald-200' },
  blue: { bg: 'bg-blue-50', icon: 'text-blue-500', hover: 'hover:bg-blue-100 hover:border-blue-200' },
};

export default function AIAssistant() {
  const [messages, setMessages] = useState([
    {
      role: 'assistant',
      content: "Hello! I'm **Freya**, your AI billing assistant. I can help you create invoices, analyze business data, forecast revenue, and answer questions about your finances.\n\nTry asking me anything!",
    },
  ]);
  const [input, setInput] = useState('');
  const messagesEndRef = useRef(null);
  const inputRef = useRef(null);

  const chatMutation = useMutation({
    mutationFn: (data) => aiAPI.chat(data),
    onSuccess: (res) => {
      const reply = res.data;
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: reply.reply || reply.message || reply.response || 'I processed your request.',
          data: reply.data || null,
          type: reply.type || 'text',
        },
      ]);
    },
    onError: () => {
      setMessages((prev) => [
        ...prev,
        { role: 'assistant', content: 'Sorry, something went wrong. Please try again.', isError: true },
      ]);
    },
  });

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  }, [messages]);

  const sendMessage = (text) => {
    const messageText = text || input.trim();
    if (!messageText) return;
    setMessages((prev) => [...prev, { role: 'user', content: messageText }]);
    setInput('');
    chatMutation.mutate({ message: messageText, history: messages.slice(-10) });
  };

  const handleKeyDown = (e) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      sendMessage();
    }
  };

  const formatContent = (text) => {
    return text
      .replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>')
      .replace(/\n/g, '<br/>');
  };

  return (
    <div className="flex flex-col h-[calc(100vh-8rem)] animate-fade-in">
      {/* Header */}
      <div className="flex items-center gap-3 mb-5">
        <div className="p-2.5 rounded-2xl" style={{ background: 'linear-gradient(135deg, #7D3BDF, #bb81ff)' }}>
          <SparklesIcon className="h-5 w-5 text-white" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-surface-900 tracking-tight">AI Assistant</h1>
          <p className="text-xs text-surface-400">Powered by AI — Ask anything about your business</p>
        </div>
        <div className="ml-auto">
          <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-lg bg-emerald-50 text-emerald-600 text-[10px] font-bold uppercase tracking-wider">
            <span className="h-1.5 w-1.5 rounded-full bg-emerald-500 animate-pulse" />
            Online
          </span>
        </div>
      </div>

      {/* Chat Area */}
      <div className="flex-1 card rounded-2xl flex flex-col overflow-hidden" style={{ boxShadow: '0 4px 20px rgba(125,59,223,0.06)' }}>
        <div className="flex-1 overflow-y-auto p-5 sm:p-6 space-y-5 scrollbar-thin">
          {messages.map((msg, idx) => (
            <div
              key={idx}
              className={`flex gap-3 ${msg.role === 'user' ? 'justify-end' : 'justify-start'} animate-slide-up`}
            >
              {msg.role === 'assistant' && (
                <div className="flex-shrink-0 h-8 w-8 rounded-xl flex items-center justify-center"
                     style={{ background: 'linear-gradient(135deg, #7D3BDF, #bb81ff)' }}>
                  <SparklesIcon className="h-4 w-4 text-white" />
                </div>
              )}

              <div
                className={`max-w-[80%] sm:max-w-[70%] ${
                  msg.role === 'user'
                    ? 'rounded-2xl rounded-br-md px-4 py-3 text-white'
                    : `rounded-2xl rounded-bl-md px-4 py-3 ${msg.isError ? 'bg-red-50 text-red-700 border border-red-100' : 'bg-surface-50 text-surface-800 border border-surface-100'}`
                }`}
                style={msg.role === 'user' ? { background: 'linear-gradient(135deg, #7D3BDF, #5623A1)' } : {}}
              >
                <div className="text-sm leading-relaxed" dangerouslySetInnerHTML={{ __html: formatContent(msg.content) }} />

                {msg.data && msg.type === 'table' && (
                  <div className="mt-3 overflow-x-auto rounded-xl border border-surface-200">
                    <table className="w-full text-xs">
                      <thead>
                        <tr className="bg-surface-100">
                          {Object.keys(msg.data[0] || {}).map((key) => (
                            <th key={key} className="px-3 py-2 text-left font-semibold text-surface-600 capitalize">{key.replace(/_/g, ' ')}</th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-surface-100">
                        {msg.data.map((row, i) => (
                          <tr key={i}>
                            {Object.values(row).map((val, j) => (
                              <td key={j} className="px-3 py-2 text-surface-700">{String(val)}</td>
                            ))}
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              </div>

              {msg.role === 'user' && (
                <div className="flex-shrink-0 h-8 w-8 rounded-xl bg-surface-200 flex items-center justify-center">
                  <UserIcon className="h-4 w-4 text-surface-600" />
                </div>
              )}
            </div>
          ))}

          {chatMutation.isPending && (
            <div className="flex gap-3 animate-slide-up">
              <div className="flex-shrink-0 h-8 w-8 rounded-xl flex items-center justify-center"
                   style={{ background: 'linear-gradient(135deg, #7D3BDF, #bb81ff)' }}>
                <SparklesIcon className="h-4 w-4 text-white" />
              </div>
              <div className="bg-surface-50 border border-surface-100 rounded-2xl rounded-bl-md px-4 py-3">
                <div className="flex items-center gap-2">
                  <div className="flex gap-1">
                    <span className="h-2 w-2 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '0ms' }} />
                    <span className="h-2 w-2 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '150ms' }} />
                    <span className="h-2 w-2 bg-brand-400 rounded-full animate-bounce" style={{ animationDelay: '300ms' }} />
                  </div>
                  <span className="text-xs text-surface-400 ml-1">Thinking...</span>
                </div>
              </div>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* Quick Prompts */}
        {messages.length <= 1 && (
          <div className="px-5 pb-4">
            <p className="text-[10px] font-bold text-surface-400 uppercase tracking-wider mb-3">Suggested</p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2">
              {QUICK_PROMPTS.map((prompt, idx) => {
                const colors = COLOR_MAP[prompt.color];
                return (
                  <button
                    key={idx}
                    onClick={() => sendMessage(prompt.prompt)}
                    className={`flex items-center gap-3 p-3 rounded-xl border border-surface-100 text-left transition-all duration-200 group ${colors.hover}`}
                  >
                    <div className={`p-2 rounded-xl ${colors.bg} transition-colors`}>
                      <prompt.icon className={`h-4 w-4 ${colors.icon}`} />
                    </div>
                    <span className="text-sm font-medium text-surface-700">{prompt.label}</span>
                  </button>
                );
              })}
            </div>
          </div>
        )}

        {/* Input */}
        <div className="p-4 border-t border-surface-100 bg-white/50">
          <div className="flex gap-3 items-end">
            <div className="flex-1 relative">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Ask me anything about your billing..."
                rows={1}
                className="input-field pr-4 resize-none min-h-[44px] max-h-32 !rounded-xl"
                disabled={chatMutation.isPending}
              />
            </div>
            <button
              onClick={() => sendMessage()}
              disabled={!input.trim() || chatMutation.isPending}
              className="btn-primary px-3 py-2.5 !rounded-xl"
            >
              <PaperAirplaneIcon className="h-4 w-4" />
            </button>
          </div>
          <div className="flex items-center justify-between mt-2">
            <p className="text-[10px] text-surface-400">
              AI responses may not always be accurate. Verify important data.
            </p>
            <p className="text-[10px] text-surface-300">
              Press Enter to send
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
