import { Link } from "@tanstack/react-router";
import { ArrowRight } from "lucide-react";

import { Button } from "@/components/ui/button";
import { useSession } from "@/hooks/use-session";
import { useTr } from "@/i18n/provider";

/** Thumb-level primary action on marketing pages, mobile only. */
export function MobileStickyCTA() {
  const tr = useTr();
  const { isAuthenticated } = useSession();

  return (
    <div className="sticky bottom-0 z-40 border-t border-border bg-background/95 p-3 pb-[calc(0.75rem+env(safe-area-inset-bottom))] backdrop-blur-xl md:hidden">
      <Button asChild size="lg" className="min-h-12 w-full">
        <Link to={isAuthenticated ? "/discover" : "/register"}>
          {tr("Tell us what you need to get done")}
          <ArrowRight className="size-4 rtl:rotate-180" aria-hidden />
        </Link>
      </Button>
    </div>
  );
}
