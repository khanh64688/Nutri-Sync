# Báo cáo học phần NutriSync

Mở `main.tex` bằng XeLaTeX hoặc tải thư mục này lên Overleaf và chọn **XeLaTeX** trong phần cài đặt trình biên dịch. Điền tên học phần theo đề cương, khoa hoặc đơn vị, họ tên, mã sinh viên, lớp, giảng viên hướng dẫn và thời điểm nộp trong `cover-info.tex`.

Nếu nội dung bìa có dấu gạch dưới, nhập `\_` để LaTeX in dấu `_` trong PDF.

Biên dịch cục bộ từ thư mục này với TeX Live hoặc MiKTeX. Nếu có `latexmk`, chạy `latexmk -xelatex main.tex`. Nếu gọi `xelatex` trực tiếp, chạy ít nhất hai lượt để cập nhật mục lục và tham chiếu. Tectonic cũng có thể biên dịch bằng `tectonic main.tex` khi đã có gói tài nguyên TeX.

Trang bìa có khung đôi và logo, dùng bố cục tham khảo từ [mẫu tốt nghiệp UET của Lê Duy Quang](https://github.com/leduyquang753/uet-graduation-latex/tree/86756f6). Bản học phần dùng một bìa với các trường học phần, mã sinh viên và lớp. Logo cùng thông báo bản quyền MIT nằm trong thư mục `assets/`. Sơ đồ và hình minh họa tinh chỉnh dùng TikZ, biểu đồ giữ riêng dùng Matplotlib. Các ảnh minh họa nằm trong `assets/benchmark/` và được ghi tác giả, nguồn và giấy phép ngay dưới ảnh.

Các dự đoán tinh chỉnh trong `evaluation/results/` được thu trên benchmark 2.2.0. Phụ lục hướng dẫn chấm lại theo nhãn phiên bản 2.3.0. Chương kết quả báo chỉ số cuối cùng từ TASK-4.2 trên 30 ảnh giữ riêng, lượt chẩn đoán sáu ảnh cân bằng, và kết quả kiểm thử tích hợp. Năm biểu đồ PDF vector trong `assets/charts/` được tạo bằng `just report-charts` tại thư mục gốc, từ chính hai tệp kết quả đã lưu, không gọi AI. Xem [kết quả thực nghiệm](../EXPERIMENTAL_RESULTS.md) để đọc số liệu và phân tích lỗi theo ảnh.

Sơ đồ luồng từ ảnh đến nhật ký nằm ở Chương 3. Tệp `flow-diagram-document.pdf` là bản sơ đồ độc lập, dùng cùng mã TikZ trong `flow-diagram.tex`. Có thể biên dịch lại bằng `xelatex flow-diagram-document.tex` hoặc `tectonic flow-diagram-document.tex`.

## Bản nộp và bài trình bày

- [Báo cáo hoàn chỉnh (PDF)](main.pdf) sử dụng thông tin bìa trong `cover-info.tex`.
- [Bài trình bày HTML](presentation.html) gồm 17 slide tiếng Việt về kiến trúc, nhận dạng, công thức dinh dưỡng, benchmark, độ trễ, chi phí và giới hạn nghiên cứu. Có thể mở trực tiếp tệp HTML trong trình duyệt. Ảnh và biểu đồ đã được nhúng vào tệp để sử dụng ngoại tuyến.
- [Kịch bản thuyết trình 5 phút](speaking-script.md) gồm lời thoại cho từng slide và mốc thời gian tập dượt.

Dùng phím ← / → để chuyển slide, Home / End để về đầu / cuối, F để trình chiếu toàn màn hình và N để xem ghi chú thuyết trình. Nút **In / PDF** in toàn bộ slide ở tỷ lệ 16:9.
