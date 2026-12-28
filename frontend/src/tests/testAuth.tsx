import type { ReactNode } from 'react';
import { AuthProvider } from '@/contexts/AuthContext';
import type { AuthSession } from '@/services/auth';

// eslint-disable-next-line react-refresh/only-export-components
export const testAuthSession: AuthSession = {
  user: { id: 'user-1', email: 'developer@example.test', display_name: 'Test Developer' },
  csrf_token: 'csrf-test',
  projects: [{
    id: '00000000-0000-0000-0000-000000000001',
    name: 'Test project',
    slug: 'test-project',
    role: 'ADMIN',
  }],
};

export function TestAuth({ children }: { children: ReactNode }) {
  return <AuthProvider initialSession={testAuthSession}>{children}</AuthProvider>;
}
