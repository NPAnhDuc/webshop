import React from 'react';
import { BarChart2 } from 'lucide-react';

interface CuteRobotAvatarProps {
  mode?: 'customer' | 'admin';
  size?: 'sm' | 'md' | 'lg' | 'xl';
  showSpeechBubble?: boolean;
  speechText?: string;
  isWaving?: boolean;
  onClick?: () => void;
  className?: string;
}

// Mascot robot removed; kept lightweight static icon stub so imports remain compatible.
export const CuteRobotAvatar: React.FC<CuteRobotAvatarProps> = ({ className = '' }) => (
  <span
    aria-hidden="true"
    className={`inline-flex items-center justify-center w-8 h-8 rounded-md bg-accent-wash text-accent border border-accent-rule ${className}`}
  >
    <BarChart2 className="w-4 h-4" />
  </span>
);
