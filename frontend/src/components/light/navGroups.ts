export type SidebarActive =
  | 'dashboard'
  | 'canvas'
  | 'history'
  | 'duplicates'
  | 'crash'
  | 'reports'
  | 'graph'
  | 'verification'
  | 'risk'
  | 'observability'
  | 'repositories'
  | 'metrics'
  | 'integrations'
  | 'settings';

interface NavItem {
  id: SidebarActive;
  to: string;
  icon: string;
  label: string;
}

export const NAV_GROUPS: Array<{ title: string; items: NavItem[] }> = [
  {
    title: 'Workspace',
    items: [
      { id: 'dashboard', to: '/', icon: 'dashboard', label: 'Dashboard' },
      { id: 'canvas', to: '/submit', icon: 'bug_report', label: 'Investigation Canvas' },
      { id: 'history', to: '/investigations', icon: 'history', label: 'Investigation History' },
      { id: 'duplicates', to: '/duplicates', icon: 'content_copy', label: 'Duplicate Detection' },
      { id: 'graph', to: '/graph', icon: 'account_tree', label: 'Code Dependency Graph' },
      { id: 'reports', to: '/reports', icon: 'assignment', label: 'Historical Knowledge Base' },
    ],
  },
  {
    title: 'Engineering',
    items: [
      { id: 'verification', to: '/test-verification', icon: 'verified', label: 'Fix Verification' },
      { id: 'risk', to: '/release-risk', icon: 'gavel', label: 'Release Risk' },
      { id: 'crash', to: '/crash-testing', icon: 'bug_report', label: 'Crash Testing' },
      { id: 'repositories', to: '/repositories', icon: 'folder_copy', label: 'Repositories' },
    ],
  },
  {
    title: 'Observability',
    items: [
      { id: 'observability', to: '/observability', icon: 'monitoring', label: 'Monitoring & Logs' },
      { id: 'metrics', to: '/metrics', icon: 'analytics', label: 'Metrics' },
    ],
  },
  {
    title: 'System',
    items: [
      { id: 'integrations', to: '/integrations', icon: 'hub', label: 'Integrations' },
      { id: 'settings', to: '/settings', icon: 'settings', label: 'Settings' },
    ],
  },
];
