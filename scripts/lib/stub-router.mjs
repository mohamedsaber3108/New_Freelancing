// Stand-in for @tanstack/react-router in render tests: pages can render without a real router.
// A test sets globalThis.__router to { navigate(opts) } and reads the calls it recorded.
// A route file's `Route.options.component` is the page component.
import { createElement } from "react";

export const useRouter = () => globalThis.__router;
export const useNavigate = () => (opts) => globalThis.__router.navigate(opts);
export const useLocation = () => ({ pathname: globalThis.__pathname ?? "/", search: "", hash: "" });
export const useSearch = () => ({});
export const useParams = () => ({});
export const Link = ({ to, children, className }) => createElement("a", { href: String(to), className }, children);
export const createFileRoute = () => (options) => ({ options });
