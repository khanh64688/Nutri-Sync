import Image from "next/image";
import type { Metadata } from "next";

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

      <section className="surface scan-card" aria-labelledby="scan-heading">
        <div className="sample-photo">
          <Image
            src="/meal-example.jpg"
            alt="Ảnh minh họa một tô bún mọc chụp cận cảnh"
            fill
            sizes="(min-width: 768px) 45vw, 100vw"
            className="object-cover"
          />
          <div className="photo-frame" aria-hidden="true">
            <span /><span /><span /><span />
          </div>
          <span className="photo-label">Ảnh minh họa</span>
        </div>

        <div className="scan-details">
          <h2 id="scan-heading" className="section-title">Quét món ăn</h2>
          <p id="capture-status" className="text-muted leading-relaxed">
            Tính năng chụp và tải ảnh đang được phát triển.
          </p>
          <div className="mt-4 grid gap-3 min-[360px]:grid-cols-2 sm:mt-5 md:grid-cols-1">
            <button type="button" className="primary-action" disabled aria-describedby="capture-status">
              Chụp ảnh
            </button>
            <button type="button" className="secondary-action" disabled aria-describedby="capture-status">
              Chọn ảnh
            </button>
          </div>
        </div>
      </section>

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
