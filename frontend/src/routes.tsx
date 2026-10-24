import { Link } from 'react-router-dom';

/**
 * Shared route-level components. Kept out of App.tsx so route elements can be
 * imported directly (e.g. by tests) without pulling in the whole router tree.
 */
export function NotFound() {
  return (
    <div className="flex flex-col items-center justify-center gap-4 p-6 text-center h-64">
      <span className="text-4xl">🔍</span>
      <h2 className="text-lg font-bold text-text-primary">Page not found</h2>
      <p className="text-sm text-text-muted">The page you are looking for does not exist.</p>
      <Link to="/app" className="text-sm text-accent-green hover:underline">
        Go to Dashboard
      </Link>
    </div>
  );
}
