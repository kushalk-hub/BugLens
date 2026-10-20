import { Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from '@/components/light/AppShell';
import { SubmitBugPage } from '@/pages/SubmitBugPage';
import { InvestigationsListPage } from '@/pages/InvestigationsListPage';
import { InvestigationPage } from '@/pages/InvestigationPage';
import { ReportPage } from '@/pages/ReportPage';
import { RepositoriesPage } from '@/pages/RepositoriesPage';
import { ReportsPage } from '@/pages/ReportsPage';
import { MetricsPage } from '@/pages/MetricsPage';
import { SettingsPage } from '@/pages/SettingsPage';
import { EmptyState } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';
import { Link } from 'react-router-dom';

export function NotFound() {
  return (
    <div className="mx-auto w-full max-w-2xl flex-1 p-8">
      <EmptyState
        icon="search_off"
        title="Page not found"
        body="The page you are looking for does not exist in this demo build."
        action={
          <Link to="/repositories">
            <LButton variant="yellow">Go to Repositories</LButton>
          </Link>
        }
      />
    </div>
  );
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<AppShell />}>
        <Route index element={<Navigate to="/repositories" replace />} />
        <Route path="submit" element={<SubmitBugPage />} />
        <Route path="investigations" element={<InvestigationsListPage />} />
        <Route path="investigations/:id" element={<InvestigationPage />} />
        <Route path="investigations/:id/report" element={<ReportPage />} />
        <Route path="repositories" element={<RepositoriesPage />} />
        <Route path="reports" element={<ReportsPage />} />
        <Route path="metrics" element={<MetricsPage />} />
        <Route path="settings" element={<SettingsPage />} />
        <Route path="graph" element={<Navigate to="/investigations" replace />} />
        <Route path="test-verification" element={<Navigate to="/investigations" replace />} />
        <Route path="integrations" element={<Navigate to="/investigations" replace />} />
        <Route path="*" element={<NotFound />} />
      </Route>
    </Routes>
  );
}
