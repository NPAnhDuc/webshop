import React, { useState, useRef, useEffect } from 'react';
import {
  MessageSquare,
  X,
  Send,
  Sparkles,
  User,
  ShoppingBag,
  ArrowRight,
  Headphones,
  CheckCircle2,
  AlertCircle
} from 'lucide-react';
import { sendCustomerChatMessage } from '../../services/api';
import { ChatProduct } from '../../services/customerChat';
import { ChatProductCards } from './ChatProductCards';
import { Product } from '../../types';
import { useCart } from '../../context/CartContext';
import { CuteRobotAvatar } from '../common/CuteRobotAvatar';

interface Message {
  id: string;
  sender: 'user' | 'bot';
  text: string;
  products?: ChatProduct[];
  suggestedPills?: string[];
  action?: string;
  timestamp: string;
}

interface CustomerChatWidgetProps {
  currentProduct?: Product | null;
  onSelectProduct: (product: Product) => void;
}

export const CustomerChatWidget: React.FC<CustomerChatWidgetProps> = ({
  currentProduct,
  onSelectProduct
}) => {
  const { addToCart } = useCart();
  const [isOpen, setIsOpen] = useState(false);
  const [input, setInput] = useState('');
  const [loading, setLoading] = useState(false);
  const [waitingSeconds, setWaitingSeconds] = useState(0);
  const requestRef = useRef<AbortController | null>(null);
  // crypto.randomUUID needs a secure context (https/localhost); plain-http LAN and older Safari lack it.
  const sessionId = useRef<string>('');
  if (!sessionId.current) {
    sessionId.current = typeof crypto !== 'undefined' && typeof crypto.randomUUID === 'function'
      ? crypto.randomUUID()
      : `cust-${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`;
  }
  useEffect(() => () => requestRef.current?.abort(), []);
  useEffect(() => {
    if (!loading) { setWaitingSeconds(0); return; }
    const timer = setInterval(() => setWaitingSeconds(s => s + 1), 1000);
    return () => clearInterval(timer);
  }, [loading]);
  const [messages, setMessages] = useState<Message[]>([
    {
      id: 'msg-welcome',
      sender: 'bot',
      text: 'Chào bạn! Tớ là Trợ lý AI của TechStore 🤖✨\n\nBạn đang cần tìm laptop học tập/văn phòng, máy gaming hay cần lên cấu hình ráp PC theo tầm tiền nào ạ?',
      suggestedPills: [
        'Laptop tầm 20 triệu màn OLED',
        'Tư vấn PC Gaming 25 triệu',
        'Chính sách đổi trả & bảo hành',
        'Trả góp 0% như thế nào?'
      ],
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    }
  ]);

  const messagesEndRef = useRef<HTMLDivElement>(null);

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    if (isOpen) {
      scrollToBottom();
    }
  }, [messages, isOpen]);

  const handleSend = async (textToSend?: string) => {
    const text = textToSend || input;
    if (!text.trim() || requestRef.current) return;
    const controller = new AbortController();
    requestRef.current = controller;

    const userMsg: Message = {
      id: `user-${Date.now()}`,
      sender: 'user',
      text,
      timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
    };

    setMessages(prev => [...prev, userMsg]);
    if (!textToSend) setInput('');
    setLoading(true);

    try {
      const pageContext = currentProduct ? { currentProductSlug: currentProduct.slug } : undefined;
      const res = await sendCustomerChatMessage(text, pageContext, sessionId.current, controller.signal);

      const botMsg: Message = {
        id: `bot-${Date.now()}`,
        sender: 'bot',
        text: res.replyText,
        products: res.products,
        suggestedPills: res.suggestedPills,
        action: res.action,
        timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
      };

      setMessages(prev => [...prev, botMsg]);
    } catch (err) {
      console.error(err);
      setMessages(prev => [
        ...prev,
        {
          id: `bot-err-${Date.now()}`,
          sender: 'bot',
          text: controller.signal.aborted ? 'Đã dừng chờ phản hồi. Bạn có thể gửi câu hỏi khác.'
            : 'AI chưa phản hồi được lúc này. Bạn vui lòng thử lại sau ít phút.',
          suggestedPills: [],
          timestamp: new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
        }
      ]);
    } finally {
      requestRef.current = null;
      setLoading(false);
    }
  };

  return (
    <div className="fixed bottom-5 right-5 z-50 select-none">
      {/* Floating Cute Robot Assistant Trigger */}
      {!isOpen && (
        <div className="relative flex flex-col items-end group cursor-pointer" onClick={() => setIsOpen(true)}>
          <CuteRobotAvatar
            mode="customer"
            size="md"
            showSpeechBubble={true}
            speechText="Chào bạn! Cần tớ tư vấn máy tính không? 👋"
            isWaving={true}
            onClick={() => setIsOpen(true)}
            className="hover:scale-110 transition-transform duration-300 drop-shadow-2xl"
          />
          <button
            onClick={() => setIsOpen(true)}
            className="mt-1 flex items-center space-x-1.5 bg-[#d70018] hover:bg-[#b91c1c] text-white px-3.5 py-1.5 rounded-full shadow-lg text-[11px] font-bold tracking-wide transition-[background-color,box-shadow,transform] duration-300 motion-reduce:transition-none hover:shadow-xl active:scale-95 cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white focus-visible:ring-offset-2 focus-visible:ring-offset-[#d70018]"
            aria-label="Mở trợ lý AI"
          >
            <Sparkles className="w-3.5 h-3.5 text-yellow-300 animate-spin-slow" />
            <span>Hỏi Trợ Lý AI</span>
          </button>
        </div>
      )}

      {/* Chat Window */}
      {isOpen && (
        <div className="bg-white dark:bg-[#151c2c] rounded-2xl shadow-2xl border border-gray-200 dark:border-slate-800 w-[92vw] sm:w-[420px] h-[580px] max-h-[85vh] flex flex-col overflow-hidden animate-in zoom-in-95 duration-200 transition-colors">
          {/* Header with Cute Robot */}
          <div className="bg-[#d70018] text-white px-4 py-3 flex items-center justify-between border-b border-emerald-700">
            <div className="flex items-center space-x-3">
              <CuteRobotAvatar mode="customer" size="sm" isWaving={false} />
              <div>
                <div className="flex items-center space-x-1.5">
                  <h3 className="text-sm font-bold">Trợ Lý AI TechStore</h3>
                  <span className="w-2 h-2 rounded-full bg-emerald-300 animate-pulse" />
                </div>
                <p className="text-[10px] text-emerald-100">Tư vấn thông số & hỗ trợ mua sắm 24/7</p>
              </div>
            </div>
            <div className="flex items-center space-x-1">
              <button
                onClick={() => setIsOpen(false)}
                aria-label="Đóng khung chat"
                className="p-1.5 rounded-lg text-white/80 hover:text-white hover:bg-black/20 transition-colors motion-reduce:transition-none cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-white"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
          </div>

          {/* Current product context notification */}
          {currentProduct && (
            <div className="bg-emerald-50 dark:bg-emerald-950/40 border-b border-emerald-100 dark:border-emerald-900 px-3 py-1.5 text-[11px] text-slate-700 dark:text-slate-300 flex items-center justify-between">
              <span className="truncate">Đang xem: <strong>{currentProduct.name}</strong></span>
              <button
                onClick={() => handleSend(`Con ${currentProduct.name} này còn hàng không?`)}
                className="text-[#d70018] dark:text-red-400 font-bold hover:underline ml-2 flex-shrink-0 cursor-pointer rounded px-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018]"
              >
                Hỏi về máy này
              </button>
            </div>
          )}

          {/* Messages Body */}
          <div className="flex-1 overflow-y-auto p-4 space-y-4 text-xs bg-gray-50/60 dark:bg-[#0b0f19]/80">
            {messages.map(msg => (
              <div
                key={msg.id}
                className={`flex flex-col ${msg.sender === 'user' ? 'items-end' : 'items-start'}`}
              >
                <div className={`flex items-start space-x-2 ${msg.sender === 'user' ? 'justify-end max-w-[88%]' : 'max-w-[88%]'}`}>
                  {msg.sender === 'bot' && (
                    <div className="flex-shrink-0 mt-0.5">
                      <CuteRobotAvatar mode="customer" size="sm" isWaving={false} />
                    </div>
                  )}
                  <div
                    className={`rounded-2xl px-3.5 py-2.5 leading-relaxed shadow-xs whitespace-pre-wrap ${
                      msg.sender === 'user'
                        ? 'bg-[#d70018] text-white rounded-br-none'
                        : 'bg-white dark:bg-[#151c2c] text-slate-800 dark:text-slate-100 border border-gray-200 dark:border-slate-800 rounded-bl-none'
                    }`}
                  >
                    {msg.text}
                  </div>
                </div>

                <ChatProductCards products={msg.products} onSelectProduct={onSelectProduct} addToCart={addToCart} />

                {/* Quick Pills */}
                {msg.suggestedPills && msg.suggestedPills.length > 0 && (
                  <div className="mt-2 flex flex-wrap gap-1.5 max-w-[95%]">
                    {msg.suggestedPills.map((pill, idx) => (
                      <button
                        key={idx}
                        onClick={() => handleSend(pill)}
                        className="text-[11px] px-2.5 py-1 bg-white dark:bg-slate-800 hover:bg-emerald-50 dark:hover:bg-slate-700 text-slate-700 dark:text-slate-200 hover:text-[#d70018] dark:hover:text-emerald-400 border border-gray-200 dark:border-slate-700 rounded-full transition-colors motion-reduce:transition-none shadow-2xs text-left cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018]"
                      >
                        {pill}
                      </button>
                    ))}
                  </div>
                )}

                <span className="text-[10px] text-slate-400 dark:text-slate-500 mt-1 px-1">
                  {msg.timestamp}
                </span>
              </div>
            ))}

            {loading && (
              <div className="flex items-center space-x-2 text-slate-400 dark:text-slate-500 text-xs py-1">
                <div className="w-2 h-2 bg-[#d70018] rounded-full animate-bounce" />
                <div className="w-2 h-2 bg-[#d70018] rounded-full animate-bounce delay-100" />
                <div className="w-2 h-2 bg-[#d70018] rounded-full animate-bounce delay-200" />
                <span role="status" className="text-[11px] text-slate-500 dark:text-slate-400 italic ml-1">
                  {waitingSeconds < 10 ? 'Trợ lý AI đang đối chiếu dữ liệu kho...'
                    : `AI đang xử lý (${waitingSeconds}s). Câu hỏi này có thể cần thêm thời gian.`}
                </span>
                <button type="button" onClick={() => requestRef.current?.abort()} className="underline rounded px-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018]">Dừng chờ</button>
              </div>
            )}
            <div ref={messagesEndRef} />
          </div>

          {/* Input Footer */}
          <div className="p-3 bg-white dark:bg-[#151c2c] border-t border-gray-200 dark:border-slate-800">
            <form
              onSubmit={e => {
                e.preventDefault();
                handleSend();
              }}
              className="flex items-center space-x-2"
            >
              <input
                type="text"
                value={input}
                onChange={e => setInput(e.target.value)}
                placeholder="Nhập câu hỏi... (VD: laptop 20tr màn OLED)"
                className="flex-1 min-w-0 px-3.5 py-2 border border-gray-200 dark:border-slate-700 rounded-xl text-xs focus:outline-none focus:border-[#d70018] focus-visible:ring-2 focus-visible:ring-[#d70018] bg-gray-50 dark:bg-slate-900 text-slate-800 dark:text-slate-100"
              />
              <button
                type="submit"
                disabled={!input.trim() || loading}
                aria-label="Gửi tin nhắn"
                className="p-2 bg-[#d70018] hover:bg-[#b91c1c] disabled:bg-gray-300 dark:disabled:bg-slate-800 text-white rounded-xl transition-colors motion-reduce:transition-none cursor-pointer focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#d70018] focus-visible:ring-offset-2"
              >
                <Send className="w-4 h-4" />
              </button>
            </form>
          </div>
        </div>
      )}
    </div>
  );
};
