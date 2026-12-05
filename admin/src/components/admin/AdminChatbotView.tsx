import React, { useState, useRef, useEffect } from 'react';
import {
  BarChart2,
  Send,
  Pin,
  CheckCircle2,
  AlertTriangle,
  TrendingUp,
  Layers,
  BookOpen,
  RotateCcw,
  Loader2
} from 'lucide-react';
import { sendAdminChatMessage, pinChartWidget, decideProposal, AdminChatSource, AdminFallbackReason } from '../../services/api';
import { ChartSpec, StrategyProposal } from '../../types';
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
      <strong key={`b-${key++}`} className="font-semibold text-ink">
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
    thoughtSummary: 'Sẵn sàng tiếp nhận yêu cầu tra cứu dữ liệu bán hàng và tài liệu nội bộ.',
    insight: `Công cụ hỗ trợ tra cứu dữ liệu bán hàng, tồn kho và đối chiếu tài liệu kế hoạch của cửa hàng. Chọn một gợi ý bên trên hoặc nhập câu hỏi cần kiểm tra:`,
    citations: ['Dữ liệu bán hàng và tài liệu nội bộ TechStore'],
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
          className: 'bg-ok-bg text-ok border border-ok-rule'
        }
      : latestReply?.source === 'fallback'
        ? {
            label: 'Đang dùng dữ liệu mẫu',
            className: 'bg-warn-bg text-warn border border-warn-rule'
          }
        : {
            label: 'Trợ lý phân tích',
            className: 'bg-paper-2 text-ink-2 border border-rule'
          };

  return (
    <div className="bg-surface rounded-lg border border-rule flex flex-col h-[78vh] min-h-[480px] overflow-hidden">
      {/* Header */}
      <div className="bg-surface text-ink px-4 sm:px-5 py-3 flex flex-wrap items-center justify-between gap-2.5 border-b border-rule">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-9 h-9 rounded-input bg-accent-wash text-accent border border-accent-rule flex items-center justify-center flex-shrink-0">
            <BarChart2 className="w-4 h-4" />
          </div>
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <h2 className="font-semibold text-sm text-ink">Trợ lý phân tích</h2>
              <span className={`text-[11px] px-2 py-0.5 rounded-input font-medium whitespace-nowrap ${headerBadge.className}`}>
                {headerBadge.label}
              </span>
            </div>
            <p className="text-xs text-muted truncate">
              Đối chiếu dữ liệu bán hàng với tài liệu kế hoạch nội bộ
            </p>
          </div>
        </div>

        <button
          type="button"
          onClick={handleNewConversation}
          disabled={loading}
          className="min-h-[34px] px-3 py-1.5 bg-surface hover:bg-paper-2 disabled:opacity-50 text-ink border border-field-border rounded-input text-xs font-medium inline-flex items-center gap-1.5 transition-colors cursor-pointer flex-shrink-0"
        >
          <RotateCcw className="w-3.5 h-3.5 text-muted" />
          <span>Cuộc trò chuyện mới</span>
        </button>
      </div>

      {/* Quick Prompts Bar */}
      <div className="bg-paper border-b border-rule px-4 sm:px-5 py-2 flex items-center gap-2 overflow-x-auto scrollbar-none text-xs">
        <span className="font-medium text-muted flex-shrink-0">Gợi ý:</span>
        {sampleQuestions.map((q, idx) => (
          <button
            key={idx}
            type="button"
            disabled={loading}
            onClick={() => handleSend(q)}
            className="flex-shrink-0 min-h-[32px] px-2.5 py-1 bg-surface hover:bg-accent-wash disabled:opacity-50 text-ink-2 hover:text-accent border border-rule hover:border-accent-rule rounded-input font-medium transition-colors cursor-pointer"
          >
            {q}
          </button>
        ))}
      </div>

      {/* Messages Scroll Area */}
      <div className="flex-1 overflow-y-auto p-3.5 sm:p-5 space-y-5 text-xs bg-paper">
        {messages.map(msg => (
          <div
            key={msg.id}
            className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}
          >
            {msg.sender === 'user' ? (
              <div className="max-w-[85%] sm:max-w-[75%] bg-accent text-accent-ink rounded-lg px-4 py-2.5 leading-relaxed text-xs sm:text-sm font-medium">
                {msg.text}
              </div>
            ) : (
              <div className="w-full max-w-full sm:max-w-[94%] min-w-0">
                <div className="bg-surface border border-rule rounded-lg p-3.5 sm:p-5 space-y-3.5">
                  {msg.source === 'fallback' && (
                    <div
                      role="alert"
                      className="bg-warn-bg border border-warn-rule text-warn rounded-input px-3 py-2 text-xs leading-relaxed flex items-start gap-2"
                    >
                      <AlertTriangle className="w-4 h-4 flex-shrink-0 mt-0.5" />
                      <div className="min-w-0 text-ink">
                        <span className="font-semibold">
                          Trả lời từ engine dự phòng (dữ liệu mẫu, không phải số liệu cửa hàng).
                        </span>{' '}
                        <span>Lý do: {getFallbackReasonLabel(msg.fallbackReason)}.</span>
                      </div>
                    </div>
                  )}

                  {msg.thoughtSummary && (
                    <div className="bg-paper border border-rule rounded-input px-3 py-2 text-xs text-muted">
                      <span className="font-semibold text-ink-2">Tóm tắt xử lý: </span>
                      <span>{msg.thoughtSummary}</span>
                    </div>
                  )}

                  {msg.insight && (
                    <div className="text-ink leading-relaxed text-xs sm:text-sm break-words">
                      {renderFormattedChatText(msg.insight)}
                    </div>
                  )}

                  {msg.chartSpec && (
                    <div className="mt-3 p-3 sm:p-4 bg-paper border border-rule rounded-lg space-y-3 min-w-0">
                      <div className="flex flex-wrap justify-between items-center gap-2">
                        <div className="flex items-center gap-2 min-w-0">
                          <TrendingUp className="w-4 h-4 text-accent flex-shrink-0" />
                          <h4 className="font-semibold text-ink text-xs">{msg.chartSpec.title}</h4>
                        </div>
                        {msg.source !== 'fallback' && (
                          <button
                            type="button"
                            onClick={() => handlePin(msg.chartSpec!)}
                            className="min-h-[32px] px-3 py-1 bg-surface hover:bg-accent-wash border border-field-border hover:border-accent rounded-input text-xs font-medium text-accent inline-flex items-center gap-1.5 transition-colors flex-shrink-0 cursor-pointer"
                          >
                            <Pin className="w-3.5 h-3.5" />
                            <span>{pinnedSuccess === msg.chartSpec.chart_id ? 'Đã ghim lên Tổng quan' : 'Ghim lên Tổng quan'}</span>
                          </button>
                        )}
                      </div>

                      <ChartSpecView spec={msg.chartSpec} />
                    </div>
                  )}

                  {msg.proposal && (
                    <div className="mt-3 p-4 bg-paper border border-rule rounded-lg space-y-3.5">
                      <div className="flex items-center gap-2 text-ink font-semibold text-xs">
                        <Layers className="w-4 h-4 text-accent" />
                        <span>Phương án đề xuất chờ duyệt</span>
                      </div>

                      {proposalStatus[msg.proposal.id] ? (
                        <div className="p-3 bg-ok-bg border border-ok-rule rounded-input text-ok font-semibold flex items-center gap-2">
                          <CheckCircle2 className="w-4 h-4" />
                          <span>{proposalStatus[msg.proposal.id]}</span>
                        </div>
                      ) : (
                        <div className="space-y-2.5">
                          {msg.proposal.options.map(opt => (
                            <div key={opt.id} className="bg-surface p-3.5 rounded-input border border-rule space-y-2">
                              <div className="flex flex-wrap justify-between items-start gap-2">
                                <h5 className="font-semibold text-ink text-xs">{opt.title}</h5>
                                {opt.isRecommended && (
                                  <span className="bg-accent-wash text-accent border border-accent-rule text-[11px] font-medium px-2 py-0.5 rounded-input">
                                    Đề xuất ưu tiên
                                  </span>
                                )}
                              </div>
                              <p className="text-ink-2 text-xs leading-relaxed">{opt.description}</p>

                              <div className="grid grid-cols-1 sm:grid-cols-3 gap-2 pt-2 text-xs bg-paper p-2.5 rounded-input border border-rule">
                                <div>
                                  <span className="text-muted block">Dự kiến tăng bán</span>
                                  <strong className="text-ink num">{opt.impactMetrics.expectedSalesIncrease}</strong>
                                </div>
                                <div>
                                  <span className="text-muted block">Ngân sách dự kiến</span>
                                  <strong className="text-ink num">{opt.impactMetrics.budgetRequired}</strong>
                                </div>
                                <div>
                                  <span className="text-muted block">Biên sau chương trình</span>
                                  <strong className="text-ok num">{opt.impactMetrics.projectedMargin}</strong>
                                </div>
                              </div>

                              <div className="pt-1 flex justify-end gap-2">
                                <button
                                  type="button"
                                  onClick={() => handleProposalDecision(msg.proposal!.id, opt.id, 'rejected')}
                                  className="min-h-[34px] px-3 border border-field-border hover:bg-paper-2 text-ink-2 rounded-input text-xs font-medium cursor-pointer"
                                >
                                  Từ chối
                                </button>
                                <button
                                  type="button"
                                  onClick={() => handleProposalDecision(msg.proposal!.id, opt.id, 'approved')}
                                  className="min-h-[34px] px-3.5 bg-accent hover:bg-accent-hover text-accent-ink rounded-input text-xs font-semibold cursor-pointer"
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

                  {msg.citations && msg.citations.length > 0 && (
                    <div className="pt-2.5 border-t border-rule text-xs text-muted flex items-start gap-1.5">
                      <BookOpen className="w-3.5 h-3.5 text-accent flex-shrink-0 mt-0.5" />
                      <div>
                        <span className="font-semibold text-ink-2">Nguồn dữ liệu trích dẫn: </span>
                        <span>{msg.citations.join('; ')}</span>
                      </div>
                    </div>
                  )}
                </div>
              </div>
            )}
            <span className="text-[11px] text-muted mt-1 px-1 num">
              {msg.timestamp}
            </span>
          </div>
        ))}

        {loading && (
          <div className="inline-flex items-center gap-2 text-ink-2 text-xs py-2.5 bg-surface px-3.5 rounded-input border border-rule">
            <Loader2 className="w-4 h-4 text-accent animate-spin motion-reduce:animate-none" />
            <span className="font-medium">Đang truy vấn dữ liệu…</span>
          </div>
        )}
        <div ref={messagesEndRef} />
      </div>

      {/* Input Form */}
      <div className="p-3 sm:p-4 bg-surface border-t border-rule">
        <form
          onSubmit={e => {
            e.preventDefault();
            handleSend();
          }}
          className="flex items-center gap-2 sm:gap-3"
        >
          <input
            type="text"
            value={input}
            onChange={e => setInput(e.target.value)}
            aria-label="Câu hỏi phân tích dữ liệu"
            placeholder="Nhập câu hỏi về doanh thu, hàng tồn hoặc kế hoạch kinh doanh…"
            className="flex-1 min-w-0 min-h-[40px] px-3.5 py-2 border border-field-border rounded-input text-xs sm:text-sm text-ink placeholder:text-muted bg-surface focus:border-accent"
          />
          <button
            type="submit"
            disabled={!input.trim() || loading}
            className="min-h-[40px] px-4 py-2 bg-accent hover:bg-accent-hover disabled:bg-paper-3 disabled:text-muted text-accent-ink rounded-input text-xs sm:text-sm font-semibold transition-colors inline-flex items-center gap-1.5 flex-shrink-0 cursor-pointer"
          >
            <span>Gửi yêu cầu</span>
            <Send className="w-3.5 h-3.5" />
          </button>
        </form>
      </div>
    </div>
  );
};
