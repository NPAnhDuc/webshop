/**
 * Tạo Google Form chấm độ hữu ích trợ lý phân tích admin TechStore (15 câu, yêu cầu 5).
 * Cách dùng: https://script.google.com -> Dự án mới -> xóa code mẫu, dán toàn bộ file này
 * -> chọn hàm createUsefulnessForm -> Chạy -> cho phép quyền (Forms, Sheets) -> xem link trong Nhật ký thực thi.
 * Câu trả lời là bản chạy model thật ngày 2026-12-04 15:59 (giống trang chấm trên claude.ai). Dữ liệu là mô phỏng.
 * Phiếu không thu email hay tên người chấm. File sinh bởi make_form.py từ outputs/admin-usefulness-20261204/answers.json.
 */
const DESCRIPTION = [
 "Đồ án môn Kho dữ liệu và Khai phá dữ liệu. Anh/chị đọc 15 câu hỏi kiểu chủ shop và câu trả lời của trợ lý AI, rồi chấm từng câu. Mất khoảng 15 phút.",
 "",
 "Dữ liệu bán hàng là dữ liệu MÔ PHỎNG (10/2025 – 9/2026), không phải số của cửa hàng thật. Các con số đã được kiểm bằng SQL riêng; ở đây chỉ chấm câu trả lời có HỮU ÍCH cho người quản lý hay không.",
 "",
 "Thang chấm (1 = rất kém, 5 = rất tốt):",
 "• Đúng trọng tâm: trả lời đúng điều được hỏi, không lan man.",
 "• Rõ ràng: dễ đọc, số có đơn vị và kỳ rõ ràng.",
 "• Gợi ý dùng được: gợi ý giúp ra quyết định, hoặc nói rõ khi dữ liệu không đủ để gợi ý.",
 "• Tin dùng: anh/chị có dùng câu trả lời này để ra quyết định không.",
 "",
 "Phiếu không thu tên hay email."
];
const CASES = [
 {
  "id": "U01",
  "question": "Tháng nào năm 2026 doanh thu thấp nhất, thấp hơn tháng cao nhất bao nhiêu?",
  "answer": "Phát hiện: Tháng 2026 có doanh thu thấp nhất là tháng 02, với giá trị 609.442.000 VND.\n\nBằng chứng:\n- Tháng 02: doanh thu = 609.442.000 VND\n- Tháng 01: doanh thu = 1.077.004.000 VND\n- Tháng 03: doanh thu = 1.203.150.000 VND\n- Tháng 04: doanh thu = 997.980.000 VND\n- Tháng 05: doanh thu = 1.175.440.000 VND\n- Tháng 06: doanh thu = 838.580.000 VND\n- Tháng 07: doanh thu = 1.024.280.000 VND\n- Tháng 08: doanh thu = 1.427.320.000 VND\n- Tháng 09: doanh thu = 1.189.908.000 VND\n\nGợi ý: Tháng 02 có doanh thu thấp nhất so với các tháng khác, thấp hơn tháng cao nhất (tháng 08) là 818.378.000 VND. Tuy nhiên, doanh thu tháng 02 thấp hơn tháng 06 (838.580.000) và tháng 04 (997.980.000), nên cần xem xét liệu có yếu tố ngoại lệ nào (ví dụ: mùa vụ, chiến dịch) ảnh hưởng đến doanh thu tháng 02. Dữ liệu không có thông tin về nguyên nhân cụ thể, nên cần admin xem xét."
 },
 {
  "id": "U02",
  "question": "Quý III/2026 kênh nào mang lại lãi gộp nhiều nhất? Có nên dồn sức cho kênh đó không?",
  "answer": "Phát hiện: Kênh \"store\" mang lại lãi gộp cao nhất trong Quý III/2026 với giá trị 284.192.000.\n\nBằng chứng:\n- Báo cáo theo kênh:\n  - store: 284.192.000 (chiếm 56,6%)\n  - website: 148.158.000 (chiếm 29,5%)\n  - social: 69.852.000 (chiếm 13,9%)\n- Tổng giá trị lãi gộp toàn kênh: 502.202.000\n\nGợi ý: Kênh \"store\" chiếm hơn 56% tổng lãi gộp, là kênh mang lại hiệu quả cao nhất. Do đó, có nên dồn sức cho kênh này để tối ưu hóa lợi nhuận. Tuy nhiên, dữ liệu chỉ phản ánh mức độ đóng góp về lãi gộp, không cung cấp thông tin về chi phí vận hành, khả năng mở rộng hoặc sự thay đổi theo thời gian. Dữ liệu là mô phỏng và không có thông tin về chi phí hoặc hiệu suất vận hành. Cần admin xem xét thêm để đánh giá tổng thể."
 },
 {
  "id": "U03",
  "question": "Tính tới 30/9/2026 những SKU nào sắp hết mà vẫn đang bán đều?",
  "answer": "Phát hiện:\nCó 67 SKU được theo dõi trong kỳ kết thúc ngày 30/09/2026. Trong số đó, có 1 SKU đã hết hàng (out_of_stock_skus: 1), và 12 SKU có tồn kho thấp (1–2 đơn vị), được liệt kê cụ thể dưới đây.\n\nBằng chứng:\nDanh sách 10 SKU tồn kho thấp nhất (trong tổng 67 SKU):\n- Apple MacBook Air (Late 2020): 0 đơn vị, bán 30 ngày: 2 đơn vị, ngày còn lại: 0\n- Acer Swift Go 14 SFG14-41-R5RB: 1 đơn vị, bán 30 ngày: 1 đơn vị, ngày còn lại: 30\n- MSI Modern 15 B12M: 1 đơn vị, bán 30 ngày: 7 đơn vị, ngày còn lại: 4.3\n- Dell Vostro 15 3510: 1 đơn vị, bán 30 ngày: 1 đơn vị, ngày còn lại: 30\n- Asus TUF Gaming A15 FA506NF: 1 đơn vị, bán 30 ngày: 6 đơn vị, ngày còn lại: 5\n- Lenovo ThinkBook 15 G2 ITL: 1 đơn vị, bán 30 ngày: 0 đơn vị, ngày còn lại: null\n- MSI G255F: 2 đơn vị, bán 30 ngày: 3 đơn vị, ngày còn lại: 20\n- Acer Aspire 3 A315-59-56VC: 2 đơn vị, bán 30 ngày: 3 đơn vị, ngày còn lại: 20\n- Logitech G502 Hero: 2 đơn vị, bán 30 ngày: 3 đơn vị, ngày còn lại: 20\n- Lenovo Legion Slim 5i 16IRH8: 2 đơn vị, bán 30 ngày: 2 đơn vị, ngày còn lại: 30\n\nGợi ý:\nCác SKU có tồn kho thấp (1–2 đơn vị) vẫn đang có doanh số bán trong 30 ngày trước ngày snapshot (sold_30d > 0), ngoại trừ Lenovo ThinkBook 15 G2 ITL (tồn 1) (không có doanh số bán). Tuy nhiên, Apple MacBook Air (Late 2020) đã hết hàng (qty = 0), nên không còn bán. Các SKU còn lại có tồn kho từ 1–2 đơn vị và đang được bán, nhưng mức tồn kho rất thấp, có nguy cơ hết hàng trong thời gian ngắn. Cần xem xét việc điều chỉnh tồn kho hoặc cập nhật dự báo bán hàng.\n\nCaveat:\n- \"sold_30d\" là số bán ròng trong 30 ngày trước ngày snapshot.\n- \"days_left\" là thời gian còn lại để tồn kho được bán hết, tính theo tốc độ bán hàng mỗi ngày. Nếu \"days_left\" là null, thì không có doanh số bán trong 30 ngày.\n- Dữ liệu là trạng thái tại thời điểm snapshot (30/09/2026), không phải dự báo.\n- Không có đề xuất nhập hàng."
 },
 {
  "id": "U04",
  "question": "Doanh thu tháng 1 và tháng 2/2026, dịp Tết, so với tháng 12/2025 thế nào?",
  "answer": "Phát hiện: Doanh thu tháng 12/2025 là 1.474.785.000, tháng 1/2026 là 1.077.004.000, tháng 2/2026 là 609.442.000.\n\nBằng chứng:\n- Báo cáo theo tháng:\n  - 2025-12: 1.474.785.000\n  - 2026-01: 1.077.004.000\n  - 2026-02: 609.442.000\n\nGợi ý: Doanh thu tháng 1 và tháng 2/2026 đều thấp hơn doanh thu tháng 12/2025. Cụ thể, tháng 1/2026 là 1.077.004.000, tháng 2/2026 là 609.442.000. Dịp Tết (tháng 1-2/2026) không có sự phản ứng tăng trưởng doanh thu so với tháng 12/2025, cho thấy nhu cầu tiêu dùng có thể giảm hoặc chưa được kích hoạt trong giai đoạn này. Cần admin xem xét nguyên nhân giảm doanh thu và đánh giá chiến lược marketing dịp Tết."
 },
 {
  "id": "U05",
  "question": "Nhóm khách nào chi tiêu nhiều nhất, họ có quay lại mua thường xuyên không?",
  "answer": "Phát hiện: Nhóm khách chi tiêu nhiều nhất là nhóm cluster 5 với mức chi tiêu trung vị mỗi khách là 40.060.000 VND.\n\nBằng chứng:\n- Cluster 5 có 93 khách, với median_total_spend_per_customer_vnd = 40.060.000 VND, cao nhất trong tất cả các nhóm.\n- Median_orders_per_customer = 4, cho thấy họ mua nhiều lần, có xu hướng quay lại mua thường xuyên.\n- Median_days_since_last_purchase = 46 ngày, tức là khoảng cách từ lần mua cuối đến cuối kỳ là 46 ngày, cho thấy họ không mua quá lâu và có sự quay lại đều đặn.\n\nGợi ý: Nhóm khách cluster 5 có mức chi tiêu cao nhất và tần suất mua hàng cao (4 lần trung vị), cho thấy họ có hành vi mua sắm thường xuyên và có tiềm năng được chăm sóc bằng các chương trình khuyến mãi hoặc cá nhân hóa. Tuy nhiên, do dữ liệu là mô phỏng (scenario_v1) và phân cụm không ổn định theo thời gian (temporal_check), nên không nên gán nhóm khách cố định hay triển khai chiến dịch theo cụm này mà cần admin xem xét thêm."
 },
 {
  "id": "U06",
  "question": "Sắp tựu trường, dữ liệu mua kèm gợi ý nên làm combo nhóm hàng nào?",
  "answer": "Phát hiện:\nCác luật mua kèm được phát hiện trong dữ liệu giao dịch từ 01/10/2025 đến 30/09/2026, với mức hỗ trợ tối thiểu 0.01, mức độ tin cậy tối thiểu 0.15, và mức lift tối thiểu 1.5226. Tổng số giao dịch là 1.405, trong đó có 281 giao dịch chứa nhiều sản phẩm (multi_item_transactions).\n\nBằng chứng:\n- Luật mua kèm:\n  1. [memory] → [motherboard]: hỗ trợ 0.0292, độ tin cậy 0.2181, lift 3.3671, xuất hiện ổn định trong 4 quý.\n  2. [motherboard] → [memory]: hỗ trợ 0.0292, độ tin cậy 0.4505, lift 3.3671, xuất hiện ổn định trong 4 quý.\n  3. [cpu] → [memory]: hỗ trợ 0.0278, độ tin cậy 0.3611, lift 2.6987, xuất hiện ổn định trong 4 quý.\n  4. [memory] → [cpu]: hỗ trợ 0.0278, độ tin cậy 0.2074, lift 2.6987, xuất hiện ổn định trong 4 quý.\n  5. [laptop] → [mouse]: hỗ trợ 0.1231, độ tin cậy 0.3186, lift 1.5226, xuất hiện ổn định trong 4 quý.\n\nGợi ý:\nNên xây dựng combo nhóm hàng dựa trên các cặp sản phẩm có mức lift cao và độ tin cậy đáng kể, đặc biệt là:\n- Combo \"memory + motherboard\" (lift 3.3671) – có mức liên kết rất mạnh, xuất hiện ổn định qua 4 quý.\n- Combo \"cpu + memory\" (lift 2.6987) – cũng có mức liên kết cao, phù hợp với nhu cầu lắp ráp máy tính.\n- Combo \"laptop + mouse\" (lift 1.5226) – có mức liên kết trung bình nhưng phổ biến, phù hợp với nhóm khách mua laptop.\n\nLưu ý: Dữ liệu là mô phỏng (scenario_v1), không đại diện cho hành vi thực tế của khách hàng. Lift là chỉ số liên kết, không phải quan hệ nhân quả hay dự báo doanh thu."
 },
 {
  "id": "U07",
  "question": "Doanh thu tháng 9/2026 có đạt mục tiêu tháng không?",
  "answer": "Phát hiện: Doanh thu tháng 9/2026 là 1.189.908.000, mục tiêu doanh thu cho tháng đó là 1.539.000.000.\n\nBằng chứng:\n- Revenue (doanh thu) tháng 9/2026: 1.189.908.000\n- Revenue target (mục tiêu doanh thu) tháng 9/2026: 1.539.000.000\n- Achieved percent (tỷ lệ đạt mục tiêu): 77.3%\n- Met (có đạt mục tiêu): false\n\nGợi ý: Doanh thu tháng 9/2026 chưa đạt mục tiêu đặt ra (77.3% so với mục tiêu), nên cần xem xét các yếu tố như chiến lược bán hàng, chiết khấu, hoặc điều chỉnh giá để cải thiện hiệu suất trong kỳ tới. Dữ liệu so sánh với kỳ trước (tháng 8/2026) cho thấy doanh thu giảm 16.3%, cho thấy xu hướng tiêu thụ có thể đang suy giảm. Tuy nhiên, không có dữ liệu so sánh với cùng kỳ năm trước (tháng 9/2025), nên không thể đánh giá được biến động theo mùa vụ."
 },
 {
  "id": "U08",
  "question": "Ngày 30/9/2026 danh mục nào đang giữ nhiều hàng tồn nhất, có đáng lo không?",
  "answer": "Phát hiện: Ngày 30/9/2026, danh mục \"internal-hard-drive\" đang giữ nhiều hàng tồn nhất với 50 đơn vị.\n\nBằng chứng:\n- Danh mục \"internal-hard-drive\": 50 đơn vị (nhiều nhất trong tất cả các danh mục).\n- Danh mục \"cpu\": 44 đơn vị.\n- Danh mục \"laptop\": 41 đơn vị.\n- Danh mục \"memory\": 35 đơn vị.\n- Danh mục \"motherboard\": 35 đơn vị.\n- Danh mục \"case\": 27 đơn vị.\n- Danh mục \"video-card\": 27 đơn vị.\n- Danh mục \"monitor\": 20 đơn vị.\n- Danh mục \"power-supply\": 20 đơn vị.\n- Danh mục \"mouse\": 13 đơn vị.\n\nGợi ý: Danh mục \"internal-hard-drive\" có số lượng đơn vị tồn cao nhất (50 đơn vị), tuy nhiên không có thông tin về mức tiêu thụ hoặc dự báo nhu cầu. Việc tồn kho cao có thể gây ảnh hưởng đến dòng tiền hoặc dẫn đến rủi ro mất hàng nếu không có kế hoạch bán hàng rõ ràng. Cần admin xem xét để đánh giá mức độ đáng lo và điều chỉnh chiến lược tồn kho."
 },
 {
  "id": "U09",
  "question": "5 sản phẩm lãi gộp cao nhất 6 tháng đầu năm 2026",
  "answer": "Phát hiện: 5 sản phẩm lãi gộp cao nhất trong 6 tháng đầu năm 2026 được xác định dựa trên chỉ số lãi gộp (gross profit) từ sổ sách tài chính, với dữ liệu được lấy từ nguồn tài liệu tài chính và thông tin chi tiết sản phẩm.\n\nBằng chứng:\n1. Acer Nitro 5 AN515-58-59JP – 62.337.000\n2. MSI Modern 15 B12M – 52.332.000\n3. Asus TUF Gaming A15 FA506NF – 50.647.000\n4. Apple MacBook Air (Late 2020) – 41.936.000\n5. Lenovo LOQ Gaming 15IRH8 – 38.106.000\n\nGợi ý: Các sản phẩm trên có mức lãi gộp cao, phù hợp để ưu tiên trong chiến lược kinh doanh và phân bổ nguồn lực. Tuy nhiên, dữ liệu này chỉ phản ánh hiệu suất tài chính trong giai đoạn khảo sát và không thể khẳng định mối liên hệ nhân quả giữa sản phẩm và doanh thu. Dữ liệu là mô phỏng, không có thông tin về chi phí sản xuất, nhu cầu thị trường hoặc hành vi người tiêu dùng. Cần admin xem xét để đánh giá thêm về khả năng mở rộng hoặc điều chỉnh chiến lược bán hàng."
 },
 {
  "id": "U10",
  "question": "So KPI quý III với quý II năm 2026 giúp tôi",
  "answer": "Phát hiện:\n- Kỳ được hỏi là quý III năm 2026 (từ 2026-07-01 đến trước 2026-10-01), kỳ liền trước là quý II năm 2026 (từ 2026-03-31 đến trước 2026-07-01).\n- So sánh doanh thu giữa quý III và quý II năm 2026 cho thấy tăng trưởng 18,8% (tính theo kỳ so sánh).\n- Lợi nhuận gộp tăng 12,0% so với quý II.\n- Số đơn hàng tăng 19,3% so với quý II.\n- Doanh thu quý III đạt 3.641.508.000 VNĐ, đạt 77,5% mục tiêu quý (mục tiêu tổng doanh thu quý III là 4.698.000.000 VNĐ), chưa đạt mục tiêu.\n- Lợi nhuận gộp quý III là 502.202.000 VNĐ.\n- Tỷ lệ trả lại đơn hàng (return unit rate) là 1,69% (giảm so với quý II là 2,05%).\n\nBằng chứng:\n- Doanh thu quý III: 3.641.508.000 VNĐ\n- Doanh thu quý II: 3.066.310.000 VNĐ\n- Lợi nhuận gộp quý III: 502.202.000 VNĐ\n- Lợi nhuận gộp quý II: 448.245.000 VNĐ\n- Số đơn hàng quý III: 395\n- Số đơn hàng quý II: 331\n- Tỷ lệ trả lại đơn hàng quý III: 1,69%\n- Tỷ lệ trả lại đơn hàng quý II: 2,05%\n- Mục tiêu doanh thu quý III: 4.698.000.000 VNĐ\n- Phần trăm đạt mục tiêu: 77,5%\n- Công thức so sánh: (kỳ được hỏi - kỳ so sánh) / kỳ so sánh * 100, làm tròn 1 chữ số\n\nGợi ý:\n- Doanh thu quý III tăng so với quý II nhưng vẫn chưa đạt mục tiêu quý (77,5%), cần đánh giá nguyên nhân và điều chỉnh chiến lược bán hàng.\n- Tỷ lệ trả lại đơn hàng giảm từ 2,05% xuống 1,69%, cho thấy cải thiện trong chất lượng sản phẩm hoặc trải nghiệm khách hàng.\n- Số đơn hàng tăng 19,3% cho thấy nhu cầu thị trường đang tăng, nhưng cần kiểm tra tính bền vững của xu hướng này.\n- Không có dữ liệu cho cùng kỳ năm trước (tháng 7-10 năm 2025), nên không thể so sánh với kỳ trước.\n- So sánh chỉ dựa trên số ngày lịch bằng nhau, chưa hiệu chỉnh mùa vụ.\n- Cần admin xem xét để xác minh liệu có yếu tố mùa vụ hoặc thay đổi chiến lược ảnh hưởng đến kết quả."
 },
 {
  "id": "U11",
  "question": "Tỷ lệ hàng bị trả lại của shop đang ở mức nào?",
  "answer": "Phát hiện: Tỷ lệ hàng bị trả lại (return unit rate) trong kỳ từ 2025-10-01 đến trước 2026-10-01 là 1.81%.\n\nBằng chứng: Báo cáo tổng hợp cho kỳ 2025-10-01 đến trước 2026-10-01 ghi nhận \"return_unit_rate\": 1.81.\n\nGợi ý: Dữ liệu không có kỳ so sánh (kỳ liền trước và cùng kỳ năm trước đều không có dữ liệu), do đó không thể so sánh xu hướng thay đổi. Tỷ lệ này là giá trị hiện tại, cần admin xem xét thêm nếu muốn đánh giá biến động theo thời gian."
 },
 {
  "id": "U12",
  "question": "Vẽ doanh thu laptop từng tháng năm 2026 đến hết tháng 9",
  "answer": "Phát hiện: Đã vẽ biểu đồ doanh thu laptop theo từng tháng từ tháng 1 đến tháng 9 năm 2026.\n\nBằng chứng:\n- Tháng 1: 687.481.000\n- Tháng 2: 403.980.000\n- Tháng 3: 801.200.000\n- Tháng 4: 591.800.000\n- Tháng 5: 777.900.000\n- Tháng 6: 546.000.000\n- Tháng 7: 728.300.000\n- Tháng 8: 932.500.000\n- Tháng 9: 744.368.000\n\nGợi ý: Doanh thu cao nhất đạt ở tháng 8 (932.500.000), thấp nhất ở tháng 2 (403.980.000). Dữ liệu được cung cấp đầy đủ từ tháng 1 đến tháng 9 năm 2026, không có thiếu dữ liệu. Không có mục tiêu doanh thu được đề cập. Dữ liệu mô tả doanh thu theo tháng, không có thông tin về phân loại sản phẩm hoặc khu vực."
 },
 {
  "id": "U13",
  "question": "Tháng 10/2026 tôi nên nhập thêm mặt hàng gì?",
  "answer": "Phát hiện:\n- Tồn kho được cập nhật vào ngày 30/09/2026, với tổng số mặt hàng (SKU) là 67.\n- Có 12 SKU nằm trong mức tồn kho thấp (1–2 đơn vị), trong đó 1 SKU đã hết hàng (qty = 0).\n- Giá trị tổng tồn kho là 1.654.450.000 VND.\n- 10 SKU tồn thấp nhất được liệt kê cụ thể, bao gồm:\n  - Apple MacBook Air (Late 2020): 0 đơn vị, bán 2 lần trong 30 ngày, ngày còn lại: 0\n  - Acer Swift Go 14 SFG14-41-R5RB: 1 đơn vị, bán 1 lần, ngày còn lại: 30\n  - MSI Modern 15 B12M: 1 đơn vị, bán 7 lần, ngày còn lại: 4.3\n  - Dell Vostro 15 3510: 1 đơn vị, bán 1 lần, ngày còn lại: 30\n  - Asus TUF Gaming A15 FA506NF: 1 đơn vị, bán 6 lần, ngày còn lại: 5\n  - Lenovo ThinkBook 15 G2 ITL: 1 đơn vị, bán 0 lần, ngày còn lại: null\n  - MSI G255F: 2 đơn vị, bán 3 lần, ngày còn lại: 20\n  - Acer Aspire 3 A315-59-56VC: 2 đơn vị, bán 3 lần, ngày còn lại: 20\n  - Logitech G502 Hero: 2 đơn vị, bán 3 lần, ngày còn lại: 20\n  - Lenovo Legion Slim 5i 16IRH8: 2 đơn vị, bán 2 lần, ngày còn lại: 30\n\nBằng chứng:\n- Số lượng SKU tồn thấp (1–2 đơn vị): 12\n- Số SKU hết hàng: 1 (Apple MacBook Air (Late 2020) (tồn 0))\n- Các SKU có tồn kho thấp nhất được liệt kê đầy đủ như trên\n- Dữ liệu tồn kho được cập nhật tại ngày snapshot 30/09/2026\n- Chỉ số \"sold_30d\" là số bán ròng trong 30 ngày trước ngày snapshot\n- Chỉ số \"days_left\" là số ngày tồn kho còn lại, hoặc tốc độ bán hàng (đơn vị/ngày), null nếu không bán\n\nGợi ý:\nKhông có dữ liệu về nhu cầu, hành vi mua hàng hoặc phân tích xu hướng để đề xuất mặt hàng nên nhập thêm. Dữ liệu hiện có chỉ phản ánh tình trạng tồn kho và mức độ bán hàng trong 30 ngày gần nhất.\nCác mặt hàng được liệt kê là tồn kho thấp hoặc hết hàng, nhưng không có thông tin về mức độ nhu cầu, tần suất mua, hoặc hành vi khách hàng để xác định mặt hàng nào nên được nhập thêm.\nDo đó, không thể đưa ra gợi ý chính xác về mặt hàng nên nhập thêm trong tháng 10/2026.\nCần admin xem xét thêm dữ liệu về hành vi mua hàng, phân tích nhu cầu theo nhóm khách hoặc xu hướng thị trường để đưa ra quyết định."
 },
 {
  "id": "U14",
  "question": "Doanh thu kênh social và website 6 tháng gần nhất khác nhau ra sao?",
  "answer": "Phát hiện: Doanh thu từ các kênh store, website và social trong kỳ từ 2026-04-01 đến trước 2026-10-01 có sự chênh lệch rõ rệt về tỷ lệ phần trăm và giá trị tuyệt đối.\n\nBằng chứng:\n- Doanh thu kênh store: 3.485.538.000\n- Doanh thu kênh website: 2.234.052.000\n- Doanh thu kênh social: 933.918.000\n\nTổng doanh thu toàn bộ kênh: 6.653.508.000\nPhân bổ theo tỷ lệ phần trăm:\n- Store: 52,4%\n- Website: 33,6%\n- Social: 14,0%\n\nGợi ý: Kênh store chiếm tỷ lệ lớn nhất (52,4%) so với website (33,6%) và social (14,0%), cho thấy kênh store đóng góp chủ đạo trong doanh thu. Kênh social có mức doanh thu thấp nhất, chỉ chiếm 14,0% tổng doanh thu. Việc chênh lệch này có thể phản ánh sự khác biệt về hiệu quả truyền thông, trải nghiệm người dùng hoặc quy mô hoạt động giữa các kênh. Cần phân tích thêm về hành vi người dùng và chi phí vận hành để đánh giá hiệu suất từng kênh. Dữ liệu này được thu thập trong kỳ từ 2026-04-01 đến trước 2026-10-01 và không có thông tin về năm cụ thể."
 },
 {
  "id": "U15",
  "question": "Tóm tắt tình hình kinh doanh tháng 8/2026 trong vài ý chính",
  "answer": "Phát hiện:\n- Doanh thu tháng 8/2026 là 1.427.320.000 đồng, đạt 80,1% mục tiêu đặt ra (mục tiêu: 1.782.000.000 đồng), chưa đạt mục tiêu.\n- Lợi nhuận gộp là 187.149.000 đồng, tăng 37,7% so với tháng 7/2026.\n- Tổng số đơn hàng là 163, giá trị trung bình mỗi đơn hàng là 8.756.564,42 đồng, giảm so với tháng 7 (10.141.386,14 đồng).\n- Số lượng đơn hàng tăng 61,4% so với tháng trước.\n- Tỷ lệ trả hàng là 2,04%, tăng so với tháng 7 (1,63%).\n- Số lượng đơn vị còn lại (net units) là 192, tăng so với tháng 7 (121).\n\nBằng chứng:\n- Doanh thu: 1.427.320.000 đồng\n- Lợi nhuận gộp: 187.149.000 đồng\n- Số đơn hàng: 163\n- Giá trị trung bình đơn hàng: 8.756.564,42 đồng\n- Tỷ lệ trả hàng: 2,04%\n- Số đơn vị còn lại: 192\n- Mục tiêu doanh thu: 1.782.000.000 đồng\n- Tỷ lệ đạt mục tiêu: 80,1%\n- So sánh với tháng 7: doanh thu tăng 39,3%, lợi nhuận gộp tăng 37,7%, số đơn hàng tăng 61,4%\n- So sánh với cùng kỳ năm trước: không có dữ liệu\n\nGợi ý:\n- Doanh thu chưa đạt mục tiêu, cần xem xét nguyên nhân (có thể do giảm giá trị đơn hàng trung bình hoặc tỷ lệ trả hàng tăng).\n- Mặc dù số đơn hàng tăng mạnh, nhưng giá trị trung bình đơn hàng giảm, cho thấy có thể có sự thay đổi trong cấu trúc đơn hàng hoặc giảm giá trị trung bình mỗi đơn.\n- Tỷ lệ trả hàng tăng, cần kiểm tra nguyên nhân (chất lượng sản phẩm, trải nghiệm khách hàng, hoặc sai sót trong vận chuyển).\n- Không có dữ liệu so sánh với cùng kỳ năm trước, nên không thể đánh giá xu hướng dài hạn.\n- Cần admin xem xét thêm về nguyên nhân giảm giá trị trung bình đơn hàng và tăng tỷ lệ trả hàng."
 }
];

function createUsefulnessForm() {
  const form = FormApp.create('Phiếu chấm trợ lý phân tích admin – TechStore');
  form.setDescription(DESCRIPTION.join('\n'));
  form.setCollectEmail(false);
  form.setProgressBar(true);
  form.setShowLinkToRespondAgain(false);

  form.addMultipleChoiceItem()
    .setTitle('Vai trò của anh/chị')
    .setChoiceValues(['Chủ shop / quản lý', 'Nhân viên bán hàng', 'Người làm IT / dữ liệu', 'Khác'])
    .setRequired(true);

  const scales = [
    ['Đúng trọng tâm', 'Lan man / lạc đề', 'Đúng điều được hỏi'],
    ['Rõ ràng', 'Khó đọc', 'Rất dễ đọc'],
    ['Gợi ý dùng được', 'Không dùng được', 'Dùng được ngay'],
  ];
  CASES.forEach(function (c, i) {
    form.addPageBreakItem()
      .setTitle('Câu ' + (i + 1) + '/' + CASES.length + ' (' + c.id + ')')
      .setHelpText('CÂU HỎI: ' + c.question);
    form.addSectionHeaderItem()
      .setTitle('Câu trả lời của trợ lý')
      .setHelpText(c.answer);
    scales.forEach(function (s) {
      form.addScaleItem()
        .setTitle(c.id + ' – ' + s[0])
        .setBounds(1, 5)
        .setLabels(s[1], s[2])
        .setRequired(true);
    });
    form.addMultipleChoiceItem()
      .setTitle(c.id + ' – Anh/chị có dùng câu trả lời này để ra quyết định không?')
      .setChoiceValues(['Có', 'Không'])
      .setRequired(true);
    form.addParagraphTextItem()
      .setTitle(c.id + ' – Góp ý (không bắt buộc)');
  });

  const sheet = SpreadsheetApp.create('Kết quả phiếu chấm trợ lý admin – TechStore');
  form.setDestination(FormApp.DestinationType.SPREADSHEET, sheet.getId());

  Logger.log('Link gửi người chấm: ' + form.getPublishedUrl());
  Logger.log('Link sửa phiếu: ' + form.getEditUrl());
  Logger.log('Bảng kết quả: ' + sheet.getUrl());
}
