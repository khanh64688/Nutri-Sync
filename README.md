# NutriSync - Food Vision Nutrition Parser (Giai đoạn 1)

Dự án nghiên cứu và xây dựng pipeline trích xuất thông tin dinh dưỡng món ăn Việt Nam từ hình ảnh sử dụng mô hình thị giác ngôn ngữ (VLM).

---

## Cấu trúc thư mục dự án

```text
Nutri_Sync/
├── docs/                                # Tài liệu dự án & nghiên cứu
│   ├── PRD_NutriSync_Phase1.md          # Tài liệu yêu cầu sản phẩm (PRD) chi tiết
│   ├── architecture.md                  # Tổng quan kiến trúc hệ thống
│   ├── specs/                           # Đặc tả từng thành phần (spec)
│   ├── adr/                             # Quyết định kiến trúc (ADR)
│   └── plan/                            # Kế hoạch triển khai cho từng ADR
│
├── backend/                             # Dịch vụ Backend (FastAPI)
│   ├── app/
│   │   ├── api/                         # Endpoints (Route nhận diện /api/v1/meals/scan)
│   │   ├── core/                        # Cấu hình hệ thống (Settings, Security)
│   │   ├── models/                      # Pydantic Schemas & Database Models
│   │   ├── services/                    # Logic tiền xử lý ảnh, VLM Engine, Nutrition Resolver
│   │   └── data/                        # CSDL Dinh dưỡng chuẩn hóa (nutrition_ref.json)
│   └── tests/                           # Unit tests & Integration tests
│
├── frontend/                            # Giao diện Web di động (Mobile-First Web App)
│   └── src/
│       ├── app/                         # Các trang và bố cục dùng chung (Next.js)
│       ├── components/                  # Giao diện Camera, Slider, Confirmation UI
│       ├── services/                    # Xử lý nén ảnh client-side & gọi API
│       └── types/                       # TypeScript interfaces
│
└── evaluation/                          # Bộ đo lường & Đánh giá thực nghiệm
    ├── dataset/                         # Ảnh thử nghiệm + Ground Truth metadata
    └── scripts/                         # Script đo Latency, Accuracy, Sai số calo (MAE/MAPE)
```

## Cài đặt & chạy (uv + just)

Yêu cầu: [uv](https://docs.astral.sh/uv/) (quản lý Python 3.12, thư viện và `.venv`) và [just](https://just.systems/) (chạy lệnh tắt trong `justfile`).

```bash
cp .env.example .env   # điền TYPESAFE_API_KEY, OPENAI_API_KEY và DASHSCOPE_API_KEY
just setup             # = uv sync: tạo .venv từ uv.lock
just test              # chạy test offline (không gọi API)
just test-coverage     # kiểm tra độ phủ backend offline, tối thiểu 80%
just                   # xem toàn bộ lệnh
```

Mặc định Jev chạy trước với ngưỡng nhận dạng 0,70 và ngưỡng ảnh 0,05. VLM gọi OpenAI GPT-6 Luna trước, với thời gian chờ 20 giây. Khi lượt đầu gặp lỗi hoặc hết thời gian chờ, hệ thống gọi Qwen3.8 Flash với thời gian chờ riêng 20 giây. `DASHSCOPE_BASE_URL` mặc định trỏ tới Singapore. Nếu khóa Model Studio thuộc vùng khác hoặc dùng địa chỉ riêng của workspace, hãy điền base URL ở mục OpenAI-Compatible trong Model Studio. [Tài liệu Alibaba Cloud](https://www.alibabacloud.com/help/en/model-studio/compatibility-of-openai-with-dashscope)

- `just test-live`: chạy test gọi API thật (**tính phí**).
- `just vlm-config`: xem model chính / dự phòng đang dùng.
- Thêm thư viện: `just add <tên>` (không dùng `pip install`).
- Hướng dẫn cho AI agent: [AGENTS.md](AGENTS.md).
- Mọi thay đổi: viết ADR trong [docs/adr/](docs/adr/) trước, rồi kế hoạch trong [docs/plan/](docs/plan/), sau đó mới triển khai.

## Chạy toàn bộ ứng dụng với Docker Compose

```bash
just docker-up --build
```

Mở [NutriSync](http://localhost:3000) và [Swagger UI](http://localhost:8000/docs).
Next.js, FastAPI và PostgreSQL chạy trong ba container riêng. Giao diện gửi yêu cầu đến
`/api/v1/` cùng nguồn, Next.js chuyển tiếp đến backend qua mạng nội bộ Docker.
Đổi cổng giao diện bằng `FRONTEND_PORT` trong `.env` (mặc định 3000). Để thử giao diện
trên điện thoại cùng mạng LAN, đặt `FRONTEND_BIND_HOST=0.0.0.0` rồi truy cập địa chỉ IP
của máy chạy Docker và cổng giao diện. Mặc định giao diện chỉ mở trên loopback.

Cấu hình PostgreSQL trong `.env` bằng `POSTGRES_USER`, `POSTGRES_PASSWORD`, `POSTGRES_DB` và
`POSTGRES_PORT`. Có thể kết nối từ máy tính qua `127.0.0.1` với cổng `POSTGRES_PORT` (mặc định
5432), database và tài khoản mặc định là `nutrisync`. Các biến khởi tạo chỉ tạo tài khoản và
database khi volume còn trống. Nếu đã có dữ liệu, cần cập nhật tài khoản và database trong
PostgreSQL khi đổi các giá trị này.
`just docker-up --build` dựng cả hai image ứng dụng. `just docker-build` dựng image backend,
`just docker-rebuild` dựng lại image backend từ đầu và
`just docker-pull-db` tải image PostgreSQL. `just docker-down` dừng hệ thống và giữ dữ liệu trong
volume. Khi chạy trực tiếp bằng
`just backend`, ứng dụng dùng SQLite theo mặc định. Xem [đặc tả lưu trữ](docs/specs/persistence.md)
để đổi cổng và cấu hình cơ sở dữ liệu.

## Chạy frontend trên máy cục bộ

Yêu cầu Node.js 20.9+ và npm. Cài thư viện và chạy từ thư mục gốc:

```bash
npm --prefix frontend ci
just frontend
```

Mở [NutriSync](http://localhost:3000). Dùng `just frontend 3001` để đổi cổng và Ctrl+C để dừng.
Chạy `just backend` hoặc `just docker-up backend` trong một cửa sổ khác để dùng API.
Nếu đang chạy đầy đủ Docker Compose, dừng container frontend bằng `docker compose stop frontend`
trước khi chạy `just frontend` trên cùng cổng.
Proxy chuyển tiếp đến `http://127.0.0.1:8000` theo mặc định. Nếu backend chạy trên địa chỉ
khác, tạo `frontend/.env.local` theo mẫu `frontend/.env.example` rồi đặt `BACKEND_ORIGIN`
và khởi động lại frontend. Cấu hình thời gian chờ proxy bằng `BACKEND_PROXY_TIMEOUT_MS`
(mặc định 120.000 ms). Khi thay đổi cấu hình proxy của Compose, chạy lại `just docker-up --build`.
Trang quét món ăn đã hỗ trợ **Chụp ảnh** từ camera sau trên điện thoại hoặc **Chọn ảnh**
từ thiết bị. Xem trước ảnh, sau đó bấm **Quét món ăn** để gửi ảnh đã nén đến backend và
xem kết quả nhận diện cùng dải calo, đạm, tinh bột và chất béo. Ảnh HEIC/HEIF sẽ được
máy chủ xử lý nếu trình duyệt không đọc được định dạng này. Mỗi lượt quét thực tế có thể
phát sinh chi phí API nhận diện.

Sau khi nhận diện, bấm **Sai món** để chọn một món gợi ý hoặc yêu cầu nhận diện lại. Chọn
khẩu phần **Nhỏ**, **Vừa**, **Lớn** và topping thêm để cập nhật dải calo và các chất dinh
dưỡng ngay trên giao diện. Bấm **Xác nhận & Lưu** để lưu bữa ăn vào cơ sở dữ liệu. Món chưa
hỗ trợ tính calo có thể lưu với lượng calo do người dùng tự nhập.

Nếu hệ thống yêu cầu chụp lại, chọn **Chụp lại** để chọn ảnh khác hoặc **Dùng ảnh này** để
gửi một lượt quét mới. Nên chụp một món chính, đủ sáng và nhìn rõ thành phần. Kiểm tra phần ăn
kèm thực tế và điều chỉnh dự đoán trước khi lưu. Nếu không có gợi ý đúng, chọn **Không phải các
món này** để yêu cầu VLM nhận diện lại. Khi một yêu cầu gặp lỗi tạm thời, có thể thử lại từ
màn hình hiện tại. Món ngoài danh mục hiển thị tên và thông báo chưa hỗ trợ tính calo.

Mở **Nhật ký** hoặc bấm **Xem nhật ký bữa ăn** sau khi lưu để xem tổng calo, tiến độ so với
mục tiêu ngày, tổng đạm, tinh bột, chất béo và các bữa ăn đã lưu. Chọn ngày khác để xem lịch
sử theo múi giờ của thiết bị. Mục tiêu khởi tạo là 2.000 kcal và có thể chỉnh sửa, lưu trên
trình duyệt. Các bữa ăn chưa có đủ macro vẫn được tính calo và hiển thị trạng thái thiếu dữ liệu.

Các lệnh chạy trong `frontend/`:

- `npm run typecheck`: kiểm tra kiểu TypeScript.
- `npm run test:proxy`: kiểm tra proxy API với máy chủ giả lập cục bộ, không gọi AI.
- `npm run test:scan`: kiểm tra chụp/chọn ảnh, nén ảnh, quét, chỉnh sửa và lưu bữa ăn với API giả lập, không gọi AI.
  Cài trình duyệt kiểm thử bằng `npx playwright install chromium webkit`. Thêm `-- --webkit`
  vào lệnh kiểm thử để dùng WebKit.
- `npm run test:review`: so sánh phép tính dinh dưỡng trên giao diện với bộ tính của backend cho
  mọi tổ hợp khẩu phần và topping. Cần cài môi trường Python bằng `just setup`.
- `npm run test:journal`: kiểm tra nhật ký, mục tiêu calo, điều hướng ngày và cập nhật sau khi
  lưu với API giả lập. Thêm `-- --webkit` để chạy bằng WebKit.
- `npm run build`: dựng bản production; `npm run start`: chạy bản production.
- `npm run generate:types`: cập nhật kiểu dữ liệu từ OpenAPI của FastAPI sau khi đã
  cài môi trường Python bằng `just setup` tại thư mục gốc. Lệnh không gọi AI.
- `npm run generate:types -- --check`: kiểm tra kiểu API đã sinh có khớp OpenAPI hiện tại.

## Tài liệu chi tiết
- **[Kết quả thực nghiệm Giai đoạn 4](docs/EXPERIMENTAL_RESULTS.md)**: So sánh cuối cùng trên 30 ảnh giữ riêng, phân tích tập chẩn đoán sáu ảnh, bảng chỉ tiêu và lỗi theo mẫu.
- **[Báo cáo học phần (PDF)](docs/report/main.pdf)** và [sơ đồ luồng](docs/report/flow-diagram-document.pdf).
- **[Tài liệu Yêu cầu Sản phẩm (PRD)](docs/PRD_NutriSync_Phase1.md)**: Chi tiết bài toán, phạm vi, kiến trúc hệ thống và chỉ số nghiệm thu.
- **[Kiến trúc hệ thống](docs/architecture.md)**: Các thành phần, luồng quét Jev-first / VLM dự phòng, dữ liệu và cấu hình.
- **[Đặc tả thành phần (Specs)](docs/specs/)**: Hành vi, đầu vào/đầu ra và trạng thái của từng thành phần.
- **[Quyết định kiến trúc (ADR)](docs/adr/)** và **[kế hoạch triển khai](docs/plan/)**.
- **Danh sách công việc:** `TODO.md` ở thư mục gốc — file làm việc cục bộ, không đưa lên git.

## Tái lập kết quả và biểu đồ

```bash
just setup
just report-charts       # ngoại tuyến, dùng kết quả đã lưu
just test
```

Chỉ số Jev-first trên 30 ảnh giữ riêng đạt 76,67% đúng món, P50/P95 nhận dạng 1,36/14,93 giây, dùng VLM ở 11/30 ảnh và chi phí 0,000592 USD/lượt. VLM-only cùng đúng 23/30 ảnh, với P50/P95 11,62/24,44 giây. Báo cáo ghi độ phủ calo, sai số theo loại món và lượng sử dụng bị thiếu. Kết quả được tạo tại [evaluation/charts/](evaluation/charts/) và [metrics.json](evaluation/charts/metrics.json). Các chỉ số calo dùng tham chiếu từ danh mục. Phép đo trên suất ăn thật và độ trễ đầu cuối trên điện thoại cần kiểm chứng bổ sung.

Để biên dịch PDF sau khi sinh biểu đồ, xem [hướng dẫn LaTeX](docs/report/README.md). Chỉ chạy `just eval-benchmark` khi cần một lượt gọi mô hình mới và đã xác nhận chi phí.

