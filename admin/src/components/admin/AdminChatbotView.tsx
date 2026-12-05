import React, { useState, useRef, useEffect } from 'react';
import {
  Bot,
  Send,
  Pin,
  CheckCircle2,
  AlertTriangle,
  FileText,
  TrendingUp,
  Sparkles,
  Layers,
  ThumbsUp,
  ThumbsDown,
  BookOpen,
  RotateCcw
} from 'lucide-react';
import { sendAdminChatMessage, pinChartWidget, decideProposal, AdminChatSource, AdminFallbackReason } from '../../services/api';
import { ChartSpec, StrategyProposal } from '../../types';
import { CuteRobotAvatar } from '../common/CuteRobotAvatar';
import { ChartSpecView } from './ChartSpecView';

interface AdminMessage {
  id: string;
  sender: 'user' | 'bot';
  text?: string;
  thoughtSummary?: string;
  insight?: string;
  chartSpec?: ChartSpec;
  tableData?: any[];
  citations?: string[];
  proposal?: StrategyProposal;
  source?: AdminChatSource;
  fallbackReason?: AdminFallbackReason;
  timestamp: string;
}

const FALLBACK_REASON_TEXT: Record<AdminFallbackReason, string> = {
  ai_unconfigured: 'Chưa cấu hình địa chỉ dịch vụ AI',
  timeout: 'AI không phản hồi trong thời gian chờ',
  ai_error: 'Lỗi kết nối hoặc dịch vụ AI trả về lỗi',
  bad_response: 'Dịch vụ AI trả về dữ liệu rỗng hoặc thiếu nội dung'
};

function getFallbackReasonLabel(reason?: AdminFallbackReason): string {
  if (!reason) return 'Không xác định';
  return FALLBACK_REASON_TEXT[reason] || String(reason);
}

function renderInlineBold(text: string): React.ReactNode {
  const nodes: React.ReactNode[] = [];
  const boldRegex = /\*\*([^\n]+?)\*\*/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;

  while ((match = boldRegex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      nodes.push(text.slice(lastIndex, match.index));
    }
    nodes.push(
      <strong key={`b-${key++}`} className="font-semibold text-slate-900">
        {match[1]}
      </strong>
    );
    lastIndex = boldRegex.lastIndex;
  }

  if (lastIndex < text.length) {
    nodes.push(text.slice(lastIndex));
  }
  return nodes.length > 0 ? nodes : text;
}

function renderFormattedChatText(text: string): React.ReactNode {
  const lines = text.replace(/\r\n/g, '\n').split('\n');
  const blocks: React.ReactNode[] = [];
  let listItems: string[] = [];
  let key = 0;

  const flushList = () => {
    if (listItems.length === 0) return;
    blocks.push(
      <ul key={`ul-${key++}`} className="list-disc pl-5 space-y-1 my-1">
        {listItems.map((item, idx) => (
          <li key={`li-${idx}`} className="leading-relaxed">
            {renderInlineBold(item)}
          </li>
        ))}
      </ul>
    );
    listItems = [];
  };

  for (const line of lines) {
    const bullet = line.trimStart();
    if (bullet.startsWith('- ') || bullet.startsWith('* ')) {
      const itemContent = bullet.slice(2);
      if (itemContent.trim().length > 0) {
        listItems.push(itemContent);
        continue;
      }
    }
    flushList();
    if (line.trim() === '') {
      blocks.push(<div key={`br-${key++}`} className="h-2" aria-hidden="true" />);
    } else {
      blocks.push(
        <p key={`p-${key++}`} className="leading-relaxed">
          {renderInlineBold(line)}
        </p>
      );
    }
  }

  flushList();
  return <div className="space-y-1">{blocks}</div>;
}

const ADMIN_CHAT_SESSION_KEY = 'techstore_admin_chat_session_id';

function createAdminSessionId(): string {
  let uuid = '';
  try {
    if (typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function') {
      uuid = crypto.randomUUID();
    }
  } catch {
    // Fallback below when crypto.randomUUID is unavailable
  }
  if (!uuid) {
    uuid = `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  }
  const sessionId = `admin-${uuid}`;
  return sessionId.length >= 8 ? sessionId : `${sessionId}-00000000`.slice(0, 14);
}

function loadOrCreateAdminSessionId(): string {
  try {
    const saved = window.sessionStorage.getItem(ADMIN_CHAT_SESSION_KEY);
    if (saved && saved.trim().length >= 8) {
      return saved.trim();
    }
  } catch {
    // Ignore sessionStorage access error
  }
  const created = createAdminSessionId();
  try {
    window.sessionStorage.setItem(ADMIN_CHAT_SESSION_KEY, created);
  } catch {
    // Ignore sessionStorage write error
  }
  return created;
}

function createInitialMessage(): AdminMessage {
  return {
    id: 'init-msg',
    sender: 'bot',
    thoughtSummary: 'Sẵn sàng tiếp nhận câu hỏi điều hành kinh doanh từ chủ shop.',
    insight: `Chào chị Lan! Em là **Trợ lý Phân tích Dữ liệu AI** của TechStore (đóng vai trò DE/DA/DS thu nhỏ).\n\nEm đã kết nối trực tiếp với **Cơ sở dữ liệu bán hàng thời gian thực** và kho **Tài liệu chiến lược (RAG)** của shop. Chị có thể hỏi em các câu hỏi mẫu sau hoặc gõ câu hỏi tự nhiên:`,
    citations: ['Kho dữ liệu bán hàng và tài liệu chiến lược TechStore Q3-Q4/2026'],
    timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  };
}

export const AdminChatbotView: React.FC = () => {
  const [messages, setMessages] = useState<AdminMessage[]>(() => [createInitialMessage()]);
  const [sessionId, setSessionId] = useState<string>(() => loadOrCreateAdminSessionId());
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [pinnedSuccess, setPinnedSuccess] = useState<string | null>(null);
  const [proposalStatus, setProposalStatus] = useState<Record<string, string>>({});
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const activeSessionRef = useRef(sessionId);

  useEffect(() => {
    activeSessionRef.current = sessionId;
  }, [sessionId]);

  const sampleQuestions = [
    'Quý 3 này đạt bao nhiêu % kế hoạch, vì sao bị lệch?',
    'Mã nào đang tồn lâu nhất, tháng sau nên làm gì?',
    'Mục tiêu doanh thu quý 4 của nhóm gaming là bao nhiêu?',
    'Tổng quan sức khỏe kinh doanh hiện tại'
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [messages]);

  const handleNewConversation = () => {
    if (loading) return;
    const nextSessionId = createAdminSessionId();
    try {
      window.sessionStorage.setItem(ADMIN_CHAT_SESSION_KEY, nextSessionId);
    } catch {
      // Ignore sessionStorage write error
    }
    activeSessionRef.current = nextSessionId;
    setSessionId(nextSessionId);
    setMessages([createInitialMessage()]);
    setInput('');
    setPinnedSuccess(null);
    setProposalStatus({});
  };

  const handleSend = async (textToSend?: string) => {
    const text = textToSend || input;
    if (!text.trim() || loading) return;

    const requestSessionId = sessionId;
    const userMsg: AdminMessage = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    if (!textToSend) setInput('');
    setLoading(true);

    try {
      const res = await sendAdminChatMessage(text, requestSessionId);
      if (activeSessionRef.current !== requestSessionId) return;
      const botMsg: AdminMessage = {
        id: `bot-${Date.now()}`,
        sender: 'bot',
        thoughtSummary: res.thoughtSummary,
        insight: res.insight,
        chartSpec: res.chartSpec,
        tableData: res.tableData,
        citations: res.citations,
        proposal: res.proposal,
        source: res.source,
        fallbackReason: res.fallbackReason,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };

      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      if (activeSessionRef.current !== requestSessionId) return;
      console.error(err);
      setMessages(prev => [
        ...prev,
        {
          id: `bot-err-${Date.now()}`,
          sender: 'bot',
          insight: 'Đã xảy ra lỗi khi phân tích dữ liệu, vui lòng kiểm tra kết nối máy chủ.',
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      if (activeSessionRef.current === requestSessionId) {
        setLoading(false);
      }
    }
  };

  const handlePin = async (chartSpec: ChartSpec) => {
    try {
      await pinChartWidget(chartSpec);
      setPinnedSuccess(chartSpec.chart_id);
      setTimeout(() => setPinnedSuccess(null), 3000);
    } catch (err) {
      console.error(err);
    }
  };

  const handleProposalDecision = async (proposalId: string, optionId: string, decision: 'approved' | 'rejected') => {
    try {
      await decideProposal(proposalId, optionId, decision);
      setProposalStatus(prev => ({
        ...prev,
        [proposalId]: decision === 'approved' ? `Đã phê duyệt phương án ${optionId.toUpperCase()}` : 'Đã từ chối phương án'
      }));
    } catch (err) {
      console.error(err);
    }
  };

  const latestReply = [...messages].reverse().find(m => m.sender === 'bot' && m.id !== 'init-msg');
  const headerBadge =
    latestReply?.source === 'ai'
      ? {
          label: 'Đang dùng trợ lý AI',
          className: 'bg-emerald-500/20 text-emerald-300 border border-emerald-500/30'
        }
      : latestReply?.source === 'fallback'
        ? {
            label: 'Đang dùng dữ liệu mẫu',
            className: 'bg-amber-500/20 text-amber-300 border border-amber-400/40'
          }
        : {
            label: 'Trợ lý phân tích',
            className: 'bg-slate-700/80 text-slate-200 border border-slate-600'
          };

  return (
    <div className="bg-white rounded-xl border border-slate-200 shadow-sm flex flex-col h-[78vh] overflow-hidden">
      {/* Top Header with Cute Admin Robot */}
      <div className="bg-slate-900 text-white px-4 sm:px-6 py-3 sm:py-4 flex flex-wrap items-center justify-between gap-2.5 border-b border-slate-800">
        <div className="flex items-center space-x-3 min-w-0">
          <div className="flex-shrink-0">
            <CuteRobotAvatar
              mode="admin"
              size="md"
              isWaving={true}
              showSpeechBubble={false}
            />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-1.5 sm:gap-2">
              <h3 className="font-bold text-xs sm:text-sm">Trợ Lý Dữ Liệu AI (Robo-Analyst DE/DA/DS)</h3>
              <span className={`text-[10px] px-2 py-0.5 rounded-full font-semibold whitespace-nowrap ${headerBadge.className}`}>
                {headerBadge.label}
              </span>
            </div>
            <p className="text-[11px] sm:text-xs text-slate-400 truncate">
              Trợ lý robot thông minh đối chiếu dữ liệu bán hàng với tài liệu kế hoạch & sinh phương án
            </p>
          </div>
        </div>

        <div className="flex items-center space-x-3 flex-shrink-0">
          <div className="hidden lg:flex items-center space-x-2 text-xs text-slate-400">
            <span>Human-in-the-loop: <strong>Bật</strong></span>
          </div>
          <button
            type="button"
            onClick={handleNewConversation}
            disabled={loading}
            className="px-3 py-1.5 bg-slate-800 hover:bg-slate-700 disabled:opacity-50 text-slate-100 border border-slate-700 rounded-lg text-[11px] font-semibold flex items-center space-x-1.5 transition cursor-pointer"
          >
            <RotateCcw className="w-3.5 h-3.5" />
            <span>Cuộc trò chuyện mới</span>
          </button>
        </div>
      </div>

      {/* Quick Prompts Bar */}
      <div className="bg-slate-50 border-b border-slate-200 px-4 sm:px-6 py-2.5 flex items-center space-x-2 overflow-x-auto scrollbar-none text-xs">
        <span className="font-bold text-slate-500 flex-shrink-0 flex items-center space-x-1">
          <Sparkles className="w-3.5 h-3.5 text-blue-600" />
          <span>Câu hỏi gợi ý:</span>
        </span>
        {sampleQuestions.map((q, idx) => (
          <button
            key={idx}
            type="button"
            disabled={loading}
            onClick={() => handleSend(q)}
            className="flex-shrink-0 px-3 py-1 bg-white hover:bg-blue-50 disabled:opacity-50 text-slate-700 hover:text-blue-700 border border-slate-200 rounded-full font-medium transition shadow-2xs"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto p-3 sm:p-6 space-y-5 sm:space-y-6 text-xs bg-slate-50/40">
        {messages.map(msg => (
          <div
            key={msg.id}
            className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}
          >
            {msg.sender === 'user' ? (
              <div className="max-w-[85%] sm:max-w-[75%] bg-blue-600 text-white rounded-2xl rounded-br-none px-4 py-3 leading-relaxed shadow-sm font-medium">
                {msg.text}
              </div>
            ) : (
              <div className="flex items-start space-x-2 sm:space-x-3 w-full max-w-full sm:max-w-[92%] min-w-0">
                <div className="hidden sm:block flex-shrink-0 mt-1">
                  <CuteRobotAvatar mode="admin" size="sm" isWaving={false} />
                </div>
                <div className="flex-1 min-w-0 bg-white border border-slate-200 rounded-2xl rounded-tl-none p-3.5 sm:p-5 shadow-sm space-y-4">
                  {msg.source === 'fallback' && (
                    <div
                      role="alert"
                      className="bg-amber-50 border border-amber-300 text-amber-900 rounded-lg px-3 py-2 text-[11px] leading-relaxed flex items-start space-x-2"
                    >
                      <AlertTriangle className="w-4 h-4 text-amber-600 flex-shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <span className="font-bold">
                          Trả lời từ engine dự phòng (dữ liệu mẫu, không phải số liệu cửa hàng).
                        </span>{' '}
                        <span>Lý do: {getFallbackReasonLabel(msg.fallbackReason)}.</span>
                      </div>
                    </div>
                  )}

                  {/* 1. Thought Summary (Collapsible/Subtle tag) */}
                  {msg.thoughtSummary && (
                    <div className="bg-slate-50 border border-slate-100 rounded-lg p-2.5 text-[11px] text-slate-600 flex items-start space-x-2">
                      <Sparkles className="w-3.5 h-3.5 text-blue-600 flex-shrink-0 mt-0.5" />
                      <div className="min-w-0">
                        <span className="font-bold text-slate-800">Quy trình phân tích của AI: </span>
                        <span>{msg.thoughtSummary}</span>
                      </div>
                    </div>
                  )}

                {/* 2. Main Insight */}
                {msg.insight && (
                  <div className="text-slate-800 leading-relaxed text-xs sm:text-sm break-words">
                    {renderFormattedChatText(msg.insight)}
                  </div>
                )}

                {/* 3. Interactive Chart Spec Embed with "Ghim lên Dashboard" button */}
                {msg.chartSpec && (
                  <div className="mt-4 p-3 sm:p-4 bg-slate-50 border border-slate-200 rounded-xl space-y-3 min-w-0">
                    <div className="flex flex-wrap justify-between items-center gap-2">
                      <div className="flex items-center space-x-2 min-w-0">
                        <TrendingUp className="w-4 h-4 text-blue-600 flex-shrink-0" />
                        <h4 className="font-bold text-slate-900 text-xs">{msg.chartSpec.title}</h4>
                      </div>
                      {msg.source !== 'fallback' && (
                        <button
                          type="button"
                          onClick={() => handlePin(msg.chartSpec!)}
                          className="px-3 py-1 bg-white hover:bg-slate-100 border border-slate-200 rounded text-[11px] font-bold text-blue-600 flex items-center space-x-1 transition shadow-2xs flex-shrink-0 cursor-pointer"
                        >
                          <Pin className="w-3 h-3" />
                          <span>{pinnedSuccess === msg.chartSpec.chart_id ? 'Đã ghim thành công!' : 'Ghim lên Dashboard'}</span>
                        </button>
                      )}
                    </div>

                    <ChartSpecView spec={msg.chartSpec} />
                  </div>
                )}

                {/* 4. Strategy Proposals (Section 6.5.4: Human-in-the-loop decision card) */}
                {msg.proposal && (
                  <div className="mt-4 p-5 bg-gradient-to-br from-amber-50 to-orange-50 border border-amber-200 rounded-xl space-y-4">
                    <div className="flex items-center space-x-2 text-amber-900 font-bold text-xs uppercase tracking-wide">
                      <Layers className="w-4 h-4 text-amber-600" />
                      <span>Đề Xuất Chiến Lược Chờ Duyệt (Human-in-the-loop)</span>
                    </div>

                    {proposalStatus[msg.proposal.id] ? (
                      <div className="p-3 bg-emerald-100 border border-emerald-300 rounded-lg text-emerald-800 font-bold flex items-center space-x-2">
                        <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                        <span>{proposalStatus[msg.proposal.id]}</span>
                      </div>
                    ) : (
                      <div className="space-y-3">
                        {msg.proposal.options.map(opt => (
                          <div key={opt.id} className="bg-white p-4 rounded-lg border border-amber-200 shadow-2xs space-y-2">
                            <div className="flex justify-between items-start">
                              <h5 className="font-bold text-slate-900 text-xs">{opt.title}</h5>
                              {opt.isRecommended && (
                                <span className="bg-amber-100 text-amber-800 text-[10px] font-bold px-2 py-0.5 rounded">
                                  AI Khuyến Nghị
                                </span>
                              )}
                            </div>
                            <p className="text-slate-600 text-[11px] leading-relaxed">{opt.description}</p>

                            <div className="grid grid-cols-3 gap-2 pt-2 text-[10px] bg-slate-50 p-2 rounded border border-slate-100">
                              <div>
                                <span className="text-slate-400 block">Dự kiến tăng bán:</span>
                                <strong className="text-slate-900">{opt.impactMetrics.expectedSalesIncrease}</strong>
                              </div>
                              <div>
                                <span className="text-slate-400 block">Ngân sách chi:</span>
                                <strong className="text-slate-900">{opt.impactMetrics.budgetRequired}</strong>
                              </div>
                              <div>
                                <span className="text-slate-400 block">Biên sau CT:</span>
                                <strong className="text-emerald-700">{opt.impactMetrics.projectedMargin}</strong>
                              </div>
                            </div>

                            <div className="pt-2 flex justify-end space-x-2">
                              <button
                                onClick={() => handleProposalDecision(msg.proposal!.id, opt.id, 'rejected')}
                                className="px-3 py-1 border border-slate-200 hover:bg-slate-50 text-slate-600 rounded text-[11px] font-semibold"
                              >
                                Từ chối
                              </button>
                              <button
                                onClick={() => handleProposalDecision(msg.proposal!.id, opt.id, 'approved')}
                                className="px-3.5 py-1 bg-amber-600 hover:bg-amber-700 text-white rounded text-[11px] font-bold shadow-xs"
                              >
                                Duyệt phương án này
                              </button>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                )}

                {/* 5. Citations from RAG Knowledge Base */}
                {msg.citations && msg.citations.length > 0 && (
                  <div className="pt-3 border-t border-slate-100 text-[11px] text-slate-500 flex items-start space-x-1.5">
                    <BookOpen className="w-3.5 h-3.5 text-blue-600 flex-shrink-0 mt-0.5" />
                    <div>
                      <span className="font-bold text-slate-700">Nguồn dữ liệu trích dẫn: </span>
                      <span>{msg.citations.join('; ')}</span>
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
          <span className="text-[10px] text-slate-400 mt-1 px-1">
              {msg.timestamp}
            </span>
          </div>
        ))}

        {loading && (
          <div className="flex items-center space-x-2 text-slate-600 text-xs py-2.5 bg-white px-3.5 rounded-xl border border-slate-200 w-fit shadow-2xs">
            <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce" />
            <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce delay-100" />
            <div className="w-2 h-2 bg-blue-600 rounded-full animate-bounce delay-200" />
            <span className="text-xs font-medium ml-1">Đang phân tích dữ liệu…</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Form */}
      <div className="p-3 sm:p-4 bg-white border-t border-slate-200">
        <form
          onSubmit={e => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center space-x-2 sm:space-x-3"
        >
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            placeholder="Đặt câu hỏi phân tích dữ liệu, doanh thu, hàng tồn, hoặc chiến lược kinh doanh..."
            className="flex-1 min-w-0 px-3 sm:px-4 py-2.5 sm:py-3 border border-slate-300 rounded-xl text-xs font-medium text-slate-900 placeholder:text-slate-400 bg-white focus:outline-none focus:border-blue-600 focus:ring-2 focus:ring-blue-600/20 shadow-2xs transition"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="px-4 sm:px-5 py-2.5 bg-blue-600 hover:bg-blue-700 disabled:bg-slate-300 text-white rounded-xl text-xs font-bold transition flex items-center space-x-1.5 shadow-sm flex-shrink-0"
          >
            <span>Phân tích</span>
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>
    </div>
  );
};
