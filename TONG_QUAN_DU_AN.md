# SuyLuận — Tổng quan dự án Hệ chuyên gia chẩn đoán máy tính

Tài liệu ôn tập và bảo vệ đồ án môn **Hệ chuyên gia**: dự án làm gì, chạy thế nào, các thuật toán dừng khi nào, và những câu hỏi giảng viên có thể đặt ra (kèm gợi ý trả lời bám vào code).

---

## 1. Bài toán và mục tiêu

Người dùng phổ thông gặp sự cố máy tính (màn hình đen, mất Wi-Fi, máy nóng...) nhưng không biết nên kiểm tra gì trước. SuyLuận là **hệ chuyên gia dựa trên luật** (rule-based expert system):

- Người dùng trả lời các câu hỏi quan sát được (Có / Không / bỏ trống).
- Hệ thống suy diễn trên **logic mệnh đề với luật Horn** để đưa ra **hướng kiểm tra**.
- Mọi kết luận đều được **giải thích**: luật nào đã dùng, theo thứ tự nào, cây chứng minh ra sao.

Kết luận là *hướng kiểm tra*, không khẳng định linh kiện đã hỏng. Đây là giới hạn có chủ đích để hệ thống an toàn với người dùng.

---

## 2. Kiến trúc: ánh xạ sang các thành phần của một hệ chuyên gia

| Thành phần lý thuyết | Trong dự án | Tệp |
|---|---|---|
| **Cơ sở tri thức** (Knowledge Base) | 147 mệnh đề + 68 luật Horn | `dist/data.js` → xuất ra `knowledge/catalog.json` |
| **Bộ nhớ làm việc** (Working Memory) | Tập dữ kiện của một lần kiểm tra: `{mã: true/false/null}` | `facts` trong hồ sơ |
| **Mô tơ suy diễn** (Inference Engine) | Suy diễn tiến `forward()` và suy diễn lùi `backward()` | `suyluan/inference.py` |
| **Bộ giải thích** (Explanation Facility) | Vết suy diễn (`trace`), cây chứng minh (`proof`), danh sách dữ kiện còn thiếu (`missing`) | `inference.py`, trang báo cáo |
| **Thu nạp tri thức** (Knowledge Acquisition) | Trang quản lý luật: thêm, sửa, bật/tắt, xóa luật; hỗ trợ điều kiện phủ định `¬P` | `dist/product.js`, API `/api/rules` |
| **Giao diện người dùng** | Wizard 4 bước, lịch sử, cẩm nang | `dist/index.html`, `product.js`, `product.css` |
| **Lưu trữ** | SQLite: thiết bị, luật theo từng không gian, hồ sơ, bản nháp | `suyluan/database.py` |

Công nghệ: Python 3.11+ / Flask / Waitress / SQLite ở backend; HTML + JavaScript thuần ở frontend. Node.js chỉ cần khi sửa tri thức và chạy kiểm tra dữ liệu.

**Tách tri thức khỏi mô tơ suy diễn.** `inference.py` không chứa một dòng tri thức nào về máy tính; nó chỉ biết luật dạng `điều kiện → kết luận`. Thay `catalog.json` bằng tri thức về y tế thì mô tơ vẫn chạy được. Đây là đặc trưng cốt lõi phân biệt hệ chuyên gia với chương trình `if-else` thông thường.

---

## 3. Biểu diễn tri thức

### 3.1. Mệnh đề

| Loại | Số lượng | Ví dụ |
|---|---|---|
| Dữ kiện quan sát (người dùng trả lời) | 95 | `A`: Máy có nguồn điện · `DS1`: Độ sáng đang ở mức rất thấp |
| Kết luận / hướng kiểm tra (chỉ suy ra, không hỏi) | 52 | `D`: Nghi ngờ lỗi ở cụm màn hình tích hợp · `Q_NW1`: Kiểm tra công tắc Wi-Fi và chế độ máy bay |
| **Tổng** | **147** | |

Mỗi dữ kiện có `title`, `description` (hướng dẫn quan sát), `group` và `devices` (`laptop`/`desktop`). Ví dụ E "Hình ảnh thay đổi khi gập mở màn hình" chỉ hỏi với laptop.

### 3.2. Luật Horn

Mỗi luật có dạng `P1 ∧ P2 ∧ ... ∧ Pn → Q`, gồm 1–3 điều kiện và đúng một kết luận dương:

```text
R1:  A ∧ B ∧ C → D        (có nguồn, màn hình không hiển thị, màn hình ngoài bình thường → nghi cụm màn hình)
R2:  D ∧ E → F            (chuỗi 2 bước: dùng kết luận D làm điều kiện)
R3:  G ∧ H ∧ I → L        (quạt chạy, máy nóng, tự tắt → nghi tản nhiệt)
R65: I ∧ PW6 → Q_PW3      (tự tắt, chỉ chạy khi cắm sạc → đối chiếu pin với nguồn ngoài)
```

- **68 luật**: 4 luật lõi minh họa (R1–R4, `kind: core`) và 64 luật hướng kiểm tra (`kind: check-direction`).
- **Có 3 luật chuỗi**, tức dùng kết luận làm điều kiện: R2 (`D ∧ E → F`), R9 (`Q_DS2 ∧ DS6 → Q_DS4`), R19 (`Q_PF2 ∧ PF3 → Q_PF4`).
- **Có luật thay thế**, tức nhiều luật cùng kết luận: Q_PW3 có thể suy ra bằng R12 (`PW6 ∧ A`) hoặc R65 (`I ∧ PW6`).
- **Phủ định chỉ xuất hiện ở điều kiện** (`¬P`), nhập qua trang quản lý luật. Kết luận luôn dương, nên tập luật vẫn là Horn.

### 3.3. Ba giá trị của một dữ kiện

| Người dùng chọn | Giá trị | Ý nghĩa logic |
|---|---|---|
| **Có** | `true` | P được xác nhận |
| **Không** | `false` | ¬P được xác nhận |
| Bỏ trống | `null` / không có | Chưa biết; **không** được coi là ¬P |

Hệ thống dùng **giả thiết thế giới mở** (open-world): chưa chứng minh được P không có nghĩa là P sai. Điều kiện `¬A` chỉ thỏa khi người dùng đã trả lời A = Không.

### 3.4. 12 nhóm sự cố

| Nhóm | Câu hỏi | Kết luận | Luật |
|---|---|---|---|
| Màn hình & hiển thị | 10 | 6 | 7 |
| Nguồn & khởi động | 9 | 4 | 6 |
| Nhiệt độ & hiệu năng | 10 | 5 | 6 |
| Wi-Fi & Internet | 9 | 5 | 6 |
| Pin & sạc (chỉ laptop) | 9 | 4 | 6 |
| Âm thanh & micro | 8 | 4 | 6 |
| Bàn phím & chuột | 8 | 4 | 5 |
| Bluetooth & phụ kiện | 7 | 4 | 5 |
| Ổ đĩa & dữ liệu | 7 | 4 | 5 |
| Lỗi hệ điều hành | 8 | 4 | 6 |
| Camera & cuộc gọi | 7 | 4 | 5 |
| Máy in & kết nối in | 7 | 4 | 5 |

### 3.5. Bộ khung cố định của tri thức

Mọi nhóm phải thỏa cùng một khung. Khung được kiểm tra tự động bằng `npm run check` và `tests/test_catalog_frame.py`:

| Mã | Quy tắc | Lỗi mà quy tắc này ngăn |
|---|---|---|
| K1 | Mệnh đề và luật có đủ trường bắt buộc | Mệnh đề thiếu loại thiết bị nên hỏi sai đối tượng |
| K2 | Mỗi nhóm có đúng 4 hướng kiểm tra `Q_*` | Nhóm thiếu đầu ra |
| K3 | Mọi câu hỏi được ít nhất một luật của nhóm dùng | Câu hỏi "chết": trả lời cũng không ảnh hưởng kết quả |
| K4 | Điều kiện của luật nằm trong câu hỏi hoặc kết luận của chính nhóm | Luật không bao giờ kích hoạt được từ wizard |
| K5 | Mọi kết luận suy ra được chỉ từ câu hỏi của nhóm, xét riêng laptop và desktop | Kết luận hiện ra để chọn nhưng không bao giờ chứng minh được |
| K6 | Không có luật thừa (bị luật khác cùng kết luận bao hàm) | Tri thức trùng lặp |
| K7 | Cặp dấu hiệu trái nghĩa hợp lệ, không luật nào đòi cả hai cùng đúng | Luật mâu thuẫn, cảnh báo sai |

---

## 4. Luồng hoạt động từ đầu đến cuối

```text
[1] Thiết bị ──► [2] Nhóm vấn đề + cách suy diễn ──► [3] Trả lời dấu hiệu ──► [4] Xác nhận
                                                                                 │
                    POST /api/sessions  ◄───────────────────────────────────────┘
                           │
          ┌────────────────┴────────────────┐
   Suy diễn tiến                       Suy diễn lùi (mục tiêu G)
   forward(facts, rules)              backward(facts, rules, G)
          │                                  │
   bao đóng dữ kiện + vết             cây chứng minh + dữ kiện thiếu
          └────────────────┬────────────────┘
                           ▼
       Báo cáo: kết luận · luật đã dùng · cây chứng minh · "Có thể kiểm tra thêm"
                           │
              [Bổ sung dữ kiện] ──► quay lại bước 3 với câu trả lời cũ ──► phân tích lại
```

1. **Bước 1 – Thiết bị:** laptop hay desktop. Loại máy quyết định câu hỏi nào được hiển thị.
2. **Bước 2 – Nhóm vấn đề và phương pháp:**
   - *Tìm hướng kiểm tra* = suy diễn tiến.
   - *Kiểm tra một nghi vấn* = suy diễn lùi, người dùng chọn một kết luận làm mục tiêu.
3. **Bước 3 – Dấu hiệu:**
   - Suy diễn tiến: hỏi toàn bộ câu hỏi của nhóm.
   - Suy diễn lùi: giao diện đi ngược từ mục tiêu qua các luật và **chỉ hỏi những dữ kiện nằm trên cây luật** của mục tiêu.
4. **Bước 4 – Xác nhận và phân tích:** server chạy thuật toán và lưu hồ sơ. Hồ sơ giữ bản chụp các luật đã dùng, nên sửa luật về sau không làm sai lịch sử.
5. **Báo cáo:** liệt kê kết luận, vết suy diễn theo thứ tự, cây chứng minh, và các dữ kiện còn thiếu trên những nhánh chưa chứng minh được.
6. **Bổ sung dữ kiện:** trả lời thêm các câu còn thiếu rồi phân tích lại thành hồ sơ mới.

Ví dụ trọn vẹn (hồ sơ mẫu `mau-hs-01`): A, B, C, E = Có, các câu khác = Không. Suy diễn tiến áp dụng **R1** (suy ra D), rồi **R2** (D ∧ E suy ra F). Kết quả là D và F.

---

## 5. Thuật toán và điều kiện dừng

### 5.1. Suy diễn tiến (`forward`, hướng dữ liệu)

```text
known ← dữ kiện đã biết (P nếu Có, ¬P nếu Không)
lặp:
    changed ← false
    với mỗi luật r đang bật, chưa dùng:
        nếu mọi điều kiện của r ∈ known:
            ghi r vào vết; đánh dấu r đã dùng
            nếu kết luận mới: thêm vào known; changed ← true
cho tới khi changed = false
```

**Điều kiện dừng:**

| # | Điều kiện | Giải thích |
|---|---|---|
| 1 | **Điểm bất động** | Một vòng quét trọn tập luật không sinh thêm mệnh đề mới (`changed = false`). |
| 2 | **Mỗi luật kích hoạt tối đa một lần** | Luật đã dùng nằm trong tập `used` và không bao giờ được xét lại (cơ chế *refraction*). |
| 3 | **Không gian hữu hạn** | Mỗi vòng có ích phải thêm ít nhất một mệnh đề mới, mà chỉ có 147 mệnh đề. Vì vậy số vòng ≤ số luật + 1, và thuật toán luôn dừng kể cả khi luật có chu trình (A → B, B → A). |

Suy diễn tiến **không dừng sớm** khi gặp một kết luận: nó tính toàn bộ bao đóng để đưa ra mọi hướng kiểm tra. Nếu cùng lúc có P và ¬P, hệ thống báo vào `conflicts` nhưng không dừng.

Sau khi chạy xong, server còn gọi suy diễn lùi cho các kết luận chưa đạt của nhóm, để liệt kê "Có thể kiểm tra thêm".

### 5.2. Suy diễn lùi (`backward`, hướng mục tiêu)

```text
prove(mục tiêu, đường đi):
    nếu vượt 4096 lượt thăm      → chưa rõ (giới hạn)
    nếu mục tiêu ∈ dữ kiện       → CHỨNG MINH ĐƯỢC
    nếu ¬mục tiêu ∈ dữ kiện      → BỊ BÁC BỎ
    nếu mục tiêu ∈ đường đi      → chưa rõ (chu trình)
    nếu không luật nào kết luận mục tiêu → chưa rõ, thêm vào "còn thiếu" (hỏi người dùng)
    với mỗi luật r kết luận mục tiêu (theo thứ tự):
        chứng minh từng điều kiện của r
        nếu mọi điều kiện được chứng minh → CHỨNG MINH ĐƯỢC (dừng, không thử luật sau)
    nếu còn nhánh chỉ thiếu dữ kiện → CHƯA ĐỦ DỮ KIỆN (gộp danh sách còn thiếu)
    ngược lại                      → CHƯA CHỨNG MINH ĐƯỢC
```

**Điều kiện dừng của mỗi lần gọi `prove`:**

| # | Điều kiện | Kết quả |
|---|---|---|
| 1 | Mục tiêu là dữ kiện đã biết đúng | `proven`: dừng thành công |
| 2 | Phủ định của mục tiêu đã biết | `refuted`: nhánh bị chặn |
| 3 | Mục tiêu đã nằm trên đường đi hiện tại | `unknown` (chu trình): chặn đệ quy vô hạn |
| 4 | Không có luật nào kết luận mục tiêu và chưa biết giá trị | `unknown` (lá còn thiếu): trở thành câu hỏi cho người dùng |
| 5 | Một luật có toàn bộ điều kiện được chứng minh | `proven`: dừng ngay, không thử các luật thay thế còn lại |
| 6 | Đã thử hết các luật | `unknown` nếu còn nhánh khả thi, ngược lại `not_proven` |
| 7 | Quá 4096 lượt thăm | `unknown` (giới hạn an toàn chống bùng nổ tổ hợp) |

Hai điểm cần nói rõ khi bảo vệ:

- **Một nhánh bị chặn không chứng minh được ¬mục tiêu.** Kết quả `not_proven` khác với "kết luận sai". Hệ thống không suy ra ¬B từ A → B và ¬A, vì đó là lỗi suy luận *phủ định tiền đề*.
- **Trong một luật, mọi điều kiện đều được xét**, kể cả khi điều kiện đầu đã thất bại. Làm vậy để gom đủ danh sách dữ kiện còn thiếu cho phần giải thích.

### 5.3. Điểm dừng ở mức ứng dụng

- Wizard có 4 bước; không nhảy tới được bước sau, nhưng quay lại bước trước thì được.
- Một lần phân tích kết thúc khi có báo cáo. Vòng "bổ sung dữ kiện → phân tích lại" do người dùng quyết định dừng.
- Phải trả lời ít nhất một câu (Có/Không) mới được phân tích; server chỉ nhận dữ kiện thuộc nhóm đang kiểm tra (hoặc thuộc cây luật của mục tiêu khi suy diễn lùi), và mục tiêu phải thuộc nhóm và hợp với loại máy.
- Nếu hai câu trả lời trái nghĩa cùng là Có (ví dụ A "có nguồn" và PW4 "không có đèn báo"), hệ thống **cảnh báo** ở bước 4 và trong báo cáo nhưng không chặn, vì người dùng có thể đúng trong tình huống đặc biệt.
- Kiểm tra đầu vào: dữ kiện chỉ nhận `true`/`false`/`null`; mã phải có trong cơ sở tri thức; dữ kiện phải phù hợp loại máy; mỗi luật có 1–12 điều kiện và không được đồng thời yêu cầu P và ¬P.

### 5.4. Tính đúng đắn đã được kiểm chứng

- Suy diễn tiến và suy diễn lùi **cho cùng kết quả** trên dữ kiện ngẫu nhiên và trên từng luật (`test_inference.py`, `test_catalog_frame.py`).
- Xáo trộn thứ tự 68 luật 50 lần vẫn cho cùng bao đóng: kết quả **không phụ thuộc thứ tự luật hay thứ tự nhập dữ kiện**.

---

## 6. Kiểm thử và dữ liệu mẫu

| Lệnh | Nội dung |
|---|---|
| `python -m unittest discover -s tests -v` | 38 test: logic suy diễn, khung K1–K7, API, phân tách phiên, nhập/xuất, hồ sơ mẫu |
| `npm run check` | Kiểm tra cú pháp JS, toàn vẹn tri thức và khung cố định |

Kịch bản test cố định chạy cho **từng nhóm**:

- Trả lời **Có** hết thì ra đủ kết luận của nhóm.
- Trả lời **Không** hết thì không suy ra gì.
- Bỏ trống hết thì suy diễn lùi báo "chưa đủ dữ kiện" và chỉ hỏi câu thuộc nhóm.
- Mỗi luật kích hoạt được với dữ kiện tối thiểu, và hai thuật toán cho cùng kết quả.

**Hồ sơ mẫu** (`samples/ho-so-mau.json`, nạp bằng nút *Cài đặt → Nạp 5 hồ sơ mẫu*):

| Hồ sơ | Nhóm | Suy diễn | Kết quả | Minh họa |
|---|---|---|---|---|
| 01 | Màn hình | Tiến | D, F | Chuỗi luật R1 → R2 |
| 02 | Wi-Fi (desktop) | Tiến | M, Q_NW4 | Hai luật độc lập cùng kích hoạt |
| 03 | Hiệu năng | Tiến | L, Q_PF1, Q_PF3 | Nhiều hướng kiểm tra cùng lúc |
| 04 | Âm thanh | Tiến | Q_AU4 | Hai luật cùng dẫn tới một kết luận |
| 05 | Nguồn | Lùi, mục tiêu Q_PW3 | Chứng minh được | R12 bị chặn vì A = Không, R65 chứng minh thay |

---

## 7. Quá trình phát triển

| Giai đoạn | Nội dung |
|---|---|
| 07/12/2026 | Khởi tạo tài liệu; giao diện với 12 nhóm sự cố và catalog tri thức |
| 08/12/2026 | Hệ chuyên gia Python: Flask API, SQLite, suy diễn tiến/lùi, giải thích |
| 14/12/2026 | Rà soát tri thức theo khung cố định (chi tiết bên dưới) |

Các thay đổi ngày 14/12/2026:

- **Sửa R3** từ `A ∧ H ∧ I → L` thành `G ∧ H ∧ I → L`. Nhóm Hiệu năng không hỏi A nên trước đây L không bao giờ suy ra được.
- **Thêm 4 luật R65–R68** để không còn câu hỏi "chết" (G, I, PW6, PW7, AU8 trước đây không ảnh hưởng kết quả).
- **Chuẩn hóa mệnh đề A–K:** bổ sung `devices`; E chỉ dành cho laptop; G chuyển sang nhóm Hiệu năng.
- **Thêm bộ khung K1–K6** vào cả kiểm tra dữ liệu (Node) và test Python.
- **Bỏ nút "Chưa rõ":** mỗi câu còn Có/Không, bấm lại nút đang chọn để bỏ chọn. Logic ba giá trị giữ nguyên.
- **Cập nhật mệnh đề trong SQLite theo catalog** mỗi lần khởi động (trước đây dữ liệu cũ bị giữ lại).
- **Hồ sơ nhập vào giữ câu trả lời** khi bấm "Kiểm tra lại".
- **Thêm 5 hồ sơ mẫu** và test kiểm tra chúng.
- **Kết luận theo loại máy:** D, F, Q_PW3 (pin), Q_KB3 (touchpad) chỉ dành cho laptop. Trước đây máy để bàn vẫn chọn được Q_PW3, Q_KB3 làm mục tiêu nhưng không bao giờ chứng minh được. K5 giờ kiểm tra riêng từng loại máy.
- **Cảnh báo câu trả lời trái nghĩa** (K7, 4 cặp), **bắt trả lời ít nhất một câu**, **API lọc dữ kiện và mục tiêu theo nhóm**.
- **Nút "Khôi phục luật mặc định"** cho không gian làm việc tạo từ phiên bản cũ.
- Đã bấm thử toàn bộ luồng chính trên trình duyệt Edge (chạy ẩn): 14/14 bước đạt, không có lỗi JavaScript.

---

## 8. Hạn chế và hướng phát triển

1. **Chưa có hệ số chắc chắn** (certainty factor) hay xác suất: mọi luật đúng tuyệt đối. Có thể bổ sung CF kiểu MYCIN để xếp hạng hướng kiểm tra.
2. **Phát hiện mâu thuẫn mới ở mức cảnh báo** với 4 cặp khai báo tay. Có thể mở rộng thành ràng buộc tổng quát (ví dụ `P → ¬Q`) và kiểm tra nhất quán tự động.
3. **Không gian làm việc cũ không tự nhận luật mới:** người dùng phải bấm "Khôi phục luật mặc định" (thao tác này xóa luật tự thêm). Có thể làm thêm cơ chế nâng cấp chỉ thay luật mặc định dựa vào `seedKey`.
4. **Suy diễn lùi chưa ghi nhớ kết quả trung gian** (memoization), nên với tập luật lớn có thể chứng minh lại cùng một mục tiêu nhiều lần. Hiện tại được chặn bằng giới hạn 4096 lượt.
5. **Chưa có chiến lược giải quyết xung đột** (conflict resolution). Hiện tại chưa cần, vì suy luận đơn điệu và mọi luật đủ điều kiện đều được kích hoạt.
6. **Chưa có tài khoản đăng nhập.** Test giao diện mới chạy thủ công một lần bằng Edge chạy ẩn, chưa nằm trong bộ test tự động.

---

## 9. Câu hỏi có thể gặp khi bảo vệ (môn Hệ chuyên gia)

### A. Khái niệm chung

**1. Hệ chuyên gia là gì? Dự án này có phải hệ chuyên gia không?**
Hệ chuyên gia là chương trình mô phỏng cách chuyên gia giải quyết vấn đề trong một lĩnh vực hẹp, dựa trên cơ sở tri thức và cơ chế suy diễn, đồng thời có khả năng giải thích. Dự án có đủ các thành phần đó: cơ sở tri thức (`catalog.json`), mô tơ suy diễn (`inference.py`), bộ nhớ làm việc (`facts`), bộ giải thích (vết và cây chứng minh), thu nạp tri thức (quản lý luật) và giao diện người dùng.

**2. Hệ chuyên gia khác chương trình thông thường thế nào?**
Tri thức tách khỏi điều khiển. Thêm hoặc sửa luật không cần sửa code của mô tơ suy diễn; trong dự án, người dùng làm việc này ngay trên giao diện quản lý luật. Hệ thống còn giải thích được vì sao ra kết luận.

**3. Các thành phần của hệ chuyên gia ứng với gì trong dự án?**
Xem bảng ở mục 2.

**4. Ai là "chuyên gia" và tri thức lấy từ đâu?**
Tri thức được tổng hợp từ tài liệu hỗ trợ chính thức của Microsoft và Apple; mỗi bài cẩm nang dẫn nguồn ở cuối. Đây là bước *thu nạp tri thức* (knowledge acquisition) từ tài liệu thay vì phỏng vấn chuyên gia.

### B. Biểu diễn tri thức

**5. Vì sao dùng logic mệnh đề mà không dùng logic vị từ?**
Miền bài toán gồm các quan sát rời rạc, không cần biến hay lượng từ (∀, ∃). Logic mệnh đề với luật Horn đủ để diễn đạt, suy diễn trong thời gian đa thức và dễ giải thích cho người dùng phổ thông.

**6. Luật Horn là gì? Vì sao chọn luật Horn?**
Luật Horn là mệnh đề tuyển có tối đa một literal dương, viết dưới dạng `P1 ∧ ... ∧ Pn → Q`. Với luật Horn, suy diễn tiến vừa **đúng đắn** vừa **đầy đủ** (sound và complete) và chạy trong thời gian tuyến tính theo kích thước tập luật. Luật dạng này cũng gần với cách chuyên gia phát biểu "nếu... thì...".

**7. Tập luật có điều kiện `¬P` thì còn là Horn không?**
Vẫn là Horn theo nghĩa thực hành. Kết luận luôn dương, và `¬P` được xử lý như một literal riêng chỉ đúng khi người dùng trả lời Không. Hệ thống không dùng *phủ định như thất bại* (negation as failure).

**8. Mệnh đề trung gian là gì? Cho ví dụ.**
Mệnh đề trung gian vừa là kết luận của luật này, vừa là điều kiện của luật khác. Ví dụ D trong `R1: A ∧ B ∧ C → D` và `R2: D ∧ E → F`. Dự án có 3 luật chuỗi như vậy: R2, R9 và R19.

**9. Vì sao có ba giá trị Có / Không / Chưa rõ? Giả thiết thế giới đóng và mở khác nhau thế nào?**
- Thế giới đóng (closed-world): cái gì không biết thì coi là sai.
- Thế giới mở (open-world): không biết là không biết.

Chẩn đoán dùng thế giới mở, vì người dùng chưa quan sát không có nghĩa là dấu hiệu không có. Nhờ vậy hệ thống phân biệt được "chưa chứng minh được" với "đã bác bỏ", và biết cần hỏi thêm gì.

**10. Làm sao đảm bảo cơ sở tri thức không có lỗi?**
Dùng bộ khung K1–K7 (mục 3.5), kiểm tra tự động. Khung đảm bảo không trùng mã, không trùng luật, không có luật thừa, không có câu hỏi "chết", không có kết luận không đạt tới được, và mọi luật đều kích hoạt được từ giao diện. Khung này đã phát hiện lỗi thật ở R3.

### C. Suy diễn

**11. Suy diễn tiến và suy diễn lùi khác nhau thế nào? Khi nào dùng cái nào?**

| | Suy diễn tiến | Suy diễn lùi |
|---|---|---|
| Hướng | Từ dữ kiện đến kết luận | Từ mục tiêu ngược về dữ kiện |
| Câu hỏi trả lời | "Từ những gì tôi thấy, suy ra được gì?" | "Nghi vấn X có đúng không?" |
| Câu hỏi đặt ra | Toàn bộ câu hỏi của nhóm | Chỉ các dữ kiện trên cây luật của mục tiêu |
| Phù hợp khi | Có nhiều dữ kiện, chưa có giả thuyết | Đã có giả thuyết, muốn hỏi ít câu |

**12. Trình bày điều kiện dừng của suy diễn tiến.**
Xem mục 5.1: thuật toán dừng ở điểm bất động, mỗi luật kích hoạt một lần, và số vòng bị chặn vì số mệnh đề hữu hạn.

**13. Trình bày điều kiện dừng của suy diễn lùi.**
Xem mục 5.2: dừng khi gặp dữ kiện đã biết, khi bị bác bỏ, khi phát hiện chu trình, khi gặp lá chưa biết, khi một luật chứng minh thành công, khi đã thử hết luật, hoặc khi vượt giới hạn 4096 lượt.

**14. Nếu tập luật có chu trình (A → B, B → A) thì sao?**
- Suy diễn tiến vẫn dừng, vì mỗi luật chỉ kích hoạt một lần và tập mệnh đề hữu hạn.
- Suy diễn lùi giữ tập `path` các mục tiêu đang chứng minh; gặp lại một mục tiêu trên đường đi thì trả về "chưa rõ (chu trình)" và thử luật thay thế.

Có test `test_cycles_terminate` và `test_alternative_after_cycle_can_prove` cho hai trường hợp này.

**15. Hai thuật toán có cho cùng kết quả không? Chứng minh thế nào?**
Có. Với luật Horn, một mục tiêu nằm trong bao đóng của suy diễn tiến khi và chỉ khi suy diễn lùi chứng minh được nó. Test so sánh hai thuật toán trên dữ kiện ngẫu nhiên và trên từng luật với dữ kiện tối thiểu.

**16. Kết quả có phụ thuộc thứ tự luật hay thứ tự nhập dữ kiện không?**
Không. Suy luận là đơn điệu (monotonic): thêm dữ kiện không làm mất kết luận cũ, nên bao đóng là duy nhất. Đã thử xáo thứ tự 68 luật 50 lần, và nhập ngược thứ tự dữ kiện; kết quả không đổi. Riêng *vết suy diễn* có thể khác thứ tự, nhưng tập kết luận thì giống nhau.

**17. Giải quyết xung đột (conflict resolution) là gì? Dự án xử lý ra sao?**
Khi nhiều luật cùng đủ điều kiện, hệ thống cần chọn luật kích hoạt trước, ví dụ theo độ ưu tiên, độ cụ thể hoặc độ mới. Dự án kích hoạt **mọi** luật đủ điều kiện, mỗi luật một lần (refraction). Cách này đúng vì suy luận đơn điệu và không luật nào xóa dữ kiện; thứ tự chỉ ảnh hưởng thứ tự ghi vết.

**18. Nếu A = Không và có luật A → B, hệ thống có kết luận ¬B không?**
Không. Đó là lỗi *phủ định tiền đề*: B vẫn có thể đúng nhờ luật khác. Hệ thống trả `not_proven`, không phải ¬B. Test `test_failed_implication_does_not_negate_goal` kiểm tra đúng điều này.

**19. Độ phức tạp của hai thuật toán?**
- Suy diễn tiến: mỗi vòng duyệt R luật với tối đa k điều kiện, tối đa R vòng, nên O(R²·k). Với 68 luật và tối đa 3 điều kiện, thời gian là tức thời. Có thể đạt tuyến tính bằng bộ đếm điều kiện (thuật toán của Dowling–Gallier) hoặc dùng mạng Rete.
- Suy diễn lùi: trường hợp xấu nhất là hàm mũ theo độ sâu, vì chưa ghi nhớ kết quả trung gian. Thời gian chạy được chặn bởi giới hạn 4096 lượt thăm.

**20. Vì sao suy diễn tiến vẫn gọi thêm suy diễn lùi?**
Để giải thích và hỏi thêm. Với mỗi kết luận đã suy ra, hệ thống dựng cây chứng minh. Với các kết luận của nhóm chưa đạt, hệ thống tìm những dữ kiện còn thiếu và hiện ở khung "Có thể kiểm tra thêm".

### D. Giải thích và tương tác

**21. Hệ thống trả lời câu hỏi "Làm sao (HOW) ra kết luận này?" thế nào?**
Bằng vết suy diễn (luật nào kích hoạt, theo thứ tự nào) và cây chứng minh (mỗi nút là một mệnh đề, kèm luật đã dùng và các điều kiện con).

**22. Còn câu hỏi "Tại sao (WHY) lại hỏi câu này?"**
Trong suy diễn lùi, giao diện chỉ hỏi các dữ kiện nằm trên cây luật của mục tiêu, nên mỗi câu hỏi đều phục vụ chứng minh mục tiêu. Danh sách `missing` cho biết dữ kiện nào đang chặn kết luận.

**23. Nếu luật bị sửa sau khi đã lưu hồ sơ thì giải thích cũ có sai không?**
Không. Mỗi hồ sơ lưu bản chụp các luật đã dùng (`rulesSnapshot`) và nhãn mệnh đề (`atomLabels`) tại thời điểm phân tích.

**24. Vì sao dữ liệu nhập từ file không được tin ngay?**
Kết luận trong file có thể đã bị sửa tay. Server bỏ phần phân tích đi kèm, đặt trạng thái `imported` và yêu cầu phân tích lại bằng luật hiện tại.

### E. Thu nạp và bảo trì tri thức

**25. Người dùng thêm luật mới thế nào? Hệ thống kiểm tra gì?**
Qua trang quản lý luật. Server kiểm tra: số điều kiện từ 1 đến 12; mệnh đề phải tồn tại; không trùng điều kiện; không đồng thời yêu cầu P và ¬P; kết luận hợp lệ và không nằm trong điều kiện; không trùng nội dung với luật khác.

**26. Bật/tắt luật dùng để làm gì?**
Để thử nghiệm tri thức mà không phải xóa luật, ví dụ tắt R2 thì D vẫn suy ra được nhưng F thì không. Luật bị tắt không tham gia suy diễn.

**27. Hệ thống có tự học luật mới không?**
Không. Đây là hệ chuyên gia dựa trên luật thuần túy. Học luật tự động (ví dụ học cây quyết định từ lịch sử hồ sơ) là hướng phát triển.

### F. Mở rộng và so sánh

**28. Làm sao biểu diễn sự không chắc chắn?**
Có thể gắn hệ số chắc chắn (CF) cho từng luật, như MYCIN: `CF(kết luận) = CF(luật) × min(CF điều kiện)`, và kết hợp nhiều luật cùng kết luận bằng công thức CF. Hướng khác là mạng Bayes hoặc logic mờ.

**29. So sánh với MYCIN.**
- Giống: chẩn đoán, luật "nếu–thì", suy diễn lùi, có giải thích.
- Khác: MYCIN dùng hệ số chắc chắn và có hàng trăm luật; SuyLuận dùng logic hai trị với ba trạng thái dữ kiện, có cả suy diễn tiến lẫn lùi, và kết luận chỉ là hướng kiểm tra.

**30. Muốn mở rộng sang lĩnh vực khác thì phải sửa gì?**
Chỉ thay cơ sở tri thức (`dist/data.js`, `dist/catalog.js`), chạy `npm run export-knowledge` và giữ bộ khung K1–K7. Mô tơ suy diễn không cần sửa: đây chính là lợi ích của việc tách tri thức khỏi điều khiển.

**31. Điểm yếu lớn nhất của hệ thống?**
Tri thức phụ thuộc chất lượng luật do người viết. Cảnh báo mâu thuẫn mới dựa trên vài cặp khai báo tay, và hệ thống chưa có mức độ tin cậy. Xem mục 8.

---

## 10. Chạy nhanh để demo

```powershell
python -m pip install -r requirements.txt
python app.py                              # mở http://127.0.0.1:5000
python -m unittest discover -s tests -v    # 38 test
```

Gợi ý kịch bản demo trong 5 phút:

1. Vào *Cài đặt* → *Nạp 5 hồ sơ mẫu (đã phân tích)*; 5 hồ sơ hiện ngay trong *Lịch sử kiểm tra*.
2. Mở hồ sơ 01 để minh họa chuỗi R1 → R2 và cây chứng minh.
3. Mở hồ sơ 05 để minh họa suy diễn lùi: nhánh R12 bị chặn, R65 chứng minh thay.
4. Vào quản lý luật, tắt R2, phân tích lại hồ sơ 01: F biến mất nhưng D vẫn còn.
