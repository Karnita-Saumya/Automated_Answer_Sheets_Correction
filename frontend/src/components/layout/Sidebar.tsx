import { ScanText } from "lucide-react";
import { NavLink } from "react-router-dom";

import { NAV_ITEMS } from "@/app/navigation";
import { HealthIndicator } from "@/components/HealthIndicator";
import { cn } from "@/lib/utils";

export function Sidebar() {
  return (
    <aside className="bg-sidebar text-sidebar-foreground border-sidebar-border flex w-64 shrink-0 flex-col border-r">
      <div className="flex items-center gap-2 px-5 py-5">
        <div className="bg-primary text-primary-foreground flex size-8 items-center justify-center rounded-md">
          <ScanText className="size-4" />
        </div>
        <div className="leading-tight">
          <div className="text-sm font-semibold">Answer Evaluation Lab</div>
          <div className="text-muted-foreground text-xs">Prototype</div>
        </div>
      </div>

      <nav aria-label="Main" className="flex-1 space-y-0.5 px-3">
        {NAV_ITEMS.map(({ path, label, icon: Icon }) => (
          <NavLink
            key={path}
            to={path}
            end={path === "/"}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                isActive
                  ? "bg-sidebar-accent text-sidebar-accent-foreground font-medium"
                  : "text-muted-foreground hover:bg-sidebar-accent/60 hover:text-sidebar-accent-foreground",
              )
            }
          >
            <Icon className="size-4" />
            {label}
          </NavLink>
        ))}
      </nav>

      <div className="p-3">
        <HealthIndicator />
      </div>
    </aside>
  );
}
