import React from 'react';
import { CheckCircle2, AlertCircle, Info, X } from 'lucide-react';

export interface ToastMessage {
  id: string;
  type: 'success' | 'warning' | 'info';
  title: string;
  message?: string;
}

interface ToastContainerProps {
  toasts: ToastMessage[];
  onDismiss: (id: string) => void;
  placement?: 'bottom-right' | 'top-clear';
}

export const ToastContainer: React.FC<ToastContainerProps> = ({
  toasts,
  onDismiss,
  placement = 'bottom-right'
}) => {
  if (toasts.length === 0) return null;

  const posClass =
    placement === 'top-clear'
      ? 'top-16 left-1/2 -translate-x-1/2 md:top-3 md:left-[calc(50%+7.5rem)]'
      : 'bottom-4 right-4';

  return (
    <div
      aria-live="polite"
      className={`fixed ${posClass} z-50 flex flex-col gap-2 max-w-xs w-[calc(100%-2rem)] pointer-events-none`}
    >
      {toasts.map(t => (
        <div
          key={t.id}
          className="pointer-events-auto bg-surface rounded-card border border-rule p-3 flex items-start gap-2.5 shadow-sm"
        >
          <div className="flex-shrink-0 mt-0.5">
            {t.type === 'success' && <CheckCircle2 className="w-4 h-4 text-ok" />}
            {t.type === 'warning' && <AlertCircle className="w-4 h-4 text-warn" />}
            {t.type === 'info' && <Info className="w-4 h-4 text-accent" />}
          </div>
          <div className="flex-1 min-w-0">
            <h4 className="text-xs font-semibold text-ink">{t.title}</h4>
            {t.message && <p className="text-[11px] text-muted mt-0.5 leading-snug">{t.message}</p>}
          </div>
          <button
            type="button"
            onClick={() => onDismiss(t.id)}
            aria-label="Đóng thông báo"
            className="text-muted hover:text-ink min-w-[32px] min-h-[32px] -my-1 -mr-1 inline-flex items-center justify-center rounded-input hover:bg-paper-2 cursor-pointer"
          >
            <X className="w-4 h-4" />
          </button>
        </div>
      ))}
    </div>
  );
};
