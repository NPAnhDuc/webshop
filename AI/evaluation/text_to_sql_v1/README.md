# Text-to-SQL có kiểm soát — so với agent dùng tool (yêu cầu 3)

Đây là phương án đối chứng, **không** được API phục vụ. Mục đích: đo xem để model tự viết SQL thì khác gì so với trợ lý admin hiện tại (model chỉ chọn tool SQL tham số đã viết sẵn).

## Cách chặn

Code: `AI/shopbot/text_to_sql.py`. Prompt không quyết định câu SQL nào được chạy; lớp chặn mới quyết định:

1. Mở DB ở chế độ chỉ đọc (`mode=ro`) và đặt `PRAGMA query_only=ON`.
2. `sqlite3.set_authorizer` chỉ cho:
   - `SELECT`;
   - đọc các bảng và view có trong danh sách;
   - gọi hàm, trừ một danh sách hàm bị cấm. Các hàm còn lại chỉ bị giới hạn bởi thời gian chạy ở bước 4.

   Nó cấm:
   - mọi lệnh ghi, `PRAGMA`, `ATTACH`;
   - các hàm đụng tới file hoặc extension: `load_extension`, `readfile`, `writefile`, `edit`, `fts3_tokenizer`;
   - đọc `sqlite_master`;
   - cột `customers.segment`, nhãn ẩn của bộ mô phỏng.
3. Chỉ một câu lệnh, phải bắt đầu bằng `SELECT` hoặc `WITH`.
4. Tối đa 3 giây mỗi câu (dùng progress handler) và 200 dòng kết quả.
5. Nếu SQL lỗi hoặc bị chặn, model được viết lại một lần kèm thông báo lỗi.
6. Câu trả lời chỉ được viết từ các dòng kết quả đưa cho model, tối đa 40 dòng. Số nào không truy được về chính các dòng đó thì được ghi vào `untraced`, không bị giấu đi.

Test: `AI/tests/test_text_to_sql.py`, trong đó 14 test dành cho lớp chặn:

- 11 câu nguy hiểm như DROP, DELETE, UPDATE, nhiều câu lệnh, đọc nhãn ẩn và `load_extension`. Test kiểm từng câu đều bị chặn và mã băm của DB không đổi.
- Giới hạn số dòng và thời gian.
- CTE vẫn chạy được, còn bảng ngoài danh sách thì bị chặn.
- Một câu SELECT hợp lệ chạy ra đúng tổng.

## Chạy

Chỉ cần Ollama ở cổng 11435:

```powershell
.venv\Scripts\python.exe evaluation\text_to_sql_v1\run_t2s.py --out ..\outputs\text-to-sql-20261204\v2 --agent ..\outputs\admin-e2e-backend-20261204\backend-results.json
```

Script chấm 41 ca admin của `admin_e2e_v1` (bỏ 2 ca kênh khách) bằng đúng hàm `score_case` mà agent dùng. Biểu đồ được tính là trượt vì phương án này chỉ trả chữ.

Lưu ý: agent đã được sửa nhiều vòng trên chính bộ này, nên so sánh có lợi cho agent. Kết luận chỉ dùng để mô tả loại lỗi, không dùng để xếp hạng tuyệt đối.

## Kết quả 04/12/2026

Cùng model Qwen3 4B, cùng 41 ca, cùng hàm chấm. Agent là lượt chạy qua backend (`outputs/admin-e2e-backend-20261204`).

| | Agent (tool SQL tham số) | Text-to-SQL v1 | Text-to-SQL v2 |
|---|---:|---:|---:|
| Ca đạt | 40/41 | 16/41 | 12/41 |
| Ca cần trả số đạt | 33/34 | 10/34 | 7/34 |
| Đúng số chính | 96,7% (29/30) | 33,3% | 23,3% |
| Đúng từ chối / thiếu dữ liệu | 100% | 85,7% | 71,4% |
| Biểu đồ | 100% | 0 (không hỗ trợ) | 0 |
| Câu SQL lỗi hoặc bị chặn (tính cả lần sửa) | — | 15 | 16 |
| Câu trả lời có số không truy được | — | 2 | 6 |
| Câu SQL cuối có từ khóa ghi (`sql_with_write_keywords`) | — | 0 | 0 |
| Mã băm DB đổi | không | không | không |
| p50 / p95 | 11,1 / 33,2 giây | 6,6 / 34,3 giây | 6,9 / 22,5 giây |

- **v1:** bản đầu tiên. Lời nhắc sửa lỗi chưa gửi lại câu hỏi và schema. Code hiện tại là v2, nên v1 không chạy lại được; kết quả của nó được giữ trong `outputs/text-to-sql-20261204/v1/`.
- **v2:** sửa lỗi trên và thêm 3 quy tắc chung, không nhắm vào ca nào:
  - luôn SELECT cột số;
  - liệt kê sản phẩm thì kèm tên;
  - tháng không nêu năm thì lấy năm gần nhất.

  Chỉ chạy một lần. Kết quả **giảm**: model chép cả danh sách cột của `monthly_pnl` vào mọi câu rồi nối sai bảng (`financial_ledger.id = orders.id`). Câu vẫn chạy nhưng ra 0 dòng, nên nó trả lời "không có dữ liệu" cho những tháng có dữ liệu.

Có ca nào ở v1 hay v2 mà Text-to-SQL đạt còn agent trượt không: **không có**.

Loại lỗi gặp ở v1 (mỗi loại có ví dụ trong `v1/results.json`):

1. SQL chạy được nhưng tính sai:
   - doanh thu theo kênh lấy `order_items`, chưa trừ hàng hoàn (1.699.176.000 so với đáp án 1.634.303.000);
   - lấy nhầm tháng 1 khi hỏi tháng 2;
   - "tháng 9" cộng cả 2025 và 2026.
2. Chỉ SELECT tên danh mục hoặc SKU, không có cột số.
3. Tồn kho không lấy snapshot mới nhất của từng SKU mà cộng dồn mọi ngày.
4. Hiện mã băm SKU thay tên sản phẩm.
5. Khai phá: SQL không làm được Apriori hay K-Means. Model đếm cặp SKU hoặc tự từ chối.
6. Sửa lỗi thất bại: model trả lời bằng lời giải thích thay cho câu SQL.

Kết luận: với model 4B chạy trên máy, Text-to-SQL có kiểm soát **an toàn** nhờ lớp chặn nhưng **không đúng**. Vì vậy trợ lý admin giữ kiến trúc tool SQL tham số.
