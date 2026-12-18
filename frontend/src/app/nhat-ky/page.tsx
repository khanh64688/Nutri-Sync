import type { Metadata } from "next";
import Link from "next/link";

export const metadata: Metadata = { title: "Nhật ký" };

export default function DailyLogPage() {
  return (
    <div className="space-y-6 sm:space-y-8">
      <div className="max-w-xl">
        <h1 className="page-title">Nhật ký bữa ăn</h1>
        <p className="page-description">
          Theo dõi lượng calo và các chất dinh dưỡng từ những món ăn đã lưu.
        </p>
      </div>

      <section className="surface flex flex-col items-center gap-4 px-5 py-12 text-center sm:px-10 sm:py-20" aria-labelledby="daily-log-heading">
        <span className="journal-mark" aria-hidden="true">
          <span className="nav-icon nav-icon-journal" />
        </span>
        <div className="max-w-sm space-y-2">
          <h2 id="daily-log-heading" className="section-title">Bữa ăn hôm nay</h2>
          <p className="text-muted leading-relaxed">
            Nhật ký và tổng kết dinh dưỡng đang được phát triển.
          </p>
        </div>
        <Link href="/" className="primary-action mt-2 w-full sm:w-auto">
          Về trang quét món ăn
        </Link>
      </section>
    </div>
  );
}
