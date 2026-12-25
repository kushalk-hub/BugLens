import { BrowserRouter, Navigate, Routes, Route } from 'react-router-dom';
import { Layout } from '@/components/Layout';
import { NotFound } from '@/routes';
import { OverviewPage } from '@/pages/OverviewPage';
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
import { LandingPage } from '@/pages/LandingPage';
import { TicketsPage } from '@/pages/TicketsPage';
import { AuthProvider } from '@/contexts/AuthContext';
import { ReviewQueuePage } from '@/pages/ReviewQueuePage';
import { ObservabilityPage } from '@/pages/ObservabilityPage';
import { ReleaseRiskPage } from '@/pages/ReleaseRiskPage';
import { DuplicateDetectionPage } from '@/pages/DuplicateDetectionPage';
import { CrashTestingPage } from '@/pages/CrashTestingPage';

function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/landing" element={<LandingPage />} />
          <Route path="/login" element={<Navigate to="/app" replace />} />
          <Route element={<Layout />}>
            <Route path="/app" element={<OverviewPage />} />
            <Route path="/submit" element={<SubmitBugPage />} />
            <Route path="/investigations" element={<InvestigationsListPage />} />
            <Route path="/investigations/:id" element={<InvestigationPage />} />
            <Route path="/investigations/:id/report" element={<ReportPage />} />
            <Route path="/graph" element={<CodeGraphPage />} />
            <Route path="/test-verification" element={<TestVerificationPage />} />
            <Route path="/observability" element={<ObservabilityPage />} />
            <Route path="/release-risk" element={<ReleaseRiskPage />} />
            <Route path="/repositories" element={<RepositoriesPage />} />
            <Route path="/integrations" element={<IntegrationsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/duplicates" element={<DuplicateDetectionPage />} />
            <Route path="/crash-testing" element={<CrashTestingPage />} />
            <Route path="/review-queue" element={<ReviewQueuePage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="/tickets" element={<TicketsPage />} />
            <Route path="*" element={<NotFound />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  );
}

export default App;
