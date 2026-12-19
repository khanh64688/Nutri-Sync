# Kịch bản thuyết trình NutriSync — 5 phút

**Sinh viên:** Trần Gia Khánh · **Học phần:** Dự Án Khoa Học

Kịch bản gồm 17 phần tương ứng với [bài trình bày HTML](presentation.html). Tổng thời lượng dự kiến là **5 phút (300 giây)**. Lời thoại được viết theo ngôi xưng “em” để trình bày trước giảng viên. Các gợi ý chỉ hình hoặc chuyển trang là chỉ dẫn khi tập dượt, không cần đọc thành tiếng.

## Slide 1 — Mở đầu (0:00–0:10 · 10 giây)

> Kính thưa thầy cô, em là Trần Gia Khánh. Hôm nay, em xin trình bày NutriSync, hệ thống ước lượng dinh dưỡng món ăn Việt Nam từ ảnh chụp điện thoại.

*Gợi ý: Chào hội đồng, sau đó chuyển trang.*

## Slide 2 — Bài toán nghiên cứu (0:10–0:23 · 13 giây)

> Mục tiêu của em là giảm thao tác nhập tay khi ghi nhật ký ăn uống. Từ một bức ảnh, hệ thống xác định tên món, khẩu phần và phần thêm, sau đó sử dụng danh mục dinh dưỡng để tính calo và các chất đa lượng.

*Gợi ý: Chỉ lần lượt ba quyết định trên slide.*

## Slide 3 — Kiến trúc hệ thống (0:23–0:43 · 20 giây)

> NutriSync triển khai ba dịch vụ bằng Docker Compose. Next.js tiếp nhận ảnh và hiển thị giao diện xác nhận. FastAPI chuẩn hóa ảnh, điều phối nhận dạng và tính dinh dưỡng. PostgreSQL lưu phiên quét và bữa ăn đã xác nhận. Ba mô hình bên ngoài là TypeSafe Jev, GPT-6 Luna và Qwen3.8 Flash.

*Gợi ý: Đi từ Next.js sang FastAPI, PostgreSQL và các dịch vụ AI.*

## Slide 4 — Định tuyến Jev-first (0:43–1:10 · 27 giây)

> Jev lần đầu kiểm tra chất lượng ảnh và tên món. Nếu ảnh không phải đồ ăn hoặc điểm dùng được dưới 0,05, hệ thống yêu cầu chụp lại. Nếu món trong danh mục có điểm từ 0,70, Jev lần hai xác định khẩu phần và phần thêm. Khi điểm thấp, Jev trả món khác hoặc gặp lỗi, hệ thống gọi GPT-6 Luna. Qwen3.8 Flash xử lý khi Luna thất bại. Món ngoài danh mục chỉ hiển thị tên.

*Gợi ý: Chỉ rõ ba nhánh chụp lại, Jev lần hai và VLM. Dừng một nhịp ở ngưỡng 0,70.*

## Slide 5 — Bộ tính calo và macro (1:10–1:27 · 17 giây)

> Mô hình chỉ thực hiện nhận dạng. Calo được tính bằng năng lượng cơ sở nhân hệ số khẩu phần, rồi cộng năng lượng phần thêm. Ví dụ, cơm tấm sườn nướng thêm trứng ở mức vừa có 710 kilocalo, với dải ước lượng từ 625 đến 795 kilocalo.

*Gợi ý: Chỉ công thức và ô 710 kcal ở giữa.*

## Slide 6 — Xác nhận và nhật ký (1:27–1:41 · 14 giây)

> Người dùng có thể sửa món, khẩu phần và phần thêm, rồi xác nhận lưu vào nhật ký. Giao diện tính lại dinh dưỡng tức thời, backend tính lại trước khi lưu. Nếu các gợi ý Jev không phù hợp, người dùng có thể yêu cầu VLM nhận dạng lại.

*Gợi ý: Di chuyển theo bốn bước trên slide.*

## Slide 7 — Thiết kế benchmark (1:41–2:00 · 19 giây)

> Em xây dựng benchmark gồm 60 ảnh của 30 món. Mỗi món có một ảnh trong tập tinh chỉnh và một ảnh trong tập kiểm thử. Hai chế độ được đánh giá trên cùng 30 ảnh giữ riêng. Nhãn năng lượng được tính từ danh mục dinh dưỡng, vì vậy sai số phản ánh độ khớp tham chiếu của benchmark.

*Gợi ý: Chỉ hai tập 30 ảnh và ảnh minh họa góc chụp. Nhấn mạnh giới hạn của dữ liệu tham chiếu.*

## Slide 8 — Tinh chỉnh ngưỡng (2:00–2:13 · 13 giây)

> Trên tập tinh chỉnh, Jev đúng 20 món ở top-1 và 26 món ở top-3. Phép phát lại Jev-first tại ngưỡng 0,70 đạt 24 trên 30 ảnh đúng món. Em cố định ngưỡng này trước khi chạy tập kiểm thử.

*Gợi ý: Chỉ số 0,70 lớn ở bên phải.*

## Slide 9 — Độ chính xác món và định tuyến (2:13–2:33 · 20 giây)

> Trên tập kiểm thử, cả hai chế độ đều nhận đúng 23 trên 30 món, tương đương 76,67%. Hai chế độ cùng đúng 21 ảnh và mỗi bên đúng riêng hai ảnh. Jev-first giữ 18 ảnh tại Jev, chuyển 11 ảnh sang VLM và yêu cầu chụp lại một ảnh. Số ảnh cần VLM giảm 63,3%.

*Gợi ý: Chỉ hai ô 76,67%, sau đó chỉ thanh phân bố 18–11–1.*

## Slide 10 — Sai số khẩu phần (2:33–2:51 · 18 giây)

> Khẩu phần là một hạn chế lớn. Jev-first đúng 13 trên 30 ảnh, VLM-only đúng 12. Cả hai đều dự đoán ba ảnh nhỏ thành khẩu phần vừa, đồng thời nhầm 10 trong 14 ảnh lớn thành mức vừa. Vì vậy, người dùng cần kiểm tra và điều chỉnh khẩu phần trước khi lưu.

*Gợi ý: Chỉ hàng “Nhỏ”, sau đó hàng “Lớn” trong ma trận nhầm lẫn.*

## Slide 11 — Nhận dạng phần thêm (2:51–3:05 · 14 giây)

> Jev tìm đúng tám mã phần thêm, còn VLM-only tìm đúng hai. Tuy nhiên, Jev gán thừa 19 mã. Chẳng hạn, với cơm rang dưa bò, phần thêm bị nhận nhầm khiến kết quả tăng từ 650 lên 910 kilocalo.

*Gợi ý: Chỉ hàng TP, FP và ví dụ 650–910 kcal.*

## Slide 12 — Sai số năng lượng (3:05–3:24 · 19 giây)

> Trên 26 ảnh mà cả hai chế độ có ước lượng, MAPE của Jev-first là 18,78%, còn VLM-only là 18,91%. Chênh lệch rất nhỏ. Với Jev-first, món khô vượt ngưỡng 15%, trong khi món nước nằm dưới ngưỡng 25% trên các ảnh có ước lượng. Đây là sai số so với tham chiếu danh mục.

*Gợi ý: Chỉ hai chỉ số trong ô bên phải, rồi đối chiếu hai nhóm món.*

## Slide 13 — Độ trễ nhận dạng (3:24–3:42 · 18 giây)

> Ưu điểm rõ nhất là thời gian nhận dạng. Trung vị giảm từ 11,62 xuống 1,36 giây, tương đương 88,3%. P95 giảm còn 14,93 giây, vẫn vượt ngân sách đầu cuối 4,5 giây. Lượt thực nghiệm này đo tại tầng nhận dạng, chưa gồm thời gian tải ảnh và thao tác xác nhận.

*Gợi ý: Chỉ cặp thanh P50 trước, rồi P95 và dòng giới hạn.*

## Slide 14 — Chi phí AI (3:42–4:09 · 27 giây)

> Chi phí được tính từ số token và bảng giá đã lưu. Quy đổi trên một nghìn lượt, Jev-first khoảng 0,592 đô la Mỹ, dưới ngân sách 0,8 đô la. VLM-only ít nhất 0,880 đô la vì thiếu dữ liệu token của hai lượt gọi chính. Như vậy, Jev-first tiết kiệm ít nhất 32,7%. Đáng chú ý, 11 ảnh chuyển VLM chiếm khoảng hai phần ba tổng chi phí Jev-first.

*Gợi ý: Chỉ hai thanh chi phí, rồi bảng chi phí theo tuyến. Dùng đơn vị trên một nghìn lượt để người nghe dễ hình dung.*

## Slide 15 — Phân tích lỗi nhận dạng (4:09–4:27 · 18 giây)

> Một điểm đáng chú ý là Jev nhầm cơm tấm sườn bì chả thành cơm tấm sườn nướng ở điểm 0,84, và bánh canh cua thành phở gà ở điểm 0,70. Trong 11 ảnh chuyển VLM, số tên món đúng giảm từ chín xuống bảy. Như vậy, ngưỡng nhận dạng vẫn cần kiểm chứng thêm.

*Gợi ý: Chỉ hai trường hợp sai có điểm cao và kết quả 9 → 7.*

## Slide 16 — Tập chẩn đoán sáu ảnh (4:27–4:39 · 12 giây)

> Em cũng đánh giá sáu ảnh cân bằng theo góc chụp và khẩu phần. Cả hai cùng đúng bốn món, nhưng chỉ đúng hai và ba khẩu phần. Kết quả này được báo riêng vì trùng với tập kiểm thử và dùng thời hạn khác.

*Gợi ý: Chỉ hai hàng đúng món và đúng khẩu phần.*

## Slide 17 — Kết luận và tiêu chí PRD (4:39–5:00 · 21 giây)

> Tóm lại, Jev-first đạt cùng độ chính xác món với chi phí và trung vị độ trễ thấp hơn. Hệ thống đã vượt qua 212 ca kiểm thử ngoại tuyến. Tuy nhiên, độ chính xác món, MAPE món khô và P95 chưa đạt mục tiêu. Hướng tiếp theo là đo độ trễ đầu cuối trên điện thoại và đánh giá trên suất ăn đã cân. Em xin cảm ơn thầy cô đã lắng nghe.

*Gợi ý: Chỉ bảng tiêu chí, sau đó hướng sang hội đồng khi nói lời cảm ơn.*

## Mốc kiểm soát khi tập dượt

| Mốc | Slide cần kết thúc |
| --- | --- |
| 1:00 | Đang trình bày nhánh VLM ở slide 4 |
| 2:00 | Slide 7 — phương pháp thực nghiệm |
| 3:00 | Đang kết thúc slide 11 — phần thêm |
| 4:00 | Đang trình bày slide 14 — chi phí AI |
| 5:00 | Slide 17 — kết luận và cảm ơn |

Nếu tập dượt vượt năm phút, có thể rút câu cung cấp ví dụ ở slide 11 hoặc phần mô tả hai trường hợp cụ thể ở slide 15. Giữ đủ ba điểm kết luận về độ chính xác món, giảm độ trễ và giảm chi phí, cùng giới hạn của tham chiếu dinh dưỡng.
