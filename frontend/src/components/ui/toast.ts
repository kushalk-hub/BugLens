import { createContext, useContext } from 'react';

export interface ToastItem {
  id: number;
  title: string;
  tone: 'success' | 'error' | 'info';
  description?: string;
}

interface ToastContextValue {
  toast: (title: string, tone?: ToastItem['tone'], description?: string) => void;
}

export const ToastContext = createContext<ToastContextValue>({ toast: () => undefined });

export const useToast = () => useContext(ToastContext);
