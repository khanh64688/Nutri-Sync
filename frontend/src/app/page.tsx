import type { Metadata } from "next";
import CameraCapture from "@/components/CameraCapture";

export const metadata: Metadata = { title: "Quét món ăn" };

export default function ScanPage() {
  return (
    <div className="space-y-5 sm:space-y-8">
      <div className="max-w-xl">
        <h1 className="page-title">Bữa ăn của bạn</h1>
        <p className="page-description">
          Chụp ảnh món ăn để ước tính calo, đạm, tinh bột và chất béo.
        </p>
      </div>

      <CameraCapture />

      <section className="tips" aria-labelledby="tips-heading">
        <h2 id="tips-heading" className="section-title">Mẹo chụp ảnh</h2>
        <ul className="mt-4 grid gap-4 sm:grid-cols-3">
          <li><span className="tip-dot" aria-hidden="true" />Đủ ánh sáng, ảnh rõ nét</li>
          <li><span className="tip-dot" aria-hidden="true" />Một món ăn trong khung hình</li>
          <li><span className="tip-dot" aria-hidden="true" />Thấy trọn khẩu phần ăn</li>
        </ul>
      </section>
      <footer className="photo-credit text-muted">
        Ảnh minh họa{" "}
        <a href="https://commons.wikimedia.org/wiki/File:B%C3%BAn_m%E1%BB%8Dc_s%C6%B0%E1%BB%9Dn.jpg">
          của Viethavvh
        </a>
        , giấy phép{" "}
        <a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a> (cắt theo khung hình).
      </footer>
    </div>
  );
}
