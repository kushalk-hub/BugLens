import { lazy, Suspense } from 'react';
import { Link, Navigate, Route, Routes } from 'react-router-dom';
import { AppShell } from '@/components/light/AppShell';
import { EmptyState } from '@/components/light/Panels';
import { LButton } from '@/components/light/LButton';

const DashboardPage = lazy(() => import('@/pages/DashboardPage').then(m => ({ default: m.DashboardPage })));
const SubmitBugPage = lazy(() => import('@/pages/SubmitBugPage').then(m => ({ default: m.SubmitBugPage })));
const InvestigationsListPage = lazy(() => import('@/pages/InvestigationsListPage').then(m => ({ default: m.InvestigationsListPage })));
const InvestigationPage = lazy(() => import('@/pages/InvestigationPage').then(m => ({ default: m.InvestigationPage })));
const ReportPage = lazy(() => import('@/pages/ReportPage').then(m => ({ default: m.ReportPage })));
const RepositoriesPage = lazy(() => import('@/pages/RepositoriesPage').then(m => ({ default: m.RepositoriesPage })));
const DuplicateDetectionPage = lazy(() => import('@/pages/DuplicateDetectionPage').then(m => ({ default: m.DuplicateDetectionPage })));
const CrashTestingPage = lazy(() => import('@/pages/CrashTestingPage').then(m => ({ default: m.CrashTestingPage })));
const ObservabilityPage = lazy(() => import('@/pages/ObservabilityPage').then(m => ({ default: m.ObservabilityPage })));
const CodeGraphPage = lazy(() => import('@/pages/CodeGraphPage').then(m => ({ default: m.CodeGraphPage })));
const TestVerificationPage = lazy(() => import('@/pages/TestVerificationPage').then(m => ({ default: m.TestVerificationPage })));
const ReleaseRiskPage = lazy(() => import('@/pages/ReleaseRiskPage').then(m => ({ default: m.ReleaseRiskPage })));
const ReportsPage = lazy(() => import('@/pages/ReportsPage').then(m => ({ default: m.ReportsPage })));
const MetricsPage = lazy(() => import('@/pages/MetricsPage').then(m => ({ default: m.MetricsPage })));
const SettingsPage = lazy(() => import('@/pages/SettingsPage').then(m => ({ default: m.SettingsPage })));
const IntegrationsPage = lazy(() => import('@/pages/IntegrationsPage').then(m => ({ default: m.IntegrationsPage })));

export function NotFound() {
  return (
    <div className="mx-auto w-full max-w-2xl flex-1 p-8">
      <EmptyState
        icon="search_off"
        title="Page not found"
        body="The page you are looking for does not exist in this build."
        action={
          <LButton variant="yellow" asChild>
            <Link to="/">Go to Dashboard</Link>
          </LButton>
        }
      />
    </div>
  );
}

export function AppRoutes() {
  return (
    <Suspense fallback={<div className="p-6 text-sm text-text-muted">Loading view...</div>}>
      <Routes>
        <Route path="/" element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="submit" element={<SubmitBugPage />} />
          <Route path="investigations" element={<InvestigationsListPage />} />
          <Route path="investigations/:id" element={<InvestigationPage />} />
          <Route path="investigations/:id/report" element={<ReportPage />} />
          <Route path="repositories" element={<RepositoriesPage />} />
          <Route path="duplicates" element={<DuplicateDetectionPage />} />
          <Route path="crash-testing" element={<CrashTestingPage />} />
          <Route path="reports" element={<ReportsPage />} />
          <Route path="graph" element={<CodeGraphPage />} />
          <Route path="test-verification" element={<TestVerificationPage />} />
          <Route path="release-risk" element={<ReleaseRiskPage />} />
          <Route path="observability" element={<ObservabilityPage />} />
          <Route path="integrations" element={<IntegrationsPage />} />
          <Route path="metrics" element={<MetricsPage />} />
          <Route path="settings" element={<SettingsPage />} />
          <Route path="*" element={<NotFound />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Suspense>
  );
}
