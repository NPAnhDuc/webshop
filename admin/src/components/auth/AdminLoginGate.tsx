import React, { useState, useRef, useEffect } from 'react';
import {
  ShieldCheck,
  Lock,
  User,
  KeyRound,
  QrCode,
  AlertCircle,
  Eye,
  EyeOff,
  CheckCircle2,
  X
} from 'lucide-react';
import { adminLogin, fetchOtpSetup, fetchAdminSetupQr, fetchSetupQrStatus } from '../../services/api';
import { useAuth } from '../../context/AuthContext';

interface AdminLoginGateProps {
  onSuccess: () => void;
}

export const AdminLoginGate: React.FC<AdminLoginGateProps> = ({ onSuccess }) => {
  const { login } = useAuth();

  const [username, setUsername] = useState('');
  const [password, setPassword] = useState('');
  const [showPassword, setShowPassword] = useState(false);

  const [otpDigits, setOtpDigits] = useState(['', '', '', '', '', '']);
  const inputRefs = useRef<(HTMLInputElement | null)[]>([]);

  const [loading, setLoading] = useState(false);
  const [errorMessage, setErrorMessage] = useState('');
  const [showOtpModal, setShowOtpModal] = useState(false);
  const [otpSetupInfo, setOtpSetupInfo] = useState<any>(null);

  const [qrLoading, setQrLoading] = useState(false);
  const [qrData, setQrData] = useState<{
    qrCodeDataUrl: string;
    secret: string;
    account: string;
  } | null>(null);
  const [copiedSecret, setCopiedSecret] = useState(false);
  const [qrEnrollmentOpen, setQrEnrollmentOpen] = useState(false);

  useEffect(() => {
    fetchSetupQrStatus().then(setQrEnrollmentOpen);
  }, []);

  const handleOpenQrModal = async () => {
    if (!username.trim() || !password.trim()) {
      setErrorMessage('Vui lòng nhập Tên đăng nhập và Mật khẩu trước để tạo mã QR liên kết.');
      return;
    }
    setErrorMessage('');
    setShowOtpModal(true);
    setQrLoading(true);
    try {
      const res = await fetchAdminSetupQr({
        username: username.trim(),
        password
      });
      if (res.success && res.data) {
        setQrData(res.data);
      } else {
        setErrorMessage(res.message || 'Không thể tạo mã QR.');
        setShowOtpModal(false);
      }
    } catch (err: any) {
      setErrorMessage('Lỗi khi tạo mã QR: ' + (err.message || 'Không thể kết nối'));
      setShowOtpModal(false);
    } finally {
      setQrLoading(false);
    }
  };

  const handleCopySecret = () => {
    if (qrData?.secret) {
      navigator.clipboard.writeText(qrData.secret);
      setCopiedSecret(true);
      setTimeout(() => setCopiedSecret(false), 2500);
    }
  };

  useEffect(() => {
    fetchOtpSetup()
      .then(info => setOtpSetupInfo(info))
      .catch(() => {});
  }, []);

  const handleOtpChange = (index: number, value: string) => {
    const cleanVal = value.replace(/\D/g, '');
    if (!cleanVal) {
      const newDigits = [...otpDigits];
      newDigits[index] = '';
      setOtpDigits(newDigits);
      return;
    }

    if (cleanVal.length > 1) {
      const pasted = cleanVal.slice(0, 6).split('');
      const newDigits = [...otpDigits];
      pasted.forEach((char, i) => {
        if (i < 6) newDigits[i] = char;
      });
      setOtpDigits(newDigits);
      const nextIndex = Math.min(pasted.length, 5);
      inputRefs.current[nextIndex]?.focus();
      return;
    }

    const newDigits = [...otpDigits];
    newDigits[index] = cleanVal[0];
    setOtpDigits(newDigits);

    if (index < 5 && cleanVal) {
      inputRefs.current[index + 1]?.focus();
    }
  };

  const handleKeyDown = (index: number, e: React.KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Backspace' && !otpDigits[index] && index > 0) {
      inputRefs.current[index - 1]?.focus();
    }
  };

  const handleQuickFillCurrentDevOtp = () => {
    if (otpSetupInfo?.currentDevOtp) {
      setOtpDigits(otpSetupInfo.currentDevOtp.split(''));
      setErrorMessage('');
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setErrorMessage('');

    const fullOtp = otpDigits.join('');
    if (fullOtp.length !== 6) {
      setErrorMessage('Vui lòng nhập đủ 6 chữ số mã OTP xác thực.');
      return;
    }

    setLoading(true);
    try {
      const res = await adminLogin({
        username: username.trim(),
        password: password.trim(),
        otp: fullOtp
      });

      if (res.success && res.token && res.user) {
        login(res.token, res.user);
        onSuccess();
      } else {
        setErrorMessage(res.message || 'Xác thực không thành công.');
      }
    } catch (err: any) {
      setErrorMessage('Lỗi kết nối tới máy chủ API: ' + (err.message || 'Không thể xác thực'));
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-paper text-ink flex items-center justify-center p-4">
      <div className="w-full max-w-md bg-surface border border-rule rounded-card p-6 sm:p-8 space-y-6">
        {/* Header */}
        <div className="space-y-2 text-center">
          <div className="inline-flex items-center justify-center w-11 h-11 rounded-input bg-accent-wash text-accent border border-accent-rule">
            <ShieldCheck className="w-5 h-5" />
          </div>
          <h1 className="text-xl font-bold text-ink tracking-tight">
            TechStore Admin
          </h1>
          <p className="text-xs text-muted">
            Đăng nhập quản trị cửa hàng (Xác thực 2 lớp OTP)
          </p>
        </div>

        {/* Error Alert */}
        {errorMessage && (
          <div
            role="alert"
            className="p-3 bg-danger-bg border border-danger-rule rounded-input flex flex-col gap-2 text-xs text-danger"
          >
            <div className="flex items-start gap-2">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <div className="flex-1 leading-relaxed font-medium">{errorMessage}</div>
            </div>
            {qrEnrollmentOpen && errorMessage.includes('OTP') && (
              <button
                type="button"
                onClick={handleOpenQrModal}
                className="self-start min-h-[32px] px-2 text-xs text-accent hover:underline font-semibold inline-flex items-center gap-1.5 whitespace-nowrap cursor-pointer"
              >
                <QrCode className="w-3.5 h-3.5" />
                <span>Mở mã QR liên kết</span>
              </button>
            )}
          </div>
        )}

        {/* Login Form */}
        <form onSubmit={handleSubmit} className="space-y-4 text-xs">
          <div className="space-y-1.5">
            <label htmlFor="admin-username" className="block font-semibold text-ink-2">
              Tên đăng nhập
            </label>
            <div className="relative flex items-center">
              <User className="w-4 h-4 text-muted absolute left-3 pointer-events-none" />
              <input
                id="admin-username"
                type="text"
                value={username}
                onChange={e => setUsername(e.target.value)}
                placeholder="admin hoặc kho"
                className="w-full min-h-[40px] pl-9 pr-3 py-2 bg-surface border border-field-border focus:border-accent rounded-input text-ink placeholder:text-muted text-sm"
                required
              />
            </div>
          </div>

          <div className="space-y-1.5">
            <div className="flex items-center justify-between gap-2">
              <label htmlFor="admin-password" className="block font-semibold text-ink-2">
                Mật khẩu
              </label>
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="min-h-[32px] px-2 rounded-input text-xs text-muted hover:text-ink hover:bg-paper-2 cursor-pointer inline-flex items-center gap-1 font-medium"
              >
                {showPassword ? <EyeOff className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                <span>{showPassword ? 'Ẩn' : 'Hiện'}</span>
              </button>
            </div>
            <div className="relative flex items-center">
              <Lock className="w-4 h-4 text-muted absolute left-3 pointer-events-none" />
              <input
                id="admin-password"
                type={showPassword ? 'text' : 'password'}
                value={password}
                onChange={e => setPassword(e.target.value)}
                placeholder="Nhập mật khẩu quản trị"
                className="w-full min-h-[40px] pl-9 pr-3 py-2 bg-surface border border-field-border focus:border-accent rounded-input text-ink placeholder:text-muted text-sm"
                required
              />
            </div>
          </div>

          {/* 2FA OTP */}
          <div className="space-y-2 pt-2 border-t border-rule">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-1.5">
                <KeyRound className="w-3.5 h-3.5 text-muted" />
                <span className="font-semibold text-ink-2">Mã xác thực 2FA (OTP 6 số)</span>
              </div>
              {qrEnrollmentOpen && (
                <button
                  type="button"
                  onClick={handleOpenQrModal}
                  className="min-h-[32px] px-2 text-xs text-accent hover:underline inline-flex items-center gap-1 cursor-pointer font-medium"
                >
                  <QrCode className="w-3.5 h-3.5" />
                  <span>Quét mã QR liên kết</span>
                </button>
              )}
            </div>

            <div className="grid grid-cols-6 gap-1.5 sm:gap-2 pt-1">
              {otpDigits.map((digit, idx) => (
                <input
                  key={idx}
                  ref={el => { inputRefs.current[idx] = el; }}
                  type="text"
                  inputMode="numeric"
                  aria-label={`Chữ số OTP thứ ${idx + 1}`}
                  maxLength={1}
                  value={digit}
                  onChange={e => handleOtpChange(idx, e.target.value)}
                  onKeyDown={e => handleKeyDown(idx, e)}
                  className="w-full min-w-0 h-11 text-center text-base font-semibold num rounded-input bg-surface border border-field-border text-ink focus:border-accent"
                />
              ))}
            </div>

            <div className="flex items-center justify-between text-xs text-muted pt-1">
              <span>Đổi mới mỗi 30 giây</span>
              {otpSetupInfo?.currentDevOtp && (
                <button
                  type="button"
                  onClick={handleQuickFillCurrentDevOtp}
                  className="min-h-[32px] px-2 text-accent hover:underline cursor-pointer font-medium"
                  title="Lấy mã TOTP hiện tại (chỉ môi trường dev)"
                >
                  Điền mã Live (dev)
                </button>
              )}
            </div>
          </div>

          <div className="pt-2">
            <button
              type="submit"
              disabled={loading}
              className="w-full min-h-[42px] py-2.5 px-4 bg-accent hover:bg-accent-hover text-accent-ink font-semibold rounded-input text-sm cursor-pointer inline-flex items-center justify-center gap-2 whitespace-nowrap disabled:opacity-60 transition-colors"
            >
              {loading ? (
                <span>Đang xác thực…</span>
              ) : (
                <span className="inline-flex items-center gap-2 whitespace-nowrap">
                  <Lock className="w-4 h-4" />
                  <span>Đăng nhập</span>
                </span>
              )}
            </button>
          </div>
        </form>

        <div className="p-3 bg-paper border border-rule rounded-input text-xs text-muted space-y-1">
          <div className="font-semibold text-ink-2 flex items-center gap-1.5">
            <ShieldCheck className="w-3.5 h-3.5 text-muted" />
            <span>Lưu ý bảo mật</span>
          </div>
          <p className="text-xs leading-relaxed">
            Tài khoản, mật khẩu và khóa OTP được cấu hình trên máy chủ. Phiên đăng nhập tự hết hạn khi quá thời gian quy định.
          </p>
        </div>
      </div>

      {/* QR Code Modal */}
      {showOtpModal && (
        <div
          role="dialog"
          aria-modal="true"
          className="fixed inset-0 z-50 bg-ink/40 flex items-center justify-center p-4"
        >
          <div className="bg-surface border border-rule max-w-md w-full rounded-card p-6 space-y-4">
            <div className="flex items-center justify-between pb-3 border-b border-rule">
              <div className="flex items-center gap-2 text-ink font-semibold text-sm">
                <QrCode className="w-4 h-4 text-accent" />
                <span>Liên kết Google Authenticator</span>
              </div>
              <button
                type="button"
                onClick={() => setShowOtpModal(false)}
                aria-label="Đóng cửa sổ"
                className="min-w-[32px] min-h-[32px] inline-flex items-center justify-center text-muted hover:text-ink hover:bg-paper-2 rounded-input cursor-pointer"
              >
                <X className="w-4 h-4" />
              </button>
            </div>

            {qrLoading ? (
              <div className="py-10 flex flex-col items-center justify-center gap-3">
                <div className="w-7 h-7 border-2 border-rule border-t-accent rounded-full animate-spin" />
                <p className="text-xs text-muted">Đang tạo mã QR bảo mật…</p>
              </div>
            ) : qrData ? (
              <div className="space-y-4 text-xs text-ink-2">
                <div className="flex flex-col items-center justify-center gap-2">
                  <div className="p-2 bg-surface border border-rule rounded-input">
                    <img
                      src={qrData.qrCodeDataUrl}
                      alt="Mã QR Google Authenticator"
                      className="w-48 h-48 block"
                    />
                  </div>
                  <span className="text-xs text-muted">
                    Tài khoản: <strong className="text-ink">{qrData.account}</strong>
                  </span>
                </div>

                <div className="p-3 bg-paper rounded-input border border-rule space-y-1.5">
                  <div className="font-semibold text-ink flex items-center gap-1.5">
                    <CheckCircle2 className="w-4 h-4 text-ok" />
                    <span>Hướng dẫn quét mã (thực hiện 1 lần)</span>
                  </div>
                  <ol className="list-decimal list-inside space-y-1 text-xs text-ink-2 pl-1 leading-relaxed">
                    <li>Mở ứng dụng <strong>Google Authenticator</strong> trên điện thoại.</li>
                    <li>Chọn dấu <strong>+</strong> và chọn <strong>Quét mã QR</strong>.</li>
                    <li>Đưa camera vào mã QR phía trên để ghép nối.</li>
                  </ol>
                </div>

                <div className="p-2.5 bg-paper rounded-input border border-rule flex items-center justify-between gap-2">
                  <div className="min-w-0 space-y-0.5">
                    <div className="text-[11px] text-muted">Khóa dự phòng khi không quét được camera</div>
                    <div className="font-mono text-ink text-xs font-semibold select-all break-all">
                      {qrData.secret}
                    </div>
                  </div>
                  <button
                    type="button"
                    onClick={handleCopySecret}
                    className="min-h-[34px] px-3 bg-surface border border-field-border hover:bg-paper-2 text-ink text-xs rounded-input cursor-pointer font-medium shrink-0"
                  >
                    {copiedSecret ? 'Đã chép' : 'Sao chép'}
                  </button>
                </div>
              </div>
            ) : (
              <div className="p-4 text-center text-xs text-danger">
                Không thể tải mã QR. Vui lòng kiểm tra lại mật khẩu đăng nhập.
              </div>
            )}

            <div className="pt-1">
              <button
                type="button"
                onClick={() => setShowOtpModal(false)}
                className="w-full min-h-[38px] py-2 px-3 bg-accent hover:bg-accent-hover text-accent-ink font-semibold rounded-input text-xs whitespace-nowrap cursor-pointer transition-colors"
              >
                Đóng và nhập OTP
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
