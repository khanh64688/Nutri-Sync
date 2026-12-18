"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const destinations = [
  { href: "/", label: "Quét món ăn", icon: "camera" },
  { href: "/nhat-ky", label: "Nhật ký", icon: "journal" },
] as const;

export function AppNavigation() {
  const pathname = usePathname();

  return (
    <nav className="app-nav" aria-label="Điều hướng chính">
      {destinations.map(({ href, label, icon }) => (
        <Link
          key={href}
          href={href}
          aria-current={pathname === href ? "page" : undefined}
          className="nav-link"
        >
          <span className={`nav-icon nav-icon-${icon}`} aria-hidden="true" />
          {label}
        </Link>
      ))}
    </nav>
  );
}
