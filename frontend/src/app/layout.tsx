import type { Metadata, Viewport } from "next";
import type { ReactNode } from "react";
import Link from "next/link";
import { AppNavigation } from "@/components/AppNavigation";
import "./globals.css";

export const metadata: Metadata = {
  title: { default: "NutriSync", template: "%s | NutriSync" },
  description: "Ước tính dinh dưỡng món ăn Việt từ ảnh và ghi lại bữa ăn hằng ngày.",
};

export const viewport: Viewport = {
  themeColor: "#f7f8f3",
  viewportFit: "cover",
};

export default function RootLayout({ children }: Readonly<{ children: ReactNode }>) {
  return (
    <html lang="vi">
      <body>
        <a className="skip-link" href="#main-content">Bỏ qua điều hướng</a>
        <header className="app-header">
          <div className="app-width flex min-h-16 items-center justify-between gap-6">
            <Link href="/" className="brand-link" aria-label="NutriSync – Trang quét món ăn">
              <span className="brand-mark" aria-hidden="true" />
              <span>Nutri<span className="text-brand">Sync</span></span>
            </Link>
            <AppNavigation />
          </div>
        </header>
        <main id="main-content" tabIndex={-1} className="app-width page-content">
          {children}
        </main>
      </body>
    </html>
  );
}
