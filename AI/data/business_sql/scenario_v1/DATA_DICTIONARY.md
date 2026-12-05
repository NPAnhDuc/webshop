# Từ điển dữ liệu — `scenario_v1/shop.sqlite`

**Toàn bộ dữ liệu là mô phỏng** (`metadata.data_kind = synthetic`, seed 20261019). Kỳ dữ liệu: 01/10/2025–30/09/2026.

Quy ước chung:

- **Tiền** là số nguyên VND, chưa VAT. Không có lãi vay hay thuế thu nhập.
- **Giá vốn** tính theo FIFO.
- **Ngày** là chuỗi `YYYY-MM-DD`. Khi lọc theo kỳ: tính từ ngày đầu, không tính ngày cuối (`day >= start AND day < end`).
- **SKU** là mã băm 64 ký tự, trùng với ID sản phẩm trong `../../product_sql/products.sqlite`.
- **`bps`** là phần vạn: 1450 bps = 14,5%.

Kiểm tra tự động: `AI/tests/test_data_dictionary.py` so từ điển này với DB, để mọi bảng và cột đều có mô tả, và kiểm từng quan hệ ghi bên dưới.

## Sơ đồ quan hệ

```text
customers 1─n orders 1─n order_items 1─0..1 returns
                    │            │                │
               campaigns         └─ financial_ledger (id = order_items.id: dòng bán; id = returns.id: dòng hoàn)
products 1─n order_items, financial_ledger, inventory_daily, inventory_moves, purchase_lines, receipts, returns
products 1─1 product_facts
suppliers 1─n purchase_orders 1─n purchase_lines 1─0..1 receipts
campaigns 1─n operating_expenses (chi phí chiến dịch)
```

## Bảng

### `orders` — đơn bán (1.427 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `orders.id` | TEXT, khóa chính | Mã đơn `ORD-xxxxxx` |
| `orders.day` | TEXT | Ngày đặt đơn |
| `orders.customer_id` | TEXT → `customers.id` | Khách mua; không đơn nào thiếu khách |
| `orders.channel` | TEXT | Kênh bán: `store` (cửa hàng), `website`, `social` (mạng xã hội) |
| `orders.campaign_id` | TEXT → `campaigns.id`, có thể rỗng | Chiến dịch áp dụng; rỗng là đơn thường |

### `order_items` — dòng hàng trong đơn (1.717 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `order_items.id` | TEXT, khóa chính | Mã dòng `ITEM-xxxxxx`, trùng với `financial_ledger.id` của dòng bán |
| `order_items.order_id` | TEXT → `orders.id` | Đơn chứa dòng này |
| `order_items.sku` | TEXT → `products.sku` | Sản phẩm |
| `order_items.quantity` | INTEGER > 0 | Số lượng; trong scenario này luôn là 1 |
| `order_items.list_price` | INTEGER | Giá niêm yết (VND) |
| `order_items.discount` | INTEGER | Giảm giá của dòng (VND) |
| `order_items.revenue` | INTEGER ≥ 0 | Doanh thu dòng = `list_price − discount` |
| `order_items.cost` | INTEGER ≥ 0 | Giá vốn FIFO của dòng |

### `financial_ledger` — sổ doanh thu và giá vốn (1.748 dòng)

Đây là nguồn chuẩn cho doanh thu, lãi gộp và số lượng bán ròng. View `sales` đọc từ bảng này.

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `financial_ledger.id` | TEXT, khóa chính | `ITEM-…` là dòng bán (= `order_items.id`); `RET-…` là dòng hoàn (= `returns.id`) |
| `financial_ledger.day` | TEXT | Ngày ghi sổ: dòng bán là ngày đặt đơn, dòng hoàn là ngày hoàn |
| `financial_ledger.sku` | TEXT → `products.sku` | Sản phẩm |
| `financial_ledger.quantity` | INTEGER | +1 khi bán, −1 khi hoàn |
| `financial_ledger.revenue` | INTEGER | Doanh thu, âm với dòng hoàn (= −`returns.refund`) |
| `financial_ledger.cost` | INTEGER | Giá vốn, âm với dòng hoàn (= −`returns.cost_reversal`) |
| `financial_ledger.kind` | TEXT | `sale` hoặc `return` |

Doanh thu ròng của một kỳ là `SUM(revenue)`, lãi gộp là `SUM(revenue − cost)`, cùng tính trên bảng này.

### `returns` — hàng hoàn (31 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `returns.id` | TEXT, khóa chính | Mã hoàn `RET-xxxxxx` |
| `returns.item_id` | TEXT → `order_items.id`, duy nhất | Dòng bán bị hoàn; mỗi dòng hoàn tối đa một lần |
| `returns.day` | TEXT | Ngày hoàn |
| `returns.sku` | TEXT → `products.sku` | Sản phẩm |
| `returns.quantity` | INTEGER = 1 | Số lượng hoàn |
| `returns.refund` | INTEGER | Tiền hoàn cho khách (VND) |
| `returns.cost_reversal` | INTEGER | Giá vốn ghi giảm; bằng 0 khi hàng không nhập lại kho |
| `returns.restock` | INTEGER 0/1 | 1 = nhập lại kho (có dòng `inventory_moves` kind `return`); 0 = hủy |
| `returns.reason` | TEXT | Lý do (mô phỏng) |

### `customers` — khách hàng (1.200 dòng, 792 khách có đơn)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `customers.id` | TEXT, khóa chính | Mã khách `CUST-xxxx`; không chứa tên, số điện thoại hay địa chỉ |
| `customers.segment` | TEXT | Nhóm ẩn của bộ mô phỏng (`loyal`, `deal_seeker`, `business`, `one_off`). **Phân cụm RFM không đọc cột này**; chỉ dùng để đối chiếu khi đánh giá |

### `products` — sản phẩm (67 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `products.sku` | TEXT, khóa chính | Mã SKU |
| `products.name` | TEXT | Tên sản phẩm (nguồn công khai) |
| `products.price` | INTEGER | Giá bán giả định (VND) |
| `products.stock` | INTEGER | Tồn cuối kỳ, bằng `inventory_daily.quantity` ngày 2026-09-30 |
| `products.panel` | TEXT | Loại màn hình (laptop/màn hình); rỗng nếu không áp dụng |
| `products.ram` | INTEGER, có thể rỗng | RAM (GB) |
| `products.battery` | REAL, có thể rỗng | Pin; chưa có dữ liệu |
| `products.weight` | REAL, có thể rỗng | Khối lượng (kg) |
| `products.category` | TEXT | Danh mục: `laptop`, `cpu`, `memory`, `monitor`, `motherboard`, `mouse`, `power-supply`, `video-card`, `case`, `internal-hard-drive` |

### `product_facts` — hồ sơ nguồn của sản phẩm (67 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `product_facts.sku` | TEXT → `products.sku` | Sản phẩm |
| `product_facts.record_json` | TEXT (JSON) | Bản ghi gốc: bộ dữ liệu nguồn, file, dòng, sha256, thông số |
| `product_facts.segment` | TEXT | Phân khúc giả định (vd. `office`, `gaming`, hoặc danh mục linh kiện) |
| `product_facts.standard_cost` | INTEGER | Giá vốn chuẩn giả định (VND) |
| `product_facts.price_basis` | TEXT | Cơ sở giá; hiện là giả định của scenario, không phải báo giá thật |
| `product_facts.synthetic` | INTEGER = 1 | Đánh dấu giá và giá vốn là mô phỏng |

### `inventory_daily` — tồn kho cuối ngày (24.455 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `inventory_daily.day` | TEXT | Ngày snapshot (khóa chính cùng `sku`) |
| `inventory_daily.sku` | TEXT → `products.sku` | Sản phẩm |
| `inventory_daily.quantity` | INTEGER ≥ 0 | Tồn cuối ngày = tổng `inventory_moves.delta` tới hết ngày đó |
| `inventory_daily.value` | INTEGER ≥ 0 | Giá trị tồn theo FIFO (VND) |

### `inventory_moves` — biến động kho (2.126 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `inventory_moves.id` | INTEGER, khóa chính | Số thứ tự |
| `inventory_moves.day` | TEXT | Ngày biến động |
| `inventory_moves.sku` | TEXT → `products.sku` | Sản phẩm |
| `inventory_moves.delta` | INTEGER | Thay đổi số lượng (+ nhập, − xuất) |
| `inventory_moves.cost_delta` | INTEGER | Thay đổi giá trị kho (VND) |
| `inventory_moves.kind` | TEXT | `opening` (tồn đầu 2025-10-01), `receipt` (nhận hàng), `sale` (bán), `return` (hoàn nhập kho) |
| `inventory_moves.source_id` | TEXT | Chứng từ gốc: SKU (opening), `GR-…` (receipt), `ITEM-…` (sale), `RET-…` (return) |

### `suppliers`, `purchase_orders`, `purchase_lines`, `receipts` — nhập hàng

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `suppliers.id` | TEXT, khóa chính | `SUP-LAP` (laptop), `SUP-PC` (linh kiện) |
| `suppliers.name` | TEXT | Tên nhà phân phối (mô phỏng) |
| `suppliers.lead_days` | INTEGER | Số ngày giao hàng dự kiến |
| `purchase_orders.id` | TEXT, khóa chính | Mã đơn đặt `PO-xxxxxx` |
| `purchase_orders.ordered_day` | TEXT | Ngày đặt |
| `purchase_orders.supplier_id` | TEXT → `suppliers.id` | Nhà cung cấp |
| `purchase_orders.due_day` | TEXT | Ngày hẹn giao |
| `purchase_lines.id` | TEXT, khóa chính | Dòng đặt `PO-xxxxxx-n` |
| `purchase_lines.po_id` | TEXT → `purchase_orders.id` | Đơn đặt |
| `purchase_lines.sku` | TEXT → `products.sku` | Sản phẩm |
| `purchase_lines.quantity` | INTEGER > 0 | Số lượng đặt |
| `purchase_lines.unit_cost` | INTEGER > 0 | Giá nhập mỗi đơn vị (VND) |
| `receipts.id` | TEXT, khóa chính | Phiếu nhận `GR-xxxxxx` |
| `receipts.line_id` | TEXT → `purchase_lines.id`, duy nhất | Dòng đặt được nhận; 3/320 dòng đặt chưa nhận trong kỳ |
| `receipts.day` | TEXT | Ngày nhận |
| `receipts.sku` | TEXT → `products.sku` | Sản phẩm |
| `receipts.quantity` | INTEGER | Số lượng nhận |
| `receipts.unit_cost` | INTEGER | Giá nhập thực tế (VND) |

### `operating_expenses` — chi phí hoạt động (99 dòng)

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `operating_expenses.id` | TEXT, khóa chính | `YYYY-MM-category` |
| `operating_expenses.day` | TEXT | Ngày ghi nhận (cuối tháng) |
| `operating_expenses.category` | TEXT | `rent`, `payroll_including_owner`, `utilities`, `software`, `administration`, `depreciation`, `payment_and_delivery`, `always_on_marketing`, `campaign_marketing` |
| `operating_expenses.amount` | INTEGER ≥ 0 | Số tiền (VND) |
| `operating_expenses.campaign_id` | TEXT → `campaigns.id`, có thể rỗng | Chiến dịch, chỉ với `campaign_marketing` |

### `campaigns`, `monthly_targets`, `metadata`

| Cột | Kiểu | Ý nghĩa |
|---|---|---|
| `campaigns.id` | TEXT, khóa chính | `C-BTS`, `C-BUNDLE`, `C-TET` |
| `campaigns.name` | TEXT | Tên chiến dịch |
| `campaigns.start` | TEXT | Ngày bắt đầu (tính cả ngày này) |
| `campaigns.end` | TEXT | Ngày kết thúc (tính cả ngày này) |
| `campaigns.budget` | INTEGER ≥ 0 | Ngân sách (VND) |
| `campaigns.discount_bps` | INTEGER 0..10000 | Mức giảm giá (bps) |
| `monthly_targets.month` | TEXT, khóa chính | Tháng `YYYY-MM` |
| `monthly_targets.revenue` | INTEGER | Doanh thu mục tiêu (VND) |
| `monthly_targets.gross_margin_bps` | INTEGER | Biên lãi gộp mục tiêu (1450 = 14,5%) |
| `metadata.key` | TEXT, khóa chính | Tên thuộc tính của gói dữ liệu |
| `metadata.value` | TEXT | Giá trị: nguồn, loại dữ liệu, kỳ, tiền tệ, cơ sở kế toán, seed |

### View

- `sales`: `day, sku, quantity, revenue, cost` lấy từ `financial_ledger`.
- `monthly_pnl`: lãi lỗ theo tháng, gồm:
  - doanh thu ròng, giá vốn ròng, số lượng ròng;
  - chi phí hoạt động, lợi nhuận hoạt động trước lãi vay và thuế;
  - số đơn, hàng hoàn, tiền hàng nhận;
  - dòng tiền hoạt động giả định thanh toán ngay;
  - doanh thu mục tiêu.

## Quy tắc nhập dữ liệu CSV hoặc từ máy bán hàng (POS)

Code: `AI/shopbot/sales_import.py`, chạy bằng `AI/scripts/import_sales_csv.py`. Ánh xạ cột mẫu: `AI/data/import_mappings/pos_demo_v1.json`.

1. **Không ghi đè DB gốc.** Dữ liệu chỉ nhập vào một bản sao "staging" trong `AI/runtime/staging/<tên>.sqlite`. Mã băm sha256 của DB gốc được kiểm trước và sau khi nhập. Nếu DB gốc đổi trong lúc chạy, việc nhập dừng.
2. **Ánh xạ cột.** File mapping khai cột nguồn cho từng trường chuẩn.
   - Bắt buộc: `order_id`, `date`, `channel`, `customer_id`, `sku`, `quantity`, `unit_price`, `discount`.
   - Tùy chọn: `is_return`.
   - Mapping thiếu khóa thì báo lỗi cấu hình, không đoán.
3. **Chuẩn hóa và kiểm từng dòng.** Dòng lỗi không bị bỏ im lặng mà vào bảng cách ly `sales_import_quarantine`, kèm lý do:

| Trường | Quy tắc | Lý do khi cách ly |
|---|---|---|
| Ngày | Nhận `dd/mm/yyyy`, `yyyy-mm-dd`, `dd-mm-yy`; phải nằm trong khoảng `date_start`..`date_end` | `invalid_date`, `date_out_of_range` |
| SKU | Bỏ khoảng trắng, không phân biệt hoa thường; phải có trong `products` | `unknown_sku` |
| Số lượng | Số nguyên > 0; được âm hoặc 0 khi là dòng hoàn | `invalid_quantity` |
| Tiền | Nhận `1.250.000đ`, `1,250,000 VND`, `1.25tr`, `2 tỷ`, số nguyên; viết mơ hồ (vd. `1.5`) hay có lẻ đồng thì từ chối | `ambiguous_money`, `invalid_money`, `fractional_vnd` |
| Giá | Lệch giá `products.price` không quá `max_price_deviation_pct` (mẫu: 25%) | `price_deviation` |
| Giảm giá | 0 ≤ giảm giá ≤ đơn giá (VND mỗi đơn vị) | `invalid_discount` |
| Kênh | Qua bảng `channel_aliases` (vd. `retail`, `cua_hang` → `store`; `online`, `web` → `website`; `facebook` → `social`) | `unknown_channel` |
| Hoàn hàng | `is_return` là `1`, `true`, `yes`, `return` hoặc `tra` thì doanh thu ghi âm | — |
| Thiếu trường | Bất kỳ trường bắt buộc nào rỗng | `missing_required` |
| Trùng | Cùng `order_id` + `sku` hai lần | `duplicate_order_sku` |

4. **Chống nhập trùng.**
   - Nhập lại cùng một file (cùng sha256) thì không làm gì (`already_imported`).
   - Đơn đã có trong DB gốc hoặc staging thì bỏ qua và đếm vào `skipped_existing_orders`.
5. **Báo cáo đối soát** sau mỗi lần nhập ghi:
   - số dòng vào, nhận, cách ly theo từng lý do;
   - tổng doanh thu và số lượng được nhận;
   - sha256 của DB gốc trước và sau.

   Muốn đưa số đã nhập vào phân tích, phải đối soát báo cáo này trước, rồi tạo phiên bản dữ liệu mới. Không sửa tay `shop.sqlite`.
