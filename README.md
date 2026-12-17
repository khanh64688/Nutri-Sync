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
cp .env.example .env   # điền DASHSCOPE_API_KEY và OPENAI_API_KEY
just setup             # = uv sync: tạo .venv từ uv.lock
just test              # chạy test offline (không gọi API)
just test-coverage     # kiểm tra độ phủ backend offline, tối thiểu 80%
just                   # xem toàn bộ lệnh
```

VLM gọi OpenAI GPT-6 Luna trước, với thời gian chờ 10 giây. Khi lượt đầu gặp lỗi hoặc hết thời gian chờ, hệ thống gọi Qwen3.8 Flash với thời gian chờ riêng 12 giây. `DASHSCOPE_BASE_URL` mặc định trỏ tới Singapore. Nếu khóa Model Studio thuộc vùng khác hoặc dùng địa chỉ riêng của workspace, hãy điền base URL ở mục OpenAI-Compatible trong Model Studio. [Tài liệu Alibaba Cloud](https://www.alibabacloud.com/help/en/model-studio/compatibility-of-openai-with-dashscope)

- `just test-live`: chạy test gọi API thật (**tính phí**).
- `just vlm-config`: xem model chính / dự phòng đang dùng.
- Thêm thư viện: `just add <tên>` (không dùng `pip install`).
- Hướng dẫn cho AI agent: [AGENTS.md](AGENTS.md).
- Mọi thay đổi: viết ADR trong [docs/adr/](docs/adr/) trước, rồi kế hoạch trong [docs/plan/](docs/plan/), sau đó mới triển khai.

## Chạy backend với PostgreSQL

```bash
docker compose up --build
```

Mở [Swagger UI](http://localhost:8000/docs). FastAPI và PostgreSQL chạy trong hai container riêng.
`docker compose down` dừng hệ thống và giữ dữ liệu trong volume. Khi chạy trực tiếp bằng
`just backend`, ứng dụng dùng SQLite theo mặc định. Xem [đặc tả lưu trữ](docs/specs/persistence.md)
để đổi cổng và cấu hình cơ sở dữ liệu.

## Tài liệu chi tiết
- **[Tài liệu Yêu cầu Sản phẩm (PRD)](docs/PRD_NutriSync_Phase1.md)**: Chi tiết bài toán, phạm vi, kiến trúc hệ thống và chỉ số nghiệm thu.
- **[Kiến trúc hệ thống](docs/architecture.md)**: Các thành phần, luồng quét Jev-first / VLM dự phòng, dữ liệu và cấu hình.
- **[Đặc tả thành phần (Specs)](docs/specs/)**: Hành vi, đầu vào/đầu ra và trạng thái của từng thành phần.
- **[Quyết định kiến trúc (ADR)](docs/adr/)** và **[kế hoạch triển khai](docs/plan/)**.
- **Danh sách công việc:** `TODO.md` ở thư mục gốc — file làm việc cục bộ, không đưa lên git.

