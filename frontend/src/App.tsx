import { BrowserRouter, Routes, Route, Link } from 'react-router-dom';
import { Layout } from '@/components/Layout';
import { DashboardPage } from '@/pages/DashboardPage';
import { SubmitBugPage } from '@/pages/SubmitBugPage';
import { InvestigationsListPage } from '@/pages/InvestigationsListPage';
import { InvestigationPage } from '@/pages/InvestigationPage';
import { ReportPage } from '@/pages/ReportPage';
import { CodeGraphPage } from '@/pages/CodeGraphPage';
import { TestVerificationPage } from '@/pages/TestVerificationPage';
import { RepositoriesPage } from '@/pages/RepositoriesPage';
import { IntegrationsPage } from '@/pages/IntegrationsPage';
import { ReportsPage } from '@/pages/ReportsPage';
import { SettingsPage } from '@/pages/SettingsPage';

function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center h-64 gap-4 text-center p-6">
      <span className="text-4xl">🔍</span>
      <h2 className="text-lg font-bold text-text-primary">Page not found</h2>
      <p className="text-sm text-text-muted">The page you are looking for does not exist.</p>
      <Link to="/" className="text-accent-green hover:underline text-sm">Go to Dashboard</Link>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<DashboardPage />} />
          <Route path="submit" element={<SubmitBugPage />} />
          <Route path="investigations" element={<InvestigationsListPage />} />
          <Route path="investigations/:id" element={<InvestigationPage />} />
          <Route path="investigations/:id/report" element={<ReportPage />} />
          <Route path="graph" element={<CodeGraphPage />} />
          <Route path="test-verification" element={<TestVerificationPage />} />
          <Route path="repositories" element={<RepositoriesPage />} />
          <Route path="integrations" element={<IntegrationsPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFound />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}

export default App;
