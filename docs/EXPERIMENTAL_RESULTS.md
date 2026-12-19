# NutriSync — Kết quả thực nghiệm Giai đoạn 1

**TASK-4.2 và TASK-4.3 · Benchmark 2.3.0 · 30 ảnh giữ riêng**

NutriSync so sánh hai chế độ nhận dạng trên cùng ảnh và cùng bộ tính dinh dưỡng. Jev-first kiểm tra ảnh, hỏi Jev trước và chuyển sang VLM khi cần; VLM-only gọi VLM cho mọi ảnh. Cả hai đạt 23/30 món đúng (76,67%). Jev-first giảm tỷ lệ dùng VLM xuống 36,67%, P50 nhận dạng xuống 1,36 giây và có chi phí đầy đủ 0,000592 USD/lượt. Khẩu phần và phần thêm vẫn là những nguồn sai số lớn. Kết quả dưới đây sử dụng dữ liệu đã lưu, được tính lại ngoại tuyến bằng bộ tính dinh dưỡng của ứng dụng.

## 1. Dữ liệu và giao thức

- Danh mục 30 món gồm 15 món khô, 12 món nước và 3 món ăn nhẹ. Benchmark có 60 ảnh, chia `tune` / `test` thành hai tập không trùng mã ảnh, mỗi tập một ảnh của mỗi món.
- Tập `test` gồm 15 ảnh góc 45°, 15 ảnh góc 90° và 3/13/14 nhãn khẩu phần nhỏ/vừa/lớn. Phiên bản 2.3.0 thay đổi năm nhãn khẩu phần trong toàn bộ benchmark so với 2.2.0.
- Lượt giữ riêng ngày 17/12/2026 dùng ngưỡng điểm món 0,70 và điểm ảnh 0,05. Jev báo phiên bản `jev-1.14.0`. GPT-6 Luna là VLM chính, Qwen3.8 Flash là nhà cung cấp dự phòng. Mỗi lần hỏi Jev hoặc VLM có thời hạn 20 giây. Hai chế độ chạy trên cùng dữ liệu ảnh đã chuẩn bị và luân phiên thứ tự theo ảnh.
- Độ chính xác món và khẩu phần dùng đủ 30 ảnh (bao gồm chụp lại, món ngoài danh mục và lỗi). Precision/recall phần thêm cộng TP, FP, FN trên các tập mã từng ảnh. Calo được tính từ mã món, khẩu phần và phần thêm đã nhận dạng. MAE/MAPE chỉ xét ảnh có ước lượng và luôn báo độ phủ. Nhóm món lấy theo nhãn tham chiếu. Sai số có dấu bằng ước lượng trừ tham chiếu.
- **Giới hạn tham chiếu:** toàn bộ calo và macro tham chiếu được tính bằng chính danh mục và nhãn khẩu phần/phần thêm của benchmark. Các sai số đo mức độ khớp nhãn nhận dạng. Độ chính xác năng lượng đối với bữa ăn thật cần khối lượng, công thức và lượng thực tế ăn được đo độc lập.

Nguồn: [nhãn benchmark](../evaluation/dataset/ground_truth.json), [tập chia](../evaluation/dataset/splits.json), [lượt giữ riêng](../evaluation/results_benchmark.json), [đặc tả](specs/evaluation.md).

## 2. Kết quả tinh chỉnh trước lượt giữ riêng

TASK-1.4 kiểm tra 10 ảnh đầu của `tune`: GPT-6 Luna phân tích được và đúng món ở cả 10 ảnh, P50/P95 lần lượt 6,115 / 7,888 giây, chi phí 0,000915 USD/lượt. Đây là kiểm tra đường gọi, cỡ mẫu chưa đủ để xác nhận mục tiêu lỗi JSON dưới 1%.

TASK-1.5 ghi nhận Jev thô đúng 20/30 top-1 và 26/30 top-3. Ngưỡng 0,70 cho mô phỏng Jev-first đúng 24/30 món, chuyển 16/30 sang VLM, đạt P95 9,04 giây. Cả 14 món được giữ ở Jev đều đúng. Ngưỡng ảnh 0,05 phát hiện cả sáu ảnh suy giảm (ba ảnh làm mờ, ba ảnh làm tối) và gắn cờ một ảnh gốc. Sau khi chấm lại theo nhãn 2.3.0, khẩu phần đúng 18/30 so với 14/30 của VLM-only. MAPE trên cùng 27 ảnh tương ứng 16,80% và 18,96%. Ngưỡng được chọn từ tập tinh chỉnh trước khi dùng tập `test`. Các số liệu trên là mô phỏng từ phản hồi đã lưu, với chế độ chụp lại được đánh giá riêng.

Nguồn: [TASK-1.4](../evaluation/results/vlm_standalone.json), [TASK-1.5](../evaluation/results/jev_vs_vlm.json), [ADR 0015](adr/0015-record-phase-one-evaluation-results.md).

## 3. So sánh cuối cùng trên 30 ảnh test

| Chỉ số | Jev-first | VLM-only |
| --- | ---: | ---: |
| Đúng món top-1 | 23/30 (76,67%) | 23/30 (76,67%) |
| Đúng khẩu phần | 13/30 (43,33%) | 12/30 (40,00%) |
| Đúng khẩu phần, cân bằng 6 ô góc × nhãn | 33,12% | 31,73% |
| Precision phần thêm | 8/27 (29,63%) | 2/5 (40,00%) |
| Recall phần thêm | 8/30 (26,67%) | 2/30 (6,67%) |
| TP / FP / FN phần thêm | 8 / 19 / 22 | 2 / 3 / 28 |
| Lượt có ước lượng calo | 28/30 (93,33%) | 27/30 (90,00%) |
| MAE (kcal), trên ảnh có ước lượng | 128,86 | 144,11 |
| MAPE, trên ảnh có ước lượng | 17,94% | 19,07% |
| Ảnh dùng VLM | 11/30 (36,67%) | 30/30 (100%) |
| Tỷ lệ chuyển từ Jev sang VLM | 36,67% | — |
| Sai món được Jev chấp nhận, trên 30 ảnh | 2/30 (6,67%) | — |
| Sai món trong số được Jev chấp nhận | 2/18 (11,11%) | — |
| Chụp lại / ngoài danh mục / không có phản hồi do lỗi | 1 / 1 / 0 | 0 / 3 / 0 |
| P50 / P95 nhận dạng (giây) | 1,36 / 14,93 | 11,62 / 24,44 |
| Lượt dùng nhà cung cấp VLM dự phòng | 0 | 2 |
| Lượt có dữ liệu chi phí đầy đủ | 30/30 | 28/30 |
| Chi phí AI trung bình (USD/lượt) | 0,000592415 | Chưa đủ dữ liệu |
| Chi phí đã ghi nhận chia 30 lượt (USD/lượt) | 0,000592415 | ≥ 0,000879958 |

![So sánh các chỉ số nhận dạng](../evaluation/charts/01_recognition.png)

### 3.1 Nhận dạng món

Hai chế độ cùng đúng 21 ảnh, cùng sai 5 ảnh, Jev-first đúng riêng 2 ảnh và VLM-only đúng riêng 2 ảnh. Cả hai thiếu một ảnh đúng để đạt 24/30 (80%). Khoảng Wilson 95% minh họa của 23/30 là khoảng 59,1–88,2%; tập nhỏ hạn chế suy rộng. Kết quả cùng số món đúng và giảm số ảnh dùng VLM 19/30 phù hợp với H1 trên lần chạy này.

Theo nhóm tham chiếu, Jev-first đúng 11/15 món khô, 9/12 món nước và 3/3 món ăn nhẹ. VLM-only tương ứng 12/15, 8/12 và 3/3. Nhóm ba ảnh ăn nhẹ quá nhỏ để suy luận về mọi món ăn nhẹ.

### 3.2 Khẩu phần

| Khẩu phần tham chiếu | Jev-first đúng | Precision / recall | VLM-only đúng | Precision / recall |
| --- | ---: | ---: | ---: | ---: |
| Nhỏ (3) | 0/3 | 0,00% / 0,00% | 0/3 | Không xác định / 0,00% |
| Vừa (13) | 11/13 | 45,83% / 84,62% | 10/13 | 43,48% / 76,92% |
| Lớn (14) | 2/14 | 100,00% / 14,29% | 2/14 | 50,00% / 14,29% |

![Ma trận nhầm lẫn khẩu phần](../evaluation/charts/02_portion_confusion.png)

Hai chế độ tập trung dự đoán khẩu phần vừa (24/30 và 23/30). Mỗi chế độ gọi cả ba ảnh nhỏ là vừa và gọi 10/14 ảnh lớn là vừa. VLM-only không dự đoán nhãn nhỏ lần nào, nên precision nhãn nhỏ không xác định. Precision 100% cho nhãn lớn ở Jev-first đến từ đúng hai dự đoán lớn và recall chỉ 2/14. Việc dùng nhãn vừa mặc định cho mọi ảnh cũng đúng 13/30, bằng độ chính xác thô của Jev-first.

Quy tắc chỉ nhìn góc chụp (45° → vừa, 90° → lớn) đúng 25/30 nhưng chỉ đạt 33,33% khi mỗi ô góc × nhãn có cùng trọng số. Jev-first và VLM-only đạt 33,12% và 31,73% cân bằng, với ba ô chỉ có một ảnh. Không dùng quy tắc góc chụp làm ước lượng khẩu phần thực tế. H3 cần dữ liệu ghép cặp hai góc của cùng suất ăn đã cân.

### 3.3 Phần thêm

Jev-first trả 27 mã phần thêm, đúng 8. VLM-only trả 5 mã, đúng 2. Jev-first tìm được nhiều mã tham chiếu hơn nhưng cũng sinh nhiều mã thừa hơn. Cả hai bỏ sót phần lớn 30 mã tham chiếu, vì vậy giao diện cho phép xác nhận và bật/tắt phần thêm là một phần thiết yếu của luồng sử dụng. Precision/recall đo sự khớp mã và bị ảnh hưởng khi tên món sai hoặc thành phần cơ sở bị gán thành phần thêm.

## 4. Sai số năng lượng và độ phủ

| Nhóm tham chiếu | Jev-first có ước lượng | MAE (kcal) | MAPE | VLM-only có ước lượng | MAE (kcal) | MAPE |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Món khô (15) | 14/15 | 141,43 | 18,25% | 14/15 | 158,14 | 19,85% |
| Món nước (12) | 11/12 | 112,09 | 15,72% | 10/12 | 149,20 | 20,15% |
| Món ăn nhẹ (3) | 3/3 | 131,67 | 24,68% | 3/3 | 61,67 | 11,80% |
| Toàn tập (30) | 28/30 | 128,86 | 17,94% | 27/30 | 144,11 | 19,07% |

![Sai số năng lượng theo nhóm món](../evaluation/charts/03_calorie_by_type.png)

Cả hai vượt ngưỡng MAPE 15% của món khô. Món nước nằm dưới ngưỡng 25% trên các ảnh có ước lượng, song Jev-first thiếu một ảnh và VLM-only thiếu hai ảnh. Nhóm ăn nhẹ ưu thế nghiêng về VLM-only trên ba ảnh. Để so sánh công bằng trên cùng 26 ảnh mà cả hai có ước lượng, Jev-first đạt MAE 134,73 kcal, MAPE 18,78%; VLM-only đạt 142,50 kcal, 18,91%. Chênh lệch MAPE chỉ 0,13 điểm phần trăm, cùng hướng với H2 nhưng thiếu bằng chứng về ưu thế ổn định.

Jev-first ước lượng thấp hơn tham chiếu ở 18 ảnh, cao hơn ở 9 và bằng ở 1. VLM-only tương ứng 21, 4 và 2. Sai số có dấu trung bình là −59,86 kcal (−6,05%) và −109,89 kcal (−13,24%). Trên 26 ảnh dùng chung, sai số có dấu tương ứng −61,58 kcal và −106,96 kcal. Khuynh hướng ước lượng thấp phù hợp với việc hai chế độ thường chọn khẩu phần vừa cho ảnh lớn hoặc bỏ sót phần thêm.

## 5. Độ trễ, định tuyến và chi phí

![Hiệu năng, định tuyến và chi phí](../evaluation/charts/04_latency_routing_cost.png)

Jev-first giữ 18/30 dự đoán tại Jev, chuyển 11/30 do điểm thấp và yêu cầu chụp lại ở một ảnh. Không có lượt chuyển do lỗi Jev hay lựa chọn `other` trong lần chạy đầy đủ. Trung vị giảm từ 11,62 xuống 1,36 giây (khoảng 88,3%). P95 giảm từ 24,44 xuống 14,93 giây (khoảng 38,9%). Nhánh VLM vẫn tạo đuôi trễ dài. Hệ thống chưa đạt mục tiêu P95 đầu cuối 4,5 giây ngay ở tầng nhận dạng.

| Công đoạn | Jev-first: số lượt | P50 / P95 (ms) | VLM-only: số lượt | P50 / P95 (ms) |
| --- | ---: | ---: | ---: | ---: |
| Jev hỏi ảnh và món | 30 | 624,45 / 1.357,88 | — | — |
| Jev hỏi khẩu phần/phần thêm | 18 | 511,15 / 616,27 | — | — |
| VLM engine | 11 | 11.909,80 / 15.826,30 | 30 | 11.615,40 / 24.443,27 |

Chuẩn bị ảnh phát sinh riêng, P50/P95 là 0,00/25,93 ms trong môi trường thực nghiệm. Các phân vị công đoạn không được cộng để lấy phân vị toàn tuyến. Tải ảnh, HTTP, ghi DB, hiển thị và thao tác người dùng chưa được đo trong lượt này. Hai lần VLM-only chuyển sang Qwen3.8 Flash (`SMP-002`, `SMP-019`), được tính trong độ trễ của engine.

Chi phí được tính bằng lượng token đã ghi nhân với bảng giá của chính lượt chạy. Jev-first có đủ giá ở 30/30 ảnh, tổng 0,017772464 USD, thấp hơn trần 0,0008 USD/lượt khoảng 26%. VLM-only ghi nhận ít nhất 0,026398730 USD; hai lượt dự phòng thiếu lượng sử dụng của nhà cung cấp chính. Chia chi phí đã biết cho 30 cho cận dưới 0,000879958 USD/lượt, cao hơn trần khoảng 10%. Trung bình đầy đủ VLM-only vẫn chưa xác định. So sánh với cận dưới cho thấy chi phí toàn lượt của Jev-first thấp hơn ít nhất khoảng 32,7% so với VLM-only theo bảng giá đã lưu.

## 6. Phân tích lỗi theo ảnh

![Phân bố sai số và nhóm lỗi](../evaluation/charts/05_error_distribution.png)

| Nhóm lỗi đầu tiên (mỗi ảnh một nhóm) | Jev-first | VLM-only |
| --- | ---: | ---: |
| Không có phản hồi do lỗi | 0 | 0 |
| Chụp lại | 1 | 0 |
| Ngoài danh mục | 1 | 3 |
| Sai món có trong danh mục | 5 | 4 |
| Chỉ sai khẩu phần | 3 | 6 |
| Chỉ sai phần thêm | 9 | 9 |
| Sai cả khẩu phần và phần thêm | 10 | 6 |
| Khớp món, khẩu phần, phần thêm | 1 | 2 |

Khi đã nhận đúng món, hai trường chi tiết vẫn thường sai. Các mẫu cụ thể sau lấy từ [kết quả theo ảnh](../evaluation/charts/metrics.json).

| Mẫu | Quan sát trong lần chạy | Hệ quả |
| --- | --- | --- |
| **SMP-003** — cơm tấm sườn bì chả | Jev chọn cơm tấm sườn nướng, điểm 0,84. Nhãn đúng xuất hiện ở phương án thay thế đầu tiên (0,12). | Chấp nhận sai ngay ở Jev. 770 kcal so với 870 kcal tham chiếu. |
| **SMP-047** — bánh canh cua | Jev chọn phở gà tại đúng ngưỡng 0,70. Bánh canh cua có trong danh sách gợi ý thứ ba (0,02). VLM-only trả hủ tiếu gà viên cà rốt ngoài danh mục. | Jev-first trả 575 kcal so với 560 kcal, dù tên món sai. VLM-only không có calo. |
| **SMP-011**, **SMP-034** | Jev gọi đúng bún thịt nướng (0,49), phở bò chín (0,43) rồi chuyển do điểm thấp. VLM đổi sang bún đậu mắm tôm và phở gà. | Chuyển tuyến làm mất hai tên đúng. Trên 11 lượt chuyển, tên Jev ban đầu đúng 9, VLM cuối đúng 7, không có trường hợp sửa đúng từ một tên Jev sai trong mẫu này. |
| **SMP-014** — bún chả | Jev cho điểm ảnh dùng được 0,02 và cờ nhiều món. VLM-only nhận đúng tên. | Jev-first yêu cầu chụp lại và kết thúc trước VLM. |
| **SMP-007** — cơm rang dưa bò | Jev chọn đúng món, đúng khẩu phần vừa nhưng gán thêm thịt bò và cơm rang, trong khi tham chiếu không có phần thêm. | 910 kcal thay vì 650 kcal, +40%. Kiểm tra thành phần cơ sở để tránh cộng trùng. |
| **SMP-038** — bún bò Huế | Cả hai đúng tên, chọn cỡ vừa thay vì lớn và thiếu phần thêm tham chiếu. Jev còn gán thêm chả bò, huyết. | 890 / 770 kcal so với 1.041 kcal. Nhìn mặt tô khó biết định lượng và phần thêm. |
| **SMP-034** — phở bò chín | Cả hai kết thúc ở phở gà, cỡ vừa, thiếu trứng và bò viên. | 480 kcal so với 857 kcal, sai khoảng −44,0%. |
| **SMP-019** — hủ tiếu khô | Cả hai đúng tên nhưng chọn vừa thay vì nhỏ, không phần thêm. | 580 kcal so với 464 kcal, +25%. |
| **SMP-050** — bánh canh giò heo | Hai tuyến cùng trả bánh canh tôm chả cá ngoài danh mục. | Không hiển thị calo tự động, tên dùng cho mở rộng danh mục và phân tích nhầm lẫn. |

**Calo ẩn và món nước.** Ảnh có thể cho thấy định danh thực phẩm nhưng không xác định được lượng dầu đã dùng, đường trong nước sốt, thành phần nằm dưới mặt nước hoặc phần nước dùng đã uống. Sai số theo catalogue không đo được ảnh hưởng của những yếu tố đó. Cần cân phần ăn được, ghi công thức và lượng nước dùng, thu nhiều suất thực tế của cùng một món, đánh giá trước và sau xác nhận trên điện thoại. Hai ca có điểm Jev cao nhưng tên sai cho thấy điểm mô hình không phải xác suất đã được hiệu chỉnh theo tập này. Nên kiểm chứng trên dữ liệu phát triển mới trước khi thay ngưỡng đã cố định.

## 7. Tập chẩn đoán cân bằng sáu ảnh

Tập này lấy đúng một ảnh trên mỗi ô góc × khẩu phần từ `test`, gồm SMP-019, 003, 018, 030, 039 và 002. Lượt chạy đặt riêng timeout Jev 2 giây, Luna 10 giây, Flash 12 giây. Các ảnh trùng với tập 30 nên báo cáo độc lập.

| Chỉ số | Jev-first | VLM-only |
| --- | ---: | ---: |
| Đúng món | 4/6 | 4/6 |
| Đúng khẩu phần (đồng thời là điểm cân bằng) | 2/6 (33,33%) | 3/6 (50,00%) |
| Precision / recall phần thêm | 0% / 0% | 0% / 0% |
| Có ước lượng | 6/6 | 5/6 |
| MAE / MAPE trên ảnh có ước lượng | 123,50 kcal / 16,91% | 94,40 kcal / 14,86% |
| MAPE trên 5 ảnh dùng chung | 14,61% | 14,86% |
| Ảnh dùng VLM | 4/6 | 6/6 |
| P50 / P95 nhận dạng (giây) | 6,96 / 10,04 | 6,19 / 6,96 |
| Chi phí trung bình (USD/lượt, đủ 6/6) | 0,000755337 | 0,000826583 |

Cả hai sai hai ảnh khẩu phần nhỏ. Một ảnh làm thay đổi chỉ số 16,67 điểm phần trăm. Với 4/6 ảnh phải chuyển tuyến, Jev-first có P50 cao hơn VLM-only trong lượt này. Cỡ mẫu nhỏ và khác thời hạn nên kết quả dùng để chẩn đoán khẩu phần, không suy rộng thành xếp hạng chung của hai chế độ.

Nguồn: [kết quả sáu ảnh](../evaluation/results_benchmark_balanced.json).

## 8. Đối chiếu chỉ tiêu và kết luận

| Chỉ tiêu PRD | Kết quả Jev-first trên tập test | Đánh giá |
| --- | --- | --- |
| Top-1 ≥ 80% | 76,67% (23/30) | Chưa đạt |
| MAPE món khô ≤ 15% | 18,25% (14/15 có ước lượng) | Chưa đạt theo tham chiếu catalogue |
| MAPE món nước ≤ 25% | 15,72% (11/12 có ước lượng) | Đạt theo tham chiếu và độ phủ ghi nhận |
| P50 đầu cuối ≤ 2,5 s; P95 ≤ 4,5 s | Nhận dạng 1,36 s / 14,93 s | P50 đầu cuối chưa đo; P95 nhận dạng đã vượt trần |
| Chi phí AI ≤ 0,0008 USD/lượt | 0,000592415 USD/lượt (30/30) | Đạt trong lượt đo |
| Lỗi parse JSON < 1% | 0 lượt thất bại nhận dạng, có telemetry tổng hợp | Chưa xác định tỷ lệ lỗi JSON từng nhà cung cấp |

Luồng tích hợp từ quét ảnh đến xác nhận, lưu và nhật ký đã được kiểm thử ngoại tuyến trong TASK-2.1–3.4. 1.056 tổ hợp tính dinh dưỡng trên 30 món khớp kết quả giữa trình duyệt và backend. Sau Giai đoạn 4, `just test` và `just test-coverage` đạt 212 ca ngoại tuyến, với 92,01% độ phủ kết hợp dòng mã và nhánh trong phạm vi backend cấu hình. Trong lần chạy giữ riêng, Jev-first giảm chi phí và độ trễ nhận dạng ở phần lớn ảnh với cùng số món đúng, đồng thời giữ độ phủ calo cao hơn một ảnh. MAPE ghép cặp có chênh lệch nhỏ. Khẩu phần, phần thêm và đuôi độ trễ là các ưu tiên kiểm chứng tiếp theo. Công việc Giai đoạn 4 về benchmark, chỉ số và báo cáo đã hoàn thành. Việc đánh giá trên bữa ăn đã cân, trên điện thoại thực và đo tỷ lệ lỗi nhà cung cấp cần dữ liệu thực nghiệm bổ sung.

## 9. Tái lập và hướng dẫn sử dụng

```bash
just setup
just report-charts
just test
```

Lệnh `just report-charts` đọc hai tệp kết quả đã lưu, kiểm tra tập chia và nhãn theo benchmark hiện tại, tính lại toàn bộ chỉ số và xuất [metrics.json](../evaluation/charts/metrics.json) cùng năm biểu đồ PNG trong [evaluation/charts](../evaluation/charts/). Các biểu đồ PDF vector trong `docs/report/assets/charts/` được dùng cho [báo cáo học phần](report/main.pdf). Lệnh không gọi mô hình. Dùng [hướng dẫn khởi chạy và sử dụng ứng dụng](../README.md) để quét ảnh, xác nhận khẩu phần/phần thêm và xem nhật ký. Các lệnh thử mô hình thật có phát sinh chi phí API.
