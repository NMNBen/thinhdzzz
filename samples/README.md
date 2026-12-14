# Hồ sơ mẫu

`ho-so-mau.json` gồm 3 thiết bị và 5 hồ sơ kiểm tra đã trả lời đủ các câu hỏi, dùng để demo và kiểm thử.

**Cách nạp nhanh (khuyên dùng):** chạy `python app.py` → **Cài đặt** → **Nạp 5 hồ sơ mẫu (đã phân tích)**. Cả 5 hồ sơ được phân tích ngay bằng tập luật hiện tại và hiện trong **Lịch sử kiểm tra**. Bấm lại lần nữa cũng không tạo bản trùng.

**Cách nạp thủ công:** **Cài đặt** → **Nhập dữ liệu từ bản sao** → chọn `samples/ho-so-mau.json`, không cần chọn thay tập luật. Hồ sơ nhập theo cách này chưa có kết quả, vì ứng dụng không tin kết luận đi kèm file nhập. Mở một hồ sơ → **Kiểm tra lại thiết bị**: các câu trả lời được điền sẵn, đi tới bước 4 và bấm **Phân tích & lưu hồ sơ**.

| Hồ sơ | Thiết bị | Nhóm | Cách suy diễn | Trả lời "Có" (các câu còn lại là "Không") | Kết quả đúng | Luật áp dụng |
|---|---|---|---|---|---|---|
| mau-hs-01 | Laptop văn phòng | Màn hình | Tiến | A, B, C, E | D, F | R1 → R2 |
| mau-hs-02 | PC phòng lab (desktop) | Wi-Fi | Tiến | J, K, NW4 | M, Q_NW4 | R4, R23 |
| mau-hs-03 | Laptop văn phòng | Hiệu năng | Tiến | G, H, I, PF1, PF4, PF6 | L, Q_PF1, Q_PF3 | R3, R15, R17 |
| mau-hs-04 | MacBook cá nhân | Âm thanh | Tiến | AU6, AU7, AU8 | Q_AU4 | R33, R68 |
| mau-hs-05 | MacBook cá nhân | Nguồn | Lùi, mục tiêu Q_PW3 | I, PW6 (A = Không) | Q_PW3 chứng minh được | R65 (nhánh R12 bị loại do A = Không) |

Trường `expected` trong file là kết quả đúng, được `tests/test_api.py` dùng để kiểm tra; khi nhập, ứng dụng bỏ qua trường này. Nếu sửa luật làm kết quả thay đổi, cập nhật cả file JSON lẫn bảng trên.
