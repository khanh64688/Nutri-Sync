# Báo cáo học phần NutriSync

Mở `main.tex` bằng XeLaTeX hoặc tải thư mục này lên Overleaf và chọn **XeLaTeX** trong phần cài đặt trình biên dịch. Điền tên học phần theo đề cương, khoa hoặc đơn vị, họ tên, mã sinh viên, lớp, giảng viên hướng dẫn và thời điểm nộp trong `cover-info.tex`.

Nếu nội dung bìa có dấu gạch dưới, nhập `\_` để LaTeX in dấu `_` trong PDF.

Biên dịch cục bộ từ thư mục này với TeX Live hoặc MiKTeX. Nếu có `latexmk`, chạy `latexmk -xelatex main.tex`. Nếu gọi `xelatex` trực tiếp, chạy ít nhất hai lượt để cập nhật mục lục và tham chiếu. Tectonic cũng có thể biên dịch bằng `tectonic main.tex` khi đã có gói tài nguyên TeX.

Trang bìa có khung đôi và logo, dùng bố cục tham khảo từ [mẫu tốt nghiệp UET của Lê Duy Quang](https://github.com/leduyquang753/uet-graduation-latex/tree/86756f6). Bản học phần dùng một bìa với các trường học phần, mã sinh viên và lớp. Logo cùng thông báo bản quyền MIT nằm trong thư mục `assets/`. Biểu đồ được vẽ bằng TikZ. Các ảnh minh họa nằm trong `assets/benchmark/` và được ghi tác giả, nguồn và giấy phép ngay dưới ảnh.

Các dự đoán tinh chỉnh trong `evaluation/results/` được thu trên benchmark 2.2.0. Phụ lục hướng dẫn chấm lại theo nhãn phiên bản 2.3.0. Chương kết quả báo riêng lượt TASK-4.1 trên 30 ảnh giữ riêng, lượt chẩn đoán sáu ảnh cân bằng và kết quả kiểm thử backend Giai đoạn 2.
