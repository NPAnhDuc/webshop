import React, { useEffect, useState } from 'react';
import {
  LayoutDashboard,
  Package,
  Boxes,
  ClipboardList,
  Tag,
  SlidersHorizontal,
  Users,
  Star,
  FileText,
  MessageSquare,
  Settings,
  LogOut,
  Store,
  User,
  Shield,
  ChevronRight,
  Menu,
  X
} from 'lucide-react';
import { useAuth } from '../../context/AuthContext';

export type AdminTabType =
  | 'dashboard'
  | 'products'
  | 'inventory'
  | 'orders'
  | 'promotions'
  | 'quotations'
  | 'customers'
  | 'reviews'
  | 'documents'
  | 'chatbot'
  | 'settings';

interface AdminLayoutProps {
  currentTab: AdminTabType;
  onSelectTab: (tab: AdminTabType) => void;
  onBackToStorefront: () => void;
  children: React.ReactNode;
}

const AdminContentSkeleton: React.FC = () => (
  <div className="space-y-6" aria-busy="true">
    <div className="flex justify-between items-center pb-4 border-b border-rule">
      <div className="space-y-2">
        <div className="h-6 w-56 bg-paper-2 rounded-input" />
        <div className="h-3.5 w-80 max-w-full bg-paper-2 rounded" />
      </div>
      <div className="h-9 w-32 bg-paper-2 rounded-input" />
    </div>

    <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
      {[1, 2, 3, 4].map(i => (
        <div key={i} className="bg-surface p-4 rounded-card border border-rule space-y-3">
          <div className="h-3.5 w-24 bg-paper-2 rounded" />
          <div className="h-7 w-28 bg-paper-2 rounded" />
          <div className="h-3 w-32 bg-paper-2 rounded" />
        </div>
      ))}
    </div>

    <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
      <div className="bg-surface p-5 rounded-card border border-rule h-60 space-y-4">
        <div className="h-4 w-44 bg-paper-2 rounded" />
        <div className="h-40 bg-paper-2 rounded-input" />
      </div>
      <div className="bg-surface p-5 rounded-card border border-rule h-60 space-y-4">
        <div className="h-4 w-44 bg-paper-2 rounded" />
        <div className="h-40 bg-paper-2 rounded-input" />
      </div>
    </div>
  </div>
);

export const AdminLayout: React.FC<AdminLayoutProps> = ({
  currentTab,
  onSelectTab,
  onBackToStorefront,
  children
}) => {
  const { user, logout } = useAuth();
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);

  const navItems: { key: AdminTabType; label: string; icon: React.ComponentType<{ className?: string }> }[] = [
    { key: 'dashboard', label: 'Tổng quan', icon: LayoutDashboard },
    { key: 'products', label: 'Sản phẩm', icon: Package },
    { key: 'inventory', label: 'Kho', icon: Boxes },
    { key: 'orders', label: 'Đơn hàng', icon: ClipboardList },
    { key: 'promotions', label: 'Khuyến mãi', icon: Tag },
    { key: 'quotations', label: 'Báo giá PC', icon: SlidersHorizontal },
    { key: 'customers', label: 'Khách hàng', icon: Users },
    { key: 'reviews', label: 'Đánh giá', icon: Star },
    { key: 'documents', label: 'Tài liệu', icon: FileText },
    { key: 'chatbot', label: 'Trợ lý phân tích', icon: MessageSquare },
    { key: 'settings', label: 'Cài đặt', icon: Settings }
  ];

  const activeItem = navItems.find(i => i.key === currentTab);
  const roleLabel = user?.role === 'warehouse' ? 'Nhân viên kho' : 'Quản trị viên';

  useEffect(() => {
    setMobileMenuOpen(false);
  }, [currentTab]);

  const renderNavButtons = () => (
    <nav aria-label="Điều hướng quản trị" className="px-2.5 space-y-0.5 py-2">
      {navItems.map(item => {
        const Icon = item.icon;
        const isActive = currentTab === item.key;
        return (
          <button
            key={item.key}
            type="button"
            onClick={() => React.startTransition(() => onSelectTab(item.key))}
            aria-current={isActive ? 'page' : undefined}
            className={`w-full min-h-[36px] flex items-center gap-2.5 px-3 py-1.5 rounded-input text-xs transition-colors cursor-pointer ${
              isActive
                ? 'bg-accent-wash text-accent font-semibold border border-accent-rule'
                : 'text-ink-2 hover:bg-paper-2 hover:text-ink font-medium border border-transparent'
            }`}
          >
            <Icon className={`w-4 h-4 flex-shrink-0 ${isActive ? 'text-accent' : 'text-muted'}`} />
            <span className="truncate">{item.label}</span>
          </button>
        );
      })}
    </nav>
  );

  return (
    <div className="min-h-screen bg-paper text-ink flex flex-col md:flex-row">
      {/* Desktop Sidebar */}
      <aside className="hidden md:flex md:w-60 bg-surface text-ink flex-col justify-between border-r border-rule flex-shrink-0">
        <div>
          <div className="p-4 border-b border-rule flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-input bg-accent text-accent-ink flex items-center justify-center font-bold text-xs flex-shrink-0">
              TS
            </div>
            <div className="min-w-0">
              <span className="text-sm font-bold text-ink block leading-tight">TechStore Admin</span>
              <span className="text-[11px] text-muted block">Quản trị cửa hàng</span>
            </div>
          </div>

          <div className="p-2.5 mx-2.5 mt-2.5 bg-paper rounded-input border border-rule flex items-center gap-2.5">
            <div className="w-8 h-8 rounded-input bg-surface border border-rule text-ink-2 flex items-center justify-center flex-shrink-0">
              <User className="w-4 h-4" />
            </div>
            <div className="flex-1 min-w-0">
              <p className="text-xs font-semibold text-ink truncate">{user?.name || 'Chủ cửa hàng'}</p>
              <p className="text-[11px] text-muted flex items-center gap-1">
                <Shield className="w-3 h-3" />
                <span>{roleLabel}</span>
              </p>
            </div>
          </div>

          <div className="mt-1 max-h-[calc(100vh-220px)] overflow-y-auto scrollbar-none">
            {renderNavButtons()}
          </div>
        </div>

        <div className="p-2.5 border-t border-rule space-y-1">
          <button
            type="button"
            onClick={onBackToStorefront}
            className="w-full min-h-[36px] flex items-center gap-2 px-3 py-1.5 rounded-input text-xs font-medium text-ink-2 hover:bg-paper-2 hover:text-ink transition-colors cursor-pointer"
          >
            <Store className="w-4 h-4 text-muted" />
            <span>Trang bán hàng</span>
          </button>
          <button
            type="button"
            onClick={() => {
              logout();
              onBackToStorefront();
            }}
            className="w-full min-h-[36px] flex items-center gap-2 px-3 py-1.5 rounded-input text-xs font-medium text-danger hover:bg-danger-bg transition-colors cursor-pointer"
          >
            <LogOut className="w-4 h-4" />
            <span>Đăng xuất</span>
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <main className="flex-1 flex flex-col min-w-0 overflow-y-auto">
        <header className="bg-surface border-b border-rule px-4 sm:px-6 py-2.5 flex items-center justify-between gap-2 sticky top-0 z-20">
          <div className="flex items-center gap-2 min-w-0 text-xs text-muted">
            <button
              type="button"
              onClick={() => setMobileMenuOpen(prev => !prev)}
              aria-expanded={mobileMenuOpen}
              aria-label={mobileMenuOpen ? 'Đóng menu điều hướng' : 'Mở menu điều hướng'}
              className="md:hidden min-w-[36px] min-h-[36px] inline-flex items-center justify-center rounded-input border border-rule bg-surface text-ink hover:bg-paper-2 cursor-pointer"
            >
              {mobileMenuOpen ? <X className="w-4 h-4" /> : <Menu className="w-4 h-4" />}
            </button>
            <span className="hidden sm:inline">Quản trị</span>
            <ChevronRight className="hidden sm:inline w-3.5 h-3.5 flex-shrink-0" />
            <span className="font-semibold text-ink truncate">
              {activeItem?.label}
            </span>
          </div>

          <div className="flex items-center gap-2 flex-shrink-0">
            <button
              type="button"
              onClick={onBackToStorefront}
              className="min-h-[34px] text-xs font-medium px-3 py-1.5 border border-field-border hover:border-accent rounded-input text-ink bg-surface hover:bg-paper-2 inline-flex items-center gap-1.5 transition-colors cursor-pointer"
            >
              <Store className="w-3.5 h-3.5 text-accent" />
              <span>Xem cửa hàng</span>
            </button>
          </div>
        </header>

        {/* Mobile Drawer Navigation */}
        {mobileMenuOpen && (
          <div className="md:hidden bg-surface border-b border-rule px-2 pb-3 space-y-2">
            <div className="mx-2.5 mt-2 p-2.5 bg-paper rounded-input border border-rule flex items-center justify-between gap-2">
              <div className="flex items-center gap-2 min-w-0">
                <User className="w-4 h-4 text-muted flex-shrink-0" />
                <div className="min-w-0">
                  <p className="text-xs font-semibold text-ink truncate">{user?.name || 'Chủ cửa hàng'}</p>
                  <p className="text-[11px] text-muted">{roleLabel}</p>
                </div>
              </div>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  logout();
                  onBackToStorefront();
                }}
                className="min-h-[32px] px-2.5 rounded-input text-xs font-medium text-danger border border-danger-rule bg-danger-bg cursor-pointer"
              >
                Đăng xuất
              </button>
            </div>
            {renderNavButtons()}
          </div>
        )}

        <div className="p-4 sm:p-6 flex-1 bg-paper">
          <React.Suspense fallback={<AdminContentSkeleton />}>
            {children}
          </React.Suspense>
        </div>
      </main>
    </div>
  );
};
