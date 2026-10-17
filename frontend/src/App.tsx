import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { Layout } from '@/components/Layout';
import { NotFound } from '@/routes';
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
