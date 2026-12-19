import type { Metadata } from "next";
import DailyLogDashboard from "@/components/DailyLogDashboard";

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

      <DailyLogDashboard />
    </div>
  );
}
