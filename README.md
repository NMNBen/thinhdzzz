# SuyLuận — Hệ chuyên gia chăm sóc máy tính

Ứng dụng web chạy bằng **Python + Flask + SQLite**, với giao diện tiếng Việt, logic mệnh đề, suy diễn tiến, suy diễn lùi và giải thích kết quả thực tế.

Repo: [abhishek4418-blip/hcg](https://github.com/abhishek4418-blip/hcg).

Tài liệu tổng quan, điều kiện dừng và câu hỏi ôn tập: [TONG_QUAN_DU_AN.md](TONG_QUAN_DU_AN.md).

## Chạy ứng dụng

Cần **Python 3.11 trở lên**. Không cần Node.js để chạy ứng dụng.

```powershell
python -m pip install -r requirements.txt
python app.py
```

Mở **http://127.0.0.1:5000**.

Trên Windows, có thể mở `start.bat`: tệp sẽ tạo môi trường `.venv`, cài thư viện nếu còn thiếu và khởi động ứng dụng.

Nếu muốn dùng môi trường riêng bằng terminal:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

`app.py` dùng Waitress, mặc định chỉ lắng nghe trên `127.0.0.1`. Thay `PORT` nếu cổng 5000 đã được sử dụng. `SuyLuan.html` và `review.html` là lối mở giao diện; chúng cũng cần máy chủ Python để phân tích và lưu dữ liệu.

## Chức năng

- Trang tổng quan, tìm nhóm sự cố không dấu và cẩm nang có bộ lọc/phân trang.
- Quản lý thiết bị, hồ sơ cá nhân và bản kiểm tra đang nhập.
- Bốn bước kiểm tra: thiết bị → nhóm vấn đề/phương pháp → dữ kiện → xác nhận/phân tích.
- **Suy diễn tiến:** tính bao đóng dữ kiện qua các luật đang bật; hiển thị hướng kiểm tra và thứ tự các luật đã áp dụng.
- **Suy diễn lùi:** chọn mục tiêu; truy ngược tập luật, kiểm tra các nhánh thay thế, liệt kê dữ kiện còn thiếu và dựng cây chứng minh.
- Bổ sung dữ kiện từ kết quả chưa đủ thông tin và phân tích tiếp thành hồ sơ mới.
- Quản lý luật: thêm, sửa, bật/tắt, xóa; tìm mệnh đề theo mã hoặc nội dung; hỗ trợ điều kiện phủ định `¬P`.
- SQLite lưu thiết bị, luật, hồ sơ, hồ sơ cá nhân và bản nháp; dữ liệu còn sau khi khởi động lại.
- Hồ sơ giữ bản chụp cây giải thích và các luật đã dùng. Sửa/xóa luật không làm thay đổi kết quả lịch sử.
- Lịch sử: tìm kiếm, lọc nhóm, ẩn và khôi phục hồ sơ.
- Tải hồ sơ dạng văn bản, gồm dữ kiện, kết quả, các bước suy luận và cây giải thích JSON.
- Xuất/nhập bản sao JSON. Dữ liệu nhập được kiểm tra trước khi ghi; kết quả nhập không được coi là kết luận đáng tin và cần phân tích lại.

## Cơ sở tri thức

- **12 nhóm sự cố**: màn hình, nguồn, hiệu năng/nhiệt độ, mạng, pin/sạc, âm thanh, bàn phím/chuột, Bluetooth, lưu trữ, hệ điều hành, camera, máy in.
- **95 dữ kiện quan sát + 52 mệnh đề kết luận/hướng kiểm tra = 147 mệnh đề**.
- **68 luật Horn** (4 luật lõi R1–R4 + 64 luật hướng kiểm tra), 18 bài hướng dẫn và 12 câu hỏi thường gặp.

### Bộ khung cố định của mỗi nhóm

Cả 12 nhóm tuân theo cùng một khung, được kiểm tra bởi `npm run check` (`scripts/validate-catalog.mjs`) và `tests/test_catalog_frame.py`:

| Mã | Quy tắc |
|---|---|
| K1 | Dữ kiện có `title`, `description`, `group`, `devices`; luật có `name`, `kind` (`core`/`check-direction`), `seedKey`. |
| K2 | Mỗi nhóm có đúng 4 hướng kiểm tra `Q_<nhóm>1–4` (nhóm minh họa có thêm D, F, L, M). |
| K3 | 7–10 câu hỏi mỗi nhóm; mọi câu hỏi đều được ít nhất một luật của nhóm sử dụng. |
| K4 | Điều kiện của luật chỉ gồm câu hỏi hoặc kết luận của chính nhóm, nên luật nào cũng kích hoạt được từ bốn bước kiểm tra. |
| K5 | Mọi kết luận của nhóm suy ra được chỉ từ câu hỏi của nhóm, xét riêng laptop và desktop (kết luận có trường `devices`). |
| K6 | Không có luật thừa (bị luật khác cùng kết luận bao hàm). |
| K7 | Các cặp dấu hiệu trái nghĩa (`exclusions`) hợp lệ; cùng trả lời Có thì hệ thống cảnh báo, không chặn. |

Kịch bản test cố định chạy cho từng nhóm: toàn bộ **Có** → ra đủ kết luận của nhóm; toàn bộ **Không** → không suy ra gì; toàn bộ **Chưa rõ** → suy diễn lùi báo dữ kiện còn thiếu; mỗi luật kích hoạt được với dữ kiện tối thiểu và suy diễn tiến/lùi cho cùng kết quả.
- Các luật là tri thức hỗ trợ khoanh vùng/hướng kiểm tra, không khẳng định chắc chắn linh kiện đã hỏng.

Ví dụ:

```text
A: Máy có nguồn
B: Màn hình không hiển thị
C: Màn hình ngoài hiển thị bình thường
E: Hình ảnh thay đổi khi gập mở màn hình

R1: A ∧ B ∧ C → D
R2: D ∧ E → F
```

Nhập A, B, C, E = Có, suy diễn tiến áp dụng R1 rồi R2 để suy ra D, F. Chọn suy diễn lùi với mục tiêu F nhưng chưa biết E, hệ thống chỉ ra E còn thiếu. Bổ sung E = Có sẽ chứng minh được F.

**Có = true; Không = false; bỏ trống (chưa rõ) = null/không có dữ kiện.** Mỗi câu chỉ có hai nút Có/Không; bấm lại nút đang chọn để trở về chưa rõ. Điều kiện `¬A` chỉ thỏa khi A được xác nhận sai. Không tự đảo `A → B` thành `B → A`; không coi việc chưa chứng minh được B là chứng minh `¬B`.

Luật bị tắt không được sử dụng. Suy diễn tiến chỉ kích hoạt mỗi luật một lần; suy diễn lùi phát hiện chu kỳ và có giới hạn nhánh để tránh chạy vô hạn.

## Dữ liệu và không gian làm việc

Dữ liệu được tạo tự động tại `instance/suyluan.sqlite3`. Khóa ký phiên được tạo tại `instance/secret.key`, có thể thay bằng biến môi trường `SECRET_KEY`. Các tệp này và `.venv` không được đưa lên Git.

Mỗi trình duyệt có không gian riêng qua cookie phiên đã ký; API tách thiết bị, luật và hồ sơ theo không gian. Đổi trình duyệt hoặc xóa cookie không tự mở lại không gian cũ: dùng chức năng xuất/nhập JSON để chuyển dữ liệu. Đây chưa phải đăng nhập tài khoản hay đồng bộ nhiều thiết bị.

Để chuyển dữ liệu frontend cũ: mở bản cũ → Cài đặt → Xuất dữ liệu → mở ứng dụng Python → Cài đặt → Nhập dữ liệu. Nhập trùng mã không tạo thêm thiết bị/hồ sơ; chỉ thay tập luật khi bạn chọn rõ lựa chọn đó. Tệp JSON tối đa 8 MB.

Đây là ứng dụng chạy cục bộ phục vụ đồ án và sử dụng cá nhân. Nếu cung cấp dịch vụ công khai cần bổ sung tài khoản, phân quyền quản trị, HTTPS, sao lưu/vận hành và thẩm định tri thức theo yêu cầu triển khai thực tế.

## Cấu trúc

```text
app.py                       Điểm khởi động Python/Waitress
requirements.txt             Thư viện Python
requirements-lock.txt        Các phiên bản đã kiểm tra
suyluan/
  __init__.py                Flask API, kiểm tra dữ liệu, điều phối chẩn đoán
  database.py                SQLite, schema, đọc/ghi theo không gian
  inference.py               Suy diễn tiến/lùi, phủ định, chu kỳ, cây chứng minh
knowledge/
  catalog.json               Dữ liệu khởi tạo cho Python, không cần Node khi chạy
dist/
  index.html                 Khung HTML
  product.js                 Giao diện và các lời gọi API Flask
  product.css                Thiết kế và responsive
  data.js                    Nguồn mệnh đề và luật
  catalog.js                 Nhóm, hướng dẫn, FAQ và nguồn tham khảo
samples/
  ho-so-mau.json             5 hồ sơ mẫu; nạp bằng Cài đặt → Nạp 5 hồ sơ mẫu (xem samples/README.md)
scripts/
  export-knowledge.mjs        Xuất dữ liệu nguồn sang JSON cho Python
  validate-catalog.mjs       Kiểm tra toàn vẹn và đồng nhất dữ liệu
  build-review.mjs           Gộp lối mở HTML
tests/
  test_inference.py          Các tình huống logic và đối chiếu hai thuật toán
  test_api.py                Lưu trữ, API, phân tách phiên, nhập/xuất và validation
  test_catalog_frame.py      Bộ khung cố định K1–K7 và kịch bản test chung cho 12 nhóm
```

## API chính

| API | Chức năng |
|---|---|
| `GET /api/bootstrap` | Nạp dữ liệu, phiên và CSRF token |
| `POST /api/analyze` | Phân tích không lưu hồ sơ |
| `POST /api/sessions` | Phân tích và lưu hồ sơ |
| `PATCH /api/sessions/<id>` | Ẩn/khôi phục |
| `POST /api/devices`, `PUT/DELETE /api/devices/<id>` | Quản lý thiết bị |
| `POST /api/rules`, `PUT/PATCH/DELETE /api/rules/<id>` | Quản lý luật |
| `POST /api/rules/reset` | Khôi phục tập luật mặc định cho không gian hiện tại |
| `POST /api/samples` | Nạp và phân tích 5 hồ sơ mẫu trong `samples/ho-so-mau.json` |
| `PUT /api/profile`, `PUT /api/draft` | Lưu hồ sơ và bản nháp |
| `GET /api/export`, `POST /api/import` | Sao lưu và nhập JSON |

Các yêu cầu thay đổi dữ liệu cần cookie phiên và header `X-CSRF-Token` nhận từ bootstrap. Giao diện tự xử lý phần này.

## Kiểm tra và phát triển

```powershell
python -m unittest discover -s tests -v
```

Node.js chỉ cần khi chỉnh dữ liệu/giao diện và muốn tạo lại tệp sinh tự động:

```powershell
npm run export-knowledge
npm run check
npm run review
```

Sau khi sửa tri thức nguồn, xuất lại `knowledge/catalog.json` và khởi động lại Python. Luật mặc định chỉ khởi tạo cho không gian mới; tập luật của không gian đã sửa được giữ riêng trong SQLite.

Giao diện dùng Be Vietnam Pro từ Google Fonts khi có mạng, có Segoe UI/sans-serif dự phòng. Cẩm nang có liên kết nguồn hỗ trợ chính thức tại cuối từng bài.
