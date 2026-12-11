import { Link } from 'react-router-dom';
import { SearchX } from 'lucide-react';

export default function NotFound() {
  return (
    <section className="flex min-h-[60vh] flex-col items-center justify-center text-center">
      <SearchX className="mb-4 h-10 w-10 text-accent-purple" />
      <p className="text-sm font-semibold uppercase tracking-widest text-accent-purple">404</p>
      <h1 className="mt-2 text-2xl font-bold text-text-primary">Page not found</h1>
      <p className="mt-2 max-w-sm text-sm text-text-secondary">
        The page you are looking for does not exist or may have moved.
      </p>
      <Link
        to="/"
        className="mt-6 rounded-xl bg-accent-purple px-4 py-2 text-sm font-semibold text-white hover:bg-accent-purple/80"
      >
        Return home
      </Link>
    </section>
  );
}
