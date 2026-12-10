<!-- trang-bia -->
TRƯỜNG: [Tên trường]
KHOA: [Tên khoa]

BÁO CÁO MÔN HỌC
KHO DỮ LIỆU VÀ KHAI PHÁ DỮ LIỆU

ĐỀ TÀI:
TRỢ LÝ HỎI ĐÁP VÀ PHÂN TÍCH DỮ LIỆU BÁN HÀNG TECHSTORE
TRUY VẤN SQL CÓ KIỂM SOÁT VÀ KHAI PHÁ GIAO DỊCH
Bản cập nhật ngày 10 tháng 12 năm 2026

Giảng viên hướng dẫn:
Sinh viên thực hiện:
Lớp:

Năm 2026
<!-- het-trang-bia -->

# MỤC LỤC

<!-- muc-luc -->
- Danh mục từ viết tắt và thuật ngữ
- Lời mở đầu
- Chương 1. Tổng quan về kho dữ liệu và phương pháp khai phá dữ liệu
- Chương 2. Các phương pháp khai phá dữ liệu cùng nhánh với đề tài
- Chương 3. Xây dựng ứng dụng chatbot TechStore
- Kết luận
- Tài liệu tham khảo
- Phụ lục
<!-- het-muc-luc -->

# DANH MỤC TỪ VIẾT TẮT VÀ THUẬT NGỮ

Bảng dưới đây giải thích các từ chuyên môn dùng trong báo cáo. Khi một từ xuất hiện lần đầu trong bài, báo cáo cũng giải thích ngắn ngay tại chỗ.

*Bảng 0.1. Từ viết tắt và thuật ngữ*

| Thuật ngữ | Viết đầy đủ | Giải thích dễ hiểu |
|---|---|---|
| CSDL | Cơ sở dữ liệu | Nơi lưu dữ liệu có cấu trúc, ví dụ các bảng đơn hàng, khách hàng. |
| OLTP | Online Transaction Processing | Hệ thống ghi giao dịch hằng ngày: tạo đơn, trừ kho, thanh toán. Ưu tiên ghi nhanh, đúng. |
| OLAP | Online Analytical Processing | Hệ thống phân tích: cộng dồn, so sánh, cắt lát dữ liệu lớn để ra báo cáo. Ưu tiên đọc nhanh. |
| DW | Data Warehouse (kho dữ liệu) | Nơi gom dữ liệu từ nhiều nguồn, làm sạch, giữ lịch sử, dùng để phân tích. |
| Data mart | Kho dữ liệu chủ đề | Một phần nhỏ của kho, phục vụ một phòng ban (bán hàng, kho, tài chính). |
| ETL | Extract – Transform – Load | Ba bước đưa dữ liệu vào kho: lấy ra, biến đổi cho sạch và thống nhất, nạp vào. |
| Fact table | Bảng sự kiện | Bảng ghi các con số đo được của nghiệp vụ, ví dụ số lượng bán, doanh thu. |
| Dimension table | Bảng chiều | Bảng mô tả ngữ cảnh của con số: ngày nào, sản phẩm gì, khách nào. |
| Grain | Độ mịn | Một dòng trong bảng sự kiện biểu diễn điều gì, ví dụ "một dòng = một sản phẩm trong một đơn". |
| Degenerate dimension | Chiều suy biến | Mã (ví dụ mã đơn hàng) nằm luôn trong bảng sự kiện, không cần bảng chiều riêng vì không có thuộc tính mô tả nào khác. |
| ROLAP / MOLAP / HOLAP | Relational / Multidimensional / Hybrid OLAP | Ba kiểu máy chủ OLAP: tính trên bảng quan hệ, tính trên khối dữ liệu dựng sẵn, hoặc kết hợp cả hai. |
| Medallion | Kiến trúc ba tầng đồng – bạc – vàng | Cách chia tầng dữ liệu: thô (bronze), đã kiểm tra (silver), đã tổng hợp để dùng (gold). |
| Support / Confidence / Lift | Độ hỗ trợ / độ tin cậy / độ nâng | Ba con số đo một luật kết hợp "mua A thì mua B": hay gặp đến đâu, chắc đến đâu, hơn ngẫu nhiên bao nhiêu lần. |
| Text-to-SQL | — | Hỏi bằng ngôn ngữ tự nhiên, máy tự viết câu SQL để lấy số liệu. |
| KDD | Knowledge Discovery in Databases | Toàn bộ quá trình đi từ dữ liệu thô đến tri thức dùng được. Khai phá dữ liệu là một bước trong đó. |
| CRISP-DM | Cross-Industry Standard Process for Data Mining | Quy trình chuẩn 6 giai đoạn để làm một dự án khai phá dữ liệu. |
| Khai phá văn bản | Text mining | Khai phá dữ liệu trên văn bản tự nhiên (câu hỏi, bài viết). |
| Truy xuất thông tin | Information Retrieval (IR) | Bài toán tìm ra tài liệu liên quan nhất với một câu hỏi, giống máy tìm kiếm. |
| Token | Đơn vị từ | Mảnh nhỏ nhất máy xử lý: một từ, một âm tiết hoặc một mảnh từ. |
| Chunking | Chia đoạn | Cắt tài liệu dài thành các đoạn ngắn để tìm kiếm và đưa vào mô hình. |
| TF-IDF | Term Frequency – Inverse Document Frequency | Cách cho điểm một từ: xuất hiện nhiều trong tài liệu này nhưng hiếm ở tài liệu khác thì điểm cao. |
| BM25 | Best Matching 25 | Công thức chấm điểm tài liệu theo từ khóa, cải tiến từ TF-IDF, dùng trong nhiều máy tìm kiếm. |
| Embedding | Vector nhúng | Dãy số (ví dụ 768 số) biểu diễn nghĩa của một câu. Hai câu cùng nghĩa có vector gần nhau. |
| Cosine | Độ tương tự cosine | Đo góc giữa hai vector. Góc càng nhỏ thì hai câu càng giống nghĩa. Giá trị từ −1 đến 1. |
| RRF | Reciprocal Rank Fusion | Cách trộn nhiều bảng xếp hạng thành một, chỉ dựa trên thứ hạng. |
| RAG | Retrieval-Augmented Generation | Mô hình ngôn ngữ trả lời dựa trên tài liệu tìm được, thay vì trả lời theo trí nhớ. |
| LLM | Large Language Model | Mô hình ngôn ngữ lớn, ví dụ Qwen, GPT. Đọc và sinh văn bản. |
| Fine-tune | Tinh chỉnh | Huấn luyện thêm một mô hình có sẵn trên dữ liệu riêng để nó làm tốt một việc cụ thể. |
| LoRA | Low-Rank Adaptation | Cách tinh chỉnh tiết kiệm: giữ nguyên mô hình gốc, chỉ học thêm hai ma trận nhỏ. |
| Router | Bộ định tuyến | Phần của chatbot quyết định câu hỏi đi đường nào: trả lời, hỏi lại, từ chối… |
| Intent | Ý định | Mục đích của câu hỏi, ví dụ "hỏi bảo hành", "muốn đặt hàng". |
| kNN | k-Nearest Neighbors | Thuật toán phân lớp: xem k điểm gần nhất thuộc nhãn nào nhiều nhất. |
| SVM | Support Vector Machine | Thuật toán phân lớp: tìm đường ranh giới cách xa hai nhóm nhất. |
| Precision | Độ chính xác | Trong các kết quả máy trả về, bao nhiêu phần đúng. |
| Recall | Độ phủ | Trong các kết quả đúng có thật, máy tìm được bao nhiêu phần. |
| F1 | F1-score | Trung bình điều hòa của precision và recall, một con số tóm tắt cả hai. |
| Macro-F1 / Micro-F1 | — | Macro-F1: tính F1 riêng từng nhãn rồi lấy trung bình, nhãn hiếm được tính ngang nhãn phổ biến. Micro-F1: gộp mọi câu rồi mới tính, nên nghiêng về nhãn phổ biến. |
| Hit@k | Success@k | Tỉ lệ câu hỏi có ít nhất một kết quả đúng trong k kết quả đầu. |
| MRR | Mean Reciprocal Rank | Trung bình của 1/hạng của kết quả đúng đầu tiên. Kết quả đúng càng lên đầu thì càng cao. |
| Train / dev / test | Tập huấn luyện / kiểm định / kiểm tra | Ba phần dữ liệu tách riêng: để học, để chỉnh, để chấm điểm cuối. |
| Rò rỉ dữ liệu | Data leakage | Lỗi để dữ liệu dùng chấm điểm lọt vào lúc học, làm điểm cao giả. |
| SQL | Structured Query Language | Ngôn ngữ truy vấn cơ sở dữ liệu quan hệ. |
| API | Application Programming Interface | Cổng để chương trình này gọi chương trình khác, ví dụ web gọi dịch vụ AI. |
| GPU | Graphics Processing Unit | Card đồ họa, tính song song nhanh, dùng để chạy và huấn luyện mô hình. |
| GGUF | — | Định dạng file nén model để chạy bằng Ollama hoặc llama.cpp. |
| Ollama | — | Phần mềm chạy mô hình ngôn ngữ trên máy riêng. |
| FIFO | First In, First Out | Cách tính giá vốn: hàng nhập trước thì xuất trước. |
| RFM | Recency – Frequency – Monetary | Ba con số mô tả hành vi mua của một khách: mua gần nhất cách bao lâu, mua bao nhiêu lần, chi bao nhiêu tiền. |
| K-Means | — | Thuật toán phân cụm: chia dữ liệu thành K nhóm, mỗi nhóm có một tâm là trung bình các điểm trong nhóm. |
| Silhouette | Hệ số silhouette | Đo một điểm nằm gọn trong cụm của nó đến đâu so với cụm gần nhất khác; từ −1 đến 1, càng lớn càng tách bạch. |
| ARI | Adjusted Rand Index | Đo hai cách chia cụm giống nhau đến đâu: 1 là giống hệt, gần 0 là không hơn chia ngẫu nhiên. |
| Apriori / FP-Growth | — | Hai thuật toán tìm tập mặt hàng hay mua cùng nhau: Apriori sinh ứng viên theo từng mức, FP-Growth dùng cây FP và không sinh ứng viên. |
| LangGraph | — | Thư viện dựng tác tử (agent) dạng đồ thị các bước; trợ lý admin dùng nó để định tuyến, gọi công cụ và tóm tắt. |
| ngrok | — | Dịch vụ tạo đường hầm (tunnel) để máy chủ trên Render gọi được vào dịch vụ AI chạy trên máy cá nhân. |

# LỜI MỞ ĐẦU

## Lý do chọn đề tài

Cửa hàng bán máy tính và linh kiện nhận rất nhiều câu hỏi lặp lại: máy này RAM bao nhiêu, bảo hành mấy tháng, trả góp thế nào, tầm 20 triệu nên mua máy nào. Người quản lý cửa hàng cũng thường hỏi các câu về số liệu: doanh thu tháng này, lãi gộp quý trước, mặt hàng nào bán chạy. Trả lời tay mất thời gian, còn trả lời sai thì mất khách hoặc ra quyết định sai.

Chatbot dùng mô hình ngôn ngữ lớn (LLM) trả lời rất trôi chảy, nhưng có một nhược điểm lớn: **nó có thể "bịa"**. Nghĩa là nó nói ra một con số hoặc một chính sách nghe rất hợp lý nhưng không có trong dữ liệu của cửa hàng. Với một cửa hàng thật, một câu bịa về giá hoặc bảo hành gây hại nhiều hơn một câu "tôi chưa có thông tin".

Vì vậy đề tài chọn hướng **lấy dữ liệu làm gốc**: hệ thống tra tài liệu hoặc bảng số liệu của cửa hàng trước khi trả lời và lưu dấu vết nguồn để kiểm tra. Ở API web khách hiện tại, tên tài liệu và đoạn trích chưa được gửi ra giao diện; đây vẫn là phần cần hoàn thiện nếu muốn khách tự đối chiếu nguồn. Đây đúng là chỗ môn Kho dữ liệu và Khai phá dữ liệu đi vào: phải tổ chức dữ liệu cho tốt (kho dữ liệu), rồi dùng thuật toán khai phá văn bản để tìm đúng đoạn dữ liệu cho từng câu hỏi (truy xuất thông tin) và hiểu câu hỏi muốn gì (phân lớp ý định).

## Mục tiêu

1. Mô hình hóa dữ liệu đơn hàng, sản phẩm, khách hàng, doanh thu, giá vốn và tồn kho; xây quy trình kiểm tra, chuẩn hóa và đối soát có nguồn.
2. Phân tích doanh thu theo thời gian và thực nghiệm RFM/K-Means, luật kết hợp Apriori trên snapshot mô phỏng; nêu rõ tham số và giới hạn.
3. Thiết kế trợ lý hỏi đáp qua SQL tham số và RAG; so sánh với Text-to-SQL có kiểm soát (đã đo trên cùng bộ câu hỏi) và phân tích Pandas Agent (chưa cài đặt), không đồng nhất các kiến trúc.
4. Kiểm soát sai số, quyền và câu ngoài phạm vi; mọi con số phải có phép tính từ dữ liệu cùng kỳ và phiên bản, không để LLM tự suy đoán.
5. Đánh giá riêng số liệu, căn cứ/hữu ích của gợi ý, độ trễ và bảo mật; phân biệt thí nghiệm đã chạy với kế hoạch chưa triển khai.

## Phạm vi

- Dữ liệu: 67 sản phẩm (48 linh kiện, 19 laptop) lấy thông số từ bộ dữ liệu công khai; dữ liệu bán hàng một năm (10/2025 – 9/2026) là **dữ liệu mô phỏng**, không phải số của cửa hàng thật. Nguồn ghi đầy đủ ở mục 3.2.1 và Phụ lục A.
- Ngôn ngữ: tiếng Việt.
- Người dùng: khách mua (hỏi sản phẩm, chính sách) và quản trị viên (hỏi số liệu kinh doanh).
- Không làm: thanh toán, đặt hàng hay hủy đơn qua chat. Chatbot chỉ đọc: giá lấy từ cơ sở dữ liệu, tình trạng còn hàng lấy theo tồn kho mà trang web đang hiển thị, trạng thái đơn tra qua API tra cứu đơn của web.

## Phương pháp thực hiện

- Nghiên cứu tài liệu: sách giáo trình, bài báo gốc của từng thuật toán, tài liệu kỹ thuật (danh sách ở phần Tài liệu tham khảo).
- Thực nghiệm: cài đặt bằng Python, huấn luyện trên GPU miễn phí của Kaggle, đo bằng hơn 1.500 câu hỏi chia thành nhiều bộ. Chatbot khách hàng chạy với temperature = 0 (luôn chọn từ có xác suất cao nhất; trợ lý admin dùng 0,1, xem mục 2.8.3) và mỗi bản chạy hai lần để phát hiện các câu còn dao động.

## Bố cục báo cáo

- **Chương 1** trình bày tổng quan về kho dữ liệu và khai phá dữ liệu.
- **Chương 2** trình bày các thuật toán cùng nhánh với đề tài, có ví dụ tính tay: nhánh khai phá văn bản – truy xuất thông tin – phân lớp cho chatbot, và nhánh khai phá giao dịch (xu hướng, phân cụm K-Means, luật kết hợp Apriori/FP-Growth) cho trợ lý quản trị.
- **Chương 3** xây dựng ứng dụng theo bốn phần: các thuật toán sử dụng, cách áp dụng vào bài toán của cửa hàng, thiết kế chương trình và kết quả cài đặt.
- Cuối báo cáo là kết luận, tài liệu tham khảo và phụ lục.

# CHƯƠNG 1. TỔNG QUAN VỀ KHO DỮ LIỆU VÀ PHƯƠNG PHÁP KHAI PHÁ DỮ LIỆU

## 1.1. Dữ liệu, thông tin và tri thức

Ba khái niệm này hay bị dùng lẫn, nhưng chúng là ba mức khác nhau:

- **Dữ liệu (data)** là các con số, ký hiệu thô, chưa có ý nghĩa nếu đứng một mình. Ví dụ: một dòng `2026-03-07, 2243d61c…, 1, 14500000` trong bảng đơn hàng của `shop.sqlite`.
- **Thông tin (information)** là dữ liệu đã được đặt vào ngữ cảnh. Ví dụ: "Ngày 7/3/2026 cửa hàng bán 1 chiếc MSI Modern 15 B12M, thu 14.500.000 đồng."
- **Tri thức (knowledge)** là quy luật rút ra từ nhiều thông tin, dùng để ra quyết định. Ví dụ: "Doanh thu thấp nhất năm rơi vào tháng 2/2026, dịp Tết (609.442.000 đồng); nên xem lại kế hoạch nhập hàng và khuyến mãi trước Tết." Câu này là một gợi ý rút từ dữ liệu mô phỏng một năm, chưa phải quy luật đã kiểm chứng qua nhiều năm.

Kho dữ liệu lo việc biến **dữ liệu** thành **thông tin** sạch, thống nhất. Khai phá dữ liệu lo việc đi từ **thông tin** đến **tri thức**.

Hình 1.1 xếp ba mức thành một tháp, kèm ví dụ của cửa hàng ở từng mức.

![Hình 1.1. Từ dữ liệu đến thông tin và tri thức, ví dụ trên dữ liệu bán hàng](hinh/h1_6_dikw.png)

## 1.2. Kho dữ liệu

### 1.2.1. Khái niệm

Định nghĩa được dùng nhiều nhất là của W. H. Inmon, người được gọi là "cha đẻ của kho dữ liệu" [3]:

> **Định nghĩa (Inmon):** Kho dữ liệu là một tập dữ liệu **hướng chủ đề, tích hợp, gắn với thời gian và không thay đổi**, dùng để hỗ trợ quá trình ra quyết định của nhà quản lý.

Bốn đặc điểm trong định nghĩa được hiểu như sau:

1. **Hướng chủ đề (subject-oriented):** dữ liệu được sắp theo chủ đề kinh doanh (bán hàng, khách hàng, tồn kho), không sắp theo từng phần mềm. Phần mềm bán hàng, phần mềm kho, file Excel kế toán có thể khác nhau, nhưng trong kho dữ liệu chúng gom về chung một chủ đề "bán hàng".
2. **Tích hợp (integrated):** dữ liệu từ nhiều nguồn được thống nhất về cách ghi. Ví dụ nguồn A ghi giới tính là "Nam/Nữ", nguồn B ghi "M/F", nguồn C ghi "1/0"; vào kho thì phải về một kiểu. Đơn vị tiền, định dạng ngày, mã sản phẩm cũng phải thống nhất.
3. **Gắn với thời gian (time-variant):** mỗi dòng dữ liệu đều có mốc thời gian, và kho giữ lịch sử nhiều năm. CSDL giao dịch thường chỉ giữ trạng thái hiện tại (tồn kho hôm nay), còn kho giữ cả tồn kho của từng ngày trong quá khứ.
4. **Không thay đổi (non-volatile):** dữ liệu vào kho rồi thì chỉ đọc và thêm mới, không sửa hay xóa từng dòng như CSDL giao dịch. Nhờ vậy báo cáo chạy hôm nay và chạy lại sau một tháng cho cùng kết quả.

Ralph Kimball đưa ra một cách nhìn thực tế hơn: kho dữ liệu là **"bản sao dữ liệu giao dịch được tổ chức riêng để truy vấn và phân tích"** [4]. Hai định nghĩa không mâu thuẫn mà nhấn mạnh hai mặt khác nhau: Inmon nhấn mạnh tính chất của dữ liệu, Kimball nhấn mạnh cách dùng.

### 1.2.2. Vì sao cần kho dữ liệu: OLTP và OLAP

Cửa hàng đã có CSDL bán hàng, vậy tại sao không phân tích thẳng trên đó? Vì hai loại công việc này có yêu cầu ngược nhau.

*Bảng 1.1. So sánh hệ thống giao dịch (OLTP) và hệ thống phân tích (OLAP)*

| Tiêu chí | OLTP (CSDL giao dịch) | OLAP (kho dữ liệu) |
|---|---|---|
| Mục đích | Ghi nhận nghiệp vụ hằng ngày | Phân tích, báo cáo, ra quyết định |
| Người dùng | Nhân viên bán hàng, thu ngân | Quản lý, nhà phân tích |
| Thao tác chính | Thêm, sửa, xóa từng dòng | Đọc, cộng dồn hàng triệu dòng |
| Dữ liệu | Hiện tại, chi tiết | Lịch sử nhiều năm, đã tổng hợp |
| Thiết kế bảng | Chuẩn hóa cao (3NF) để tránh trùng | Phi chuẩn hóa (lược đồ hình sao) để đọc nhanh |
| Câu truy vấn | Ngắn, biết trước ("đơn số 123") | Phức tạp, thay đổi ("doanh thu laptop theo quý, theo kênh") |
| Ưu tiên | Ghi nhanh, không mất giao dịch | Đọc nhanh, số liệu nhất quán |

Nếu chạy một câu phân tích nặng ngay trên CSDL giao dịch, câu đó có thể khóa bảng và làm chậm việc bán hàng. Ngoài ra dữ liệu giao dịch thường nằm rải rác ở nhiều hệ thống khác nhau, không cái nào có đủ bức tranh. Kho dữ liệu giải quyết cả hai: tách việc phân tích ra chỗ riêng, và gom mọi nguồn về một chỗ.

Hình 1.2 đặt hai loại hệ thống cạnh nhau, nối bằng bước ETL chạy theo lịch.

![Hình 1.2. OLTP ghi từng giao dịch; ETL đưa dữ liệu sang kho để OLAP đọc và cộng dồn](hinh/h1_7_oltp_olap.png)

### 1.2.3. Kiến trúc kho dữ liệu

![Hình 1.3. Kiến trúc kho dữ liệu nhiều tầng](hinh/h1_1_kien_truc_kho_du_lieu.png)

Một kho dữ liệu điển hình có các tầng sau (Hình 1.3):

1. **Tầng nguồn:** CSDL bán hàng, file Excel/CSV, dữ liệu từ web hoặc API của đối tác, nhật ký (log) truy cập website.
2. **Tầng ETL** (trích xuất – biến đổi – nạp):
   - *Trích xuất (Extract):* lấy dữ liệu ra khỏi nguồn, thường theo lịch (mỗi đêm, mỗi giờ). Có thể lấy toàn bộ hoặc chỉ phần thay đổi kể từ lần trước.
   - *Biến đổi (Transform):* làm sạch (bỏ trùng, sửa lỗi), thống nhất mã và đơn vị, tính các cột mới (doanh thu = số lượng × đơn giá − giảm giá), nối dữ liệu từ nhiều nguồn.
   - *Nạp (Load):* ghi vào kho. Nạp lần đầu là nạp toàn bộ, các lần sau thường chỉ nạp thêm phần mới.
3. **Vùng tạm (staging area):** nơi để dữ liệu thô vừa lấy về trước khi biến đổi. Có vùng tạm thì khi biến đổi lỗi, ta chạy lại từ đây mà không phải lấy lại từ nguồn.
4. **Kho dữ liệu trung tâm:** dữ liệu đã sạch, tích hợp, có lịch sử.
5. **Data mart:** các kho nhỏ theo phòng ban (bán hàng, kho, tài chính), tách ra từ kho trung tâm cho gọn và nhanh.
6. **Tầng khai thác:** báo cáo, công cụ BI (Business Intelligence), phân tích OLAP, khai phá dữ liệu, và ngày nay cả chatbot hỏi đáp.
7. **Siêu dữ liệu (metadata):** "dữ liệu về dữ liệu", ghi bảng nào lấy từ nguồn nào, cập nhật lúc nào, cột nào nghĩa là gì. Thiếu siêu dữ liệu thì người dùng không biết tin số liệu đến đâu.

> **Điểm kỹ thuật – ETL hay ELT:** với kho dữ liệu trên cloud hiện nay, nhiều nơi làm theo thứ tự **ELT**: nạp dữ liệu thô vào kho trước, rồi biến đổi ngay trong kho bằng SQL, vì kho cloud tính rất mạnh. ETL truyền thống biến đổi trước khi nạp, phù hợp khi kho có tài nguyên hạn chế hoặc dữ liệu thô không được phép lưu.

### 1.2.4. Mô hình dữ liệu nhiều chiều

Kho dữ liệu thường không thiết kế theo kiểu chuẩn hóa như CSDL giao dịch, mà theo **mô hình nhiều chiều (dimensional model)**. Mô hình này có hai loại bảng:

- **Bảng sự kiện (fact table):** mỗi dòng là một sự kiện nghiệp vụ đo được, chứa các **độ đo (measure)** là con số: số lượng, doanh thu, giá vốn. Bảng này rất dài (hàng triệu dòng) nhưng hẹp (ít cột).
- **Bảng chiều (dimension table):** mô tả ngữ cảnh: thời gian, sản phẩm, khách hàng, cửa hàng. Bảng này ngắn nhưng rộng (nhiều cột mô tả).

Trước khi thiết kế phải chốt **độ mịn (grain)**: một dòng trong bảng sự kiện là gì. Ví dụ "một dòng = một sản phẩm trong một đơn hàng". Chọn độ mịn quá thô (một dòng = tổng một ngày) thì không trả lời được câu hỏi chi tiết; chọn quá mịn thì bảng phình to.

![Hình 1.4. Lược đồ hình sao với bảng sự kiện bán hàng ở giữa](hinh/h1_2_luoc_do_hinh_sao.png)

Có ba kiểu lược đồ:

1. **Lược đồ hình sao (star schema):** một bảng sự kiện ở giữa, các bảng chiều xung quanh nối trực tiếp vào (Hình 1.4). Đơn giản, truy vấn ít phép nối, nên được dùng nhiều nhất.
2. **Lược đồ bông tuyết (snowflake schema):** bảng chiều được tách nhỏ thêm. Ví dụ bảng sản phẩm tách thành sản phẩm → danh mục → ngành hàng. Tiết kiệm chỗ, nhưng truy vấn phải nối nhiều bảng hơn.
3. **Lược đồ chòm sao (galaxy / fact constellation):** nhiều bảng sự kiện dùng chung bảng chiều. Ví dụ bảng "bán hàng" và bảng "tồn kho" cùng dùng chiều thời gian và chiều sản phẩm. Kho dữ liệu của đề tài (mục 3.2.2) thuộc kiểu này.

> **Điểm kỹ thuật – chiều thay đổi chậm (SCD):** thuộc tính của chiều có thể đổi theo thời gian, ví dụ khách chuyển từ phân khúc "mua một lần" sang "thân thiết". Có ba cách xử lý chính: **SCD loại 1** ghi đè (mất lịch sử), **SCD loại 2** thêm dòng mới kèm ngày hiệu lực (giữ lịch sử đầy đủ), **SCD loại 3** thêm cột "giá trị cũ" (giữ được một bước lịch sử).

### 1.2.5. Các thao tác OLAP

Dữ liệu nhiều chiều thường được hình dung như một **khối lập phương dữ liệu (data cube)**: mỗi cạnh là một chiều (thời gian, sản phẩm, kênh bán), mỗi ô chứa độ đo (doanh thu). Các thao tác OLAP là các cách "xoay, cắt, gộp" khối này.

Hình 1.5 vẽ khối doanh thu của đề tài với ba chiều: quý, nhóm hàng và kênh bán (cửa hàng, website, social).

![Hình 1.5. Khối dữ liệu doanh thu ba chiều; ô tô màu là doanh thu laptop quý 1/2026 ở kênh cửa hàng](hinh/h1_8_khoi_du_lieu.png)

*Bảng 1.2. Các thao tác OLAP, ví dụ trên dữ liệu cửa hàng của đề tài*

| Thao tác | Ý nghĩa | Ví dụ với dữ liệu đề tài |
|---|---|---|
| Roll-up (cuộn lên) | Gộp lên mức cao hơn của một chiều | Từ doanh thu laptop theo quý lên doanh thu laptop cả năm: 9.043.111.000 đ |
| Drill-down (khoan xuống) | Đi xuống mức chi tiết hơn | Từ doanh thu quý 4/2025 (3.952.314.000 đ) xuống từng tháng: tháng 10 là 984.310.000 đ, tháng 11 là 1.493.219.000 đ, tháng 12 là 1.474.785.000 đ |
| Slice (cắt lát) | Cố định một chiều ở một giá trị | Chỉ xem kênh "cửa hàng": 768 trên 1.427 đơn |
| Dice (cắt khối) | Lọc nhiều chiều cùng lúc | Laptop, quý 1/2026, kênh website |
| Pivot (xoay) | Đổi hàng thành cột để nhìn khác | Bảng nhóm hàng × quý thành bảng quý × nhóm hàng |

Các số trong Bảng 1.2 lấy từ cơ sở dữ liệu mô phỏng của đề tài (`shop.sqlite`). Phép roll-up được kiểm tra lại: cộng doanh thu bốn quý của laptop, và cộng doanh thu ba tháng của quý 4/2025, đều khớp với view tổng hợp `monthly_pnl`.

Hình 1.6 minh họa bốn thao tác đầu trên khối dữ liệu ở Hình 1.5.

![Hình 1.6. Roll-up, drill-down, slice và dice trên khối doanh thu](hinh/h1_9_thao_tac_olap.png)

### 1.2.6. Các kiểu máy chủ OLAP: ROLAP, MOLAP, HOLAP

Thao tác OLAP thì giống nhau, nhưng **máy chủ OLAP** (phần mềm thực hiện các thao tác đó) có ba cách lưu và tính dữ liệu [1]:

*Bảng 1.3. So sánh ba kiểu máy chủ OLAP*

| Kiểu | Lưu dữ liệu ở đâu | Cách tính | Ưu điểm | Nhược điểm |
|---|---|---|---|---|
| **ROLAP** (Relational OLAP) | Bảng quan hệ thường (bảng sự kiện, bảng chiều) | Mỗi thao tác được dịch thành câu SQL `GROUP BY`, tính lúc hỏi | Chứa được dữ liệu rất lớn; dữ liệu mới vào là hỏi được ngay | Câu hỏi gộp nhiều chiều có thể chậm |
| **MOLAP** (Multidimensional OLAP) | Khối dữ liệu (cube) dựng sẵn, lưu dạng mảng nhiều chiều | Các tổng đã tính trước, chỉ việc đọc ra | Trả lời rất nhanh | Tốn chỗ khi nhiều chiều; phải dựng lại khối khi dữ liệu đổi |
| **HOLAP** (Hybrid OLAP) | Dữ liệu chi tiết ở bảng quan hệ, các tổng hay dùng ở khối | Tổng thì đọc từ khối, chi tiết thì chạy SQL | Cân bằng giữa tốc độ và dung lượng | Phức tạp hơn khi vận hành |

Hình 1.7 tóm tắt ba kiểu trong một sơ đồ.

![Hình 1.7. Ba kiểu máy chủ OLAP và nơi lưu dữ liệu của từng kiểu](hinh/h1_15_may_chu_olap.png)

Đề tài thuộc kiểu **ROLAP**: mọi con số được tính bằng câu SQL trên các bảng của `shop.sqlite` ngay lúc hỏi. View `monthly_pnl` gần giống một bảng tổng hợp dựng sẵn, nhưng vẫn là view SQL, được tính lại mỗi lần đọc. Với một năm dữ liệu (1.427 đơn), ROLAP đã đủ nhanh, không cần dựng khối.

### 1.2.7. Hai trường phái xây dựng: Inmon và Kimball

*Bảng 1.4. So sánh cách tiếp cận Inmon và Kimball*

| Tiêu chí | Inmon (từ trên xuống) | Kimball (từ dưới lên) |
|---|---|---|
| Cách làm | Xây kho trung tâm chuẩn hóa trước, rồi tách data mart | Xây từng data mart theo lược đồ hình sao, nối bằng các chiều dùng chung |
| Thời gian ra kết quả đầu tiên | Lâu | Nhanh |
| Tính nhất quán toàn công ty | Cao | Phụ thuộc vào việc giữ chiều dùng chung (conformed dimension) |
| Phù hợp | Tổ chức lớn, nhiều nguồn phức tạp | Doanh nghiệp vừa và nhỏ, cần kết quả sớm |

Hình 1.8 so sánh đường đi của dữ liệu theo hai cách tiếp cận.

![Hình 1.8. Inmon dựng kho trung tâm trước rồi tách data mart; Kimball dựng từng data mart nối bằng chiều dùng chung](hinh/h1_10_inmon_kimball.png)

Hiện nay còn có **hồ dữ liệu (data lake)**: lưu mọi dữ liệu thô (cả văn bản, ảnh, log) với chi phí rẻ, chưa cần thiết kế trước. Kết hợp hồ dữ liệu với khả năng quản lý của kho dữ liệu thì gọi là **lakehouse**. Đề tài dùng cả hai ý: bảng số liệu có cấu trúc nằm trong SQLite (giống kho dữ liệu), còn tài liệu văn bản nằm trong thư mục có file kê khai `manifest.json` (giống hồ dữ liệu có siêu dữ liệu).

**Kiến trúc medallion (đồng – bạc – vàng).** Đây là cách chia tầng phổ biến hiện nay trong lakehouse [46]. Dữ liệu đi qua ba tầng, tầng sau chỉ đọc tầng trước:

- **Bronze (đồng):** dữ liệu thô, chép nguyên từ nguồn, không sửa gì. Dùng để chạy lại khi các bước sau có lỗi.
- **Silver (bạc):** dữ liệu đã kiểm tra, làm sạch và thống nhất (đúng kiểu, không trùng, khớp khóa).
- **Gold (vàng):** dữ liệu đã tổng hợp theo nhu cầu sử dụng: báo cáo, chỉ số, bảng cho phân tích.

Quy trình nạp dữ liệu của đề tài (mục 3.2.3) khớp **gần đúng** với ba tầng này:

*Bảng 1.5. Các module dữ liệu của đề tài theo kiến trúc medallion*

| Tầng | Module trong đề tài | Việc làm |
|---|---|---|
| Bronze | `de_snapshot` | Chụp bản thô có mã băm, phát hiện nếu file nguồn bị đổi |
| Silver | `de_audit`, `de_reconcile` | Kiểm tra kiểu, khóa, phép tính từng dòng; chạy lại nhập – xuất FIFO để đối soát tồn kho |
| Gold | `de_curated`, view `monthly_pnl` | Bản tổng hợp cho admin; lãi lỗ theo tháng |

Điểm khác với medallion chuẩn: tầng silver của đề tài **không tự sửa** dữ liệu. `de_audit` chỉ đọc, ghi lại dòng lỗi và dừng nếu có lỗi (fail-closed), vì với số liệu kế toán, tự sửa sai còn nguy hiểm hơn dừng lại báo lỗi.

### 1.2.8. Phân loại kho dữ liệu

- **Kho dữ liệu doanh nghiệp (Enterprise Data Warehouse – EDW):** kho trung tâm cho toàn công ty.
- **Data mart phụ thuộc:** lấy dữ liệu từ EDW. **Data mart độc lập:** lấy thẳng từ nguồn (nhanh nhưng dễ lệch số giữa các phòng).
- **Kho dữ liệu tác nghiệp (Operational Data Store – ODS):** dữ liệu gần thời gian thực, ít lịch sử, phục vụ báo cáo trong ngày.
- **Kho dữ liệu ảo:** không chép dữ liệu, chỉ tạo lớp truy vấn đứng trên các nguồn.

## 1.3. Khai phá dữ liệu

### 1.3.1. Khái niệm

> **Định nghĩa:** Khai phá dữ liệu (data mining) là quá trình tìm ra các **mẫu (pattern)** có giá trị, mới, có thể hiểu được và có ích trong một lượng dữ liệu lớn [1], [2].

Bốn chữ quan trọng trong định nghĩa:

- **Có giá trị (valid):** mẫu phải đúng với cả dữ liệu mới, không chỉ đúng với dữ liệu đã thấy.
- **Mới (novel):** không phải điều ai cũng biết sẵn. "Khách mua laptop thì mua laptop" không phải phát hiện.
- **Hiểu được (understandable):** người dùng đọc được và giải thích được.
- **Có ích (useful):** dùng được để hành động, ví dụ quyết định nhập hàng, chạy khuyến mãi.

Fayyad và cộng sự (1996) phân biệt rõ: **KDD** (khám phá tri thức trong CSDL) là **toàn bộ quá trình** từ chọn dữ liệu đến diễn giải kết quả; **khai phá dữ liệu** chỉ là **một bước** trong quá trình đó, bước áp dụng thuật toán để tìm mẫu [2]. Trong thực tế hai từ này thường dùng lẫn cho nhau.

Cũng cần phân biệt với những việc **không** phải khai phá dữ liệu:

- Chạy câu SQL "tổng doanh thu tháng 3" là **truy vấn**, không phải khai phá: câu trả lời đã biết cách tính, chỉ cần tính.
- Vẽ biểu đồ doanh thu theo tháng là **thống kê mô tả**.
- Khai phá là khi ta **chưa biết trước** quy luật, ví dụ: "những khách nào sắp bỏ đi", "sản phẩm nào hay được mua cùng nhau", "câu hỏi này thuộc loại nào".

### 1.3.2. Quan hệ với các ngành khác

Khai phá dữ liệu là chỗ giao nhau của nhiều ngành:

- **Thống kê:** cung cấp lý thuyết về mẫu, ước lượng, kiểm định.
- **Học máy (machine learning):** cung cấp thuật toán học từ dữ liệu (cây quyết định, mạng nơ-ron…).
- **Cơ sở dữ liệu:** cung cấp cách lưu và truy vấn dữ liệu lớn hiệu quả, chính là kho dữ liệu.
- **Truy xuất thông tin và xử lý ngôn ngữ tự nhiên:** cung cấp cách làm việc với văn bản. Đây là nhánh đề tài dùng nhiều nhất.
- **Trực quan hóa:** giúp con người nhìn ra và kiểm tra mẫu.

Hình 1.9 đặt khai phá dữ liệu ở chỗ giao nhau của ba ngành chính.

![Hình 1.9. Khai phá dữ liệu nằm ở chỗ giao nhau của thống kê, học máy và cơ sở dữ liệu](hinh/h1_11_giao_nganh.png)

## 1.4. Phân loại khai phá dữ liệu

Có nhiều cách phân loại, tùy nhìn theo mục đích, loại dữ liệu, kỹ thuật hay cách học.

### 1.4.1. Theo mục đích

![Hình 1.10. Phân loại các bài toán khai phá dữ liệu theo mục đích; ô đỏ là nhánh của đề tài](hinh/h1_5_phan_loai_khai_pha.png)

**Khai phá dự đoán (predictive):** dùng dữ liệu đã có nhãn (đã biết đáp án) để đoán giá trị cho dữ liệu mới.

- **Phân lớp (classification):** đoán nhãn rời rạc. Ví dụ: email là "rác" hay "không rác"; câu hỏi của khách thuộc loại "hỏi sản phẩm", "hỏi chính sách" hay "muốn đặt hàng".
- **Hồi quy (regression):** đoán giá trị liên tục. Ví dụ: giá một chiếc laptop theo cấu hình.
- **Dự báo chuỗi thời gian (forecasting):** đoán giá trị tương lai dựa vào quá khứ. Ví dụ: số máy bán ngày mai.

**Khai phá mô tả (descriptive):** không có nhãn, tìm cấu trúc ẩn trong dữ liệu.

- **Phân cụm (clustering):** gom các đối tượng giống nhau thành nhóm. Ví dụ: chia khách thành nhóm "săn khuyến mãi", "thân thiết", "mua một lần".
- **Luật kết hợp (association rules):** tìm các thứ hay đi cùng nhau, dạng "mua A thì thường mua B" (thuật toán Apriori [5]). Ví dụ tính tay ở cuối mục này.
- **Phát hiện bất thường (anomaly detection):** tìm điểm lạ. Ví dụ: giao dịch gian lận, đơn hoàn trả bất thường.

**Ví dụ tính tay luật kết hợp trên dữ liệu của đề tài.** Một luật A → B ("mua A thì mua B") được đo bằng ba con số:

```math
\mathrm{support}(A \to B) = \frac{\text{số đơn có cả A và B}}{\text{tổng số đơn}}
\mathrm{confidence}(A \to B) = \frac{\text{số đơn có cả A và B}}{\text{số đơn có A}}
\mathrm{lift}(A \to B) = \frac{\mathrm{confidence}(A \to B)}{P(B)}, \qquad P(B) = \frac{\text{số đơn có B}}{\text{tổng số đơn}}
```

- **Support (độ hỗ trợ):** luật gặp thường xuyên đến đâu. Support quá thấp thì luật có thể chỉ là trùng hợp.
- **Confidence (độ tin cậy):** trong các đơn có A, bao nhiêu phần trăm có B.
- **Lift (độ nâng):** có A thì khả năng có B **cao gấp bao nhiêu lần** so với bình thường. Lift > 1: A và B hay đi cùng nhau; lift = 1: không liên quan; lift < 1: ít đi cùng nhau.

Đếm trên `shop.sqlite` (1.427 đơn, theo nhóm hàng của từng đơn): 558 đơn có laptop, 297 đơn có chuột, 178 đơn có cả hai.

```text
support(laptop → chuột)    = 178 / 1.427 = 0,1247   (12,5% số đơn)
confidence(laptop → chuột) = 178 / 558   = 0,3190   (31,9% đơn có laptop thì có chuột)
P(chuột)                   = 297 / 1.427 = 0,2081
lift(laptop → chuột)       = 0,3190 / 0,2081 = 1,53
confidence(chuột → laptop) = 178 / 297   = 0,5993
```

Hình 1.11 vẽ ba số đếm trên dưới dạng hai tập giao nhau.

![Hình 1.11. Số đơn có laptop, có chuột và có cả hai trong shop.sqlite; ba độ đo của luật laptop → chuột](hinh/h1_14_vi_du_luat.png)

Khách mua laptop thì khả năng mua kèm chuột cao gấp **1,53 lần** so với một đơn bất kỳ. Ví dụ cũng cho thấy luật **có chiều**: support và lift của hai chiều bằng nhau, nhưng confidence thì khác: 31,9% theo chiều laptop → chuột, 59,9% theo chiều chuột → laptop. Lưu ý: dữ liệu bán hàng của đề tài là mô phỏng, nên luật này phản ánh cách bộ mô phỏng tạo đơn chứ không phải hành vi của khách thật. Trong dữ liệu này cũng **không có** đơn nào mua cả CPU lẫn mainboard, nên không thể lấy ví dụ "mua CPU thì mua mainboard".

Nhánh của đề tài là **khai phá văn bản và truy xuất thông tin**, nằm giữa hai nhóm (Hình 1.10): phần **phân lớp ý định** thuộc khai phá dự đoán, còn phần **xếp hạng tài liệu theo độ tương tự** dùng cùng ý tưởng "đo khoảng cách" với phân cụm và thuật toán láng giềng gần. Phần trợ lý quản trị dùng thêm hai bài toán khai phá mô tả trên giao dịch: phân cụm khách hàng và luật kết hợp (mục 2.10, 2.11).

### 1.4.2. Theo loại dữ liệu

- **Dữ liệu quan hệ và giao dịch:** bảng đơn hàng, giỏ hàng. Dùng cho luật kết hợp, phân lớp khách hàng.
- **Chuỗi thời gian:** doanh thu theo ngày, giá cổ phiếu. Dùng cho dự báo.
- **Văn bản (text mining):** bài viết, câu hỏi, đánh giá sản phẩm. Dùng cho phân loại văn bản, tìm kiếm, tóm tắt.
- **Web mining:** gồm khai phá nội dung trang, cấu trúc liên kết (thuật toán PageRank) và hành vi duyệt web (log).
- **Dữ liệu không gian:** bản đồ, vị trí cửa hàng.
- **Đồ thị và mạng xã hội:** quan hệ giữa người dùng.
- **Đa phương tiện:** ảnh, âm thanh, video.

### 1.4.3. Theo kỹ thuật

- Phương pháp thống kê (hồi quy, Naive Bayes).
- Cây quyết định (ID3, C4.5, CART).
- Phương pháp dựa trên khoảng cách (kNN, k-means).
- Mạng nơ-ron và học sâu (transformer, mô hình ngôn ngữ lớn).
- Phương pháp dựa trên luật (Apriori, luật do chuyên gia viết).
- Phương pháp kết hợp (ensemble: rừng ngẫu nhiên, boosting).

Năm 2006, hội nghị IEEE ICDM bình chọn **10 thuật toán khai phá dữ liệu có ảnh hưởng nhất**: C4.5, k-Means, SVM, Apriori, EM, PageRank, AdaBoost, kNN, Naive Bayes và CART [6]. Chương 2 trình bày những thuật toán trong danh sách này thuộc cùng nhánh với đề tài (kNN, Naive Bayes, SVM, C4.5/CART, k-Means, Apriori).

### 1.4.4. Theo cách học

- **Học có giám sát (supervised):** có đáp án mẫu để học. Ví dụ phân lớp, hồi quy.
- **Học không giám sát (unsupervised):** không có đáp án. Ví dụ phân cụm.
- **Học bán giám sát (semi-supervised):** ít dữ liệu có nhãn, nhiều dữ liệu không nhãn.
- **Học tăng cường (reinforcement):** học qua thử – sai và phần thưởng.
- **Học tự giám sát (self-supervised):** tự tạo nhãn từ dữ liệu. Ví dụ che một từ trong câu rồi bắt mô hình đoán lại. Các mô hình ngôn ngữ như BERT, Qwen được huấn luyện ban đầu theo cách này.

## 1.5. Các bước thực hiện khai phá dữ liệu

### 1.5.1. Quy trình KDD

![Hình 1.12. Quy trình khám phá tri thức (KDD) theo Fayyad và cộng sự](hinh/h1_3_quy_trinh_kdd.png)

Theo Fayyad và cộng sự [2], quá trình KDD gồm 5 bước chính (Hình 1.12):

1. **Chọn lọc (selection):** xác định bài toán và chọn phần dữ liệu liên quan. Ví dụ muốn dự báo doanh số laptop thì chỉ lấy dữ liệu bán laptop, không cần dữ liệu chuột.
2. **Tiền xử lý (preprocessing):** làm sạch dữ liệu: xử lý giá trị thiếu, bỏ trùng, sửa lỗi nhập. Bước này **thường được cho là** chiếm phần lớn thời gian của dự án (con số hay được nhắc là 60–80%). Đây là ước lượng từ khảo sát người làm nghề, không phải số đo chính xác.
3. **Biến đổi (transformation):** đưa dữ liệu về dạng thuật toán dùng được: chuẩn hóa thang đo, tạo đặc trưng mới, giảm số chiều. Với văn bản, bước này là biến câu chữ thành vector số.
4. **Khai phá (data mining):** chọn và chạy thuật toán: phân lớp, phân cụm, luật kết hợp…
5. **Diễn giải và đánh giá (interpretation/evaluation):** kiểm tra mẫu tìm được có đúng, có ích không, rồi trình bày cho người dùng.

Quá trình này **lặp**: kết quả bước 5 không tốt thì quay lại bước trước, ví dụ chọn thêm dữ liệu hoặc đổi cách biến đổi.

### 1.5.2. Quy trình CRISP-DM

![Hình 1.13. Mô hình CRISP-DM gồm 6 giai đoạn lặp vòng](hinh/h1_4_crisp_dm.png)

CRISP-DM là quy trình chuẩn dùng trong công nghiệp [7], gồm 6 giai đoạn (Hình 1.13):

*Bảng 1.6. Sáu giai đoạn CRISP-DM và cách đề tài thực hiện*

| Giai đoạn | Việc chính | Trong đề tài |
|---|---|---|
| 1. Hiểu bài toán kinh doanh | Xác định mục tiêu, tiêu chí thành công | Bot trả lời đúng theo dữ liệu cửa hàng, không bịa, có nguồn |
| 2. Hiểu dữ liệu | Thu thập, mô tả, kiểm tra chất lượng | Rà 11 bộ dữ liệu công khai, chọn 2 bộ làm thông số sản phẩm |
| 3. Chuẩn bị dữ liệu | Làm sạch, tích hợp, tạo đặc trưng | Dựng `products.sqlite`, mô phỏng một năm bán hàng, chia đoạn tài liệu |
| 4. Xây dựng mô hình | Chọn thuật toán, huấn luyện | Truy xuất lai TF-IDF + BM25 + vector nhúng; luật định tuyến; Qwen3 4B làm router; tinh chỉnh LoRA cho bước chọn bằng chứng |
| 5. Đánh giá | Đo trên dữ liệu chưa thấy, so với mục tiêu | Hơn 1.500 câu hỏi, mỗi bản chạy hai lần; bản mới chỉ được dùng khi không có câu nào trước đạt mà sau bị trượt (lỗi lùi – regression) |
| 6. Triển khai | Đưa vào sử dụng, theo dõi | Dịch vụ FastAPI, web gọi qua `AI_SERVICE_URL` |

Điểm khác của CRISP-DM so với KDD là nó **bắt đầu và kết thúc bằng nghiệp vụ**: giai đoạn đầu là hiểu bài toán kinh doanh, giai đoạn cuối là triển khai vào thực tế, chứ không dừng ở chỗ tìm ra mẫu.

### 1.5.3. Tiền xử lý dữ liệu chi tiết

Dữ liệu thực tế thường "bẩn". Theo Han và cộng sự [1], tiền xử lý gồm bốn việc:

Hình 1.14 tóm tắt bốn việc a–d, mỗi việc một ví dụ.

![Hình 1.14. Bốn việc của tiền xử lý dữ liệu, mỗi việc kèm một ví dụ](hinh/h1_12_tien_xu_ly.png)

**a) Làm sạch dữ liệu (data cleaning)**

- *Giá trị thiếu:* bỏ dòng, điền bằng trung bình hoặc trung vị, điền bằng giá trị hay gặp nhất, hoặc dùng mô hình để đoán. Với dữ liệu sản phẩm, đề tài **không điền đoán** thông số còn thiếu: thông số nào nguồn không có thì để trống, và bot trả lời "chưa có thông tin", vì đoán sai thông số còn tệ hơn không trả lời.
- *Dữ liệu nhiễu:* giá trị sai lệch, ví dụ giá âm, RAM 1.600 GB. Xử lý bằng chia khoảng (binning), hồi quy, hoặc loại bỏ các điểm vượt ngưỡng.
- *Dữ liệu trùng:* cùng một sản phẩm xuất hiện hai lần với tên hơi khác nhau ("MSI Modern 15" và "MSI Modern15").
- *Dữ liệu mâu thuẫn:* hai nguồn ghi khác nhau. Ví dụ trong đề tài, thông số chuột Logitech G305 ở hai nguồn không khớp nhau; tài liệu ghi rõ cả hai số kèm nguồn thay vì tự chọn một.

**b) Tích hợp dữ liệu (data integration):** gộp nhiều nguồn, xử lý xung đột tên cột, đơn vị (USD và VND), mã sản phẩm.

**c) Thu gọn dữ liệu (data reduction):** giảm số dòng (lấy mẫu), giảm số cột (chọn đặc trưng, PCA), hoặc nén.

**d) Biến đổi dữ liệu (data transformation):**

- *Chuẩn hóa min–max:* đưa về khoảng [0, 1].

```math
x' = \frac{x - \min}{\max - \min}
```

Ví dụ: RAM 8, 16, 32 GB → 0; 0,333; 1.

- *Chuẩn hóa z-score:* đưa về trung bình 0, độ lệch chuẩn 1.

```math
x' = \frac{x - \mu}{\sigma}
```

Trong đó μ là trung bình, σ là độ lệch chuẩn.

- *Rời rạc hóa:* biến số liên tục thành nhóm. Ví dụ giá thành "dưới 15 triệu", "15–25 triệu", "trên 25 triệu".
- *Với văn bản:* chuyển chữ thường, chuẩn hóa dấu, tách từ, biến thành vector (chi tiết ở Chương 2).

**e) Các tiêu chí chất lượng dữ liệu**

Trước khi làm sạch, cần biết dữ liệu "bẩn" ở chỗ nào. Wang và Strong [45] đưa ra nhiều chiều chất lượng dữ liệu; bốn chiều hay dùng nhất là đầy đủ, chính xác, nhất quán và kịp thời. Module `de_audit` của đề tài (chỉ đọc, không sửa dữ liệu) kiểm tra các chiều này bằng các phép kiểm cụ thể:

*Bảng 1.7. Tiêu chí chất lượng dữ liệu và phép kiểm tương ứng trong `de_audit`*

| Tiêu chí | Ý nghĩa | Phép kiểm trong `de_audit` |
|---|---|---|
| Đầy đủ (completeness) | Không thiếu cột, không thiếu giá trị bắt buộc | `schema:*`: bảng có đủ cột cần thiết; `typed_values:*`: ô chữ không được rỗng |
| Chính xác (accuracy, validity) | Giá trị đúng kiểu, đúng miền, đúng phép tính | Số phải là số nguyên, ngày phải đúng dạng `YYYY-MM-DD`; `line_arithmetic`: doanh thu = số lượng × đơn giá − giảm giá; `ledger_signs`: dòng bán có số dương, dòng trả hàng có số âm; `nonnegative_expenses`: chi phí không âm |
| Nhất quán (consistency) | Các bảng khớp nhau, không mâu thuẫn | `foreign_keys`, `known_sku:*`: mã sản phẩm phải có trong bảng sản phẩm; `sale_matches_source`, `return_matches_source`: sổ cái khớp đơn hàng và phiếu trả; `return_totals_within_sale`: không trả nhiều hơn số đã bán; `unique_identity:*`: không trùng mã |
| Kịp thời (timeliness) | Dữ liệu đủ mới, phủ đúng khoảng thời gian | Ghi lại ngày đầu và ngày cuối quan sát được của từng bảng. `de_audit` **không** tự kết luận dữ liệu đã đủ, vì thấy ngày đầu và ngày cuối chưa chứng minh được giữa hai ngày đó không thiếu ngày nào |

Ngoài ra, `de_audit` tính mã băm SHA-256 của file trước và sau khi kiểm. Nếu file bị đổi trong lúc kiểm thì báo cáo kiểm tra bị hủy.

### 1.5.4. Đánh giá và chống rò rỉ dữ liệu

Một mô hình chỉ đáng tin khi được chấm trên dữ liệu **nó chưa từng thấy**. Vì vậy dữ liệu được chia làm ba phần:

- **Tập huấn luyện (train):** để mô hình học.
- **Tập kiểm định (validation/dev):** để chọn tham số, so sánh các phiên bản.
- **Tập kiểm tra (test/held-out):** chỉ dùng **một lần** ở cuối để báo cáo kết quả.

> **Điểm kỹ thuật – rò rỉ dữ liệu (data leakage):** nếu câu hỏi trong tập kiểm tra lọt vào lúc huấn luyện, hoặc người làm nhìn tập kiểm tra rồi sửa code cho riêng các câu đó, điểm sẽ cao giả. Đề tài chặn việc này bằng ba cách: (1) loại câu hỏi của mọi bộ đánh giá khỏi dữ liệu huấn luyện, kể cả câu gần giống; (2) phần validation của một số bộ đề chỉ được xem **số đếm** đạt/trượt, không được xem nội dung câu; (3) bộ câu khóa (held-out) chỉ chạy **một lần** khi chốt phiên bản cuối.

## 1.6. Lĩnh vực ứng dụng

*Bảng 1.8. Một số lĩnh vực ứng dụng khai phá dữ liệu*

| Lĩnh vực | Bài toán điển hình | Kỹ thuật hay dùng |
|---|---|---|
| Bán lẻ, thương mại điện tử | Phân tích giỏ hàng, gợi ý sản phẩm, dự báo nhu cầu, phân khúc khách hàng, chatbot tư vấn | Luật kết hợp, lọc cộng tác, phân cụm, dự báo, truy xuất văn bản |
| Tài chính, ngân hàng | Chấm điểm tín dụng, phát hiện gian lận thẻ, chống rửa tiền | Phân lớp, phát hiện bất thường |
| Y tế | Hỗ trợ chẩn đoán, dự đoán tái nhập viện, khai phá hồ sơ bệnh án | Phân lớp, khai phá văn bản |
| Viễn thông | Dự đoán khách rời mạng (churn), tối ưu mạng | Phân lớp, phân cụm |
| Sản xuất | Bảo trì dự đoán, phát hiện lỗi sản phẩm | Chuỗi thời gian, phát hiện bất thường |
| Giáo dục | Dự đoán sinh viên có nguy cơ bỏ học, gợi ý lộ trình | Phân lớp, luật kết hợp |
| Chăm sóc khách hàng | Phân loại yêu cầu, trả lời tự động, phân tích cảm xúc | Phân lớp văn bản, truy xuất thông tin, mô hình ngôn ngữ |
| Khu vực công | Phát hiện gian lận thuế, quy hoạch giao thông | Phát hiện bất thường, dữ liệu không gian |

Hình 1.15 gom các lĩnh vực trong Bảng 1.8 thành một sơ đồ.

![Hình 1.15. Một số lĩnh vực ứng dụng khai phá dữ liệu; ô màu cam là lĩnh vực của đề tài](hinh/h1_13_ung_dung.png)

Lĩnh vực của đề tài là **bán lẻ và chăm sóc khách hàng**. Ở đây khai phá dữ liệu phục vụ hai nhóm người:

- **Khách mua:** cần câu trả lời nhanh, đúng về sản phẩm và chính sách. Đây là bài toán truy xuất thông tin.
- **Người quản lý:** cần số liệu kinh doanh đúng, giải thích được. Đây là bài toán OLAP trên kho dữ liệu, có thêm khả năng hỏi bằng tiếng Việt tự nhiên.

## 1.7. Thách thức và hướng nghiên cứu

1. **Dữ liệu lớn và dữ liệu luồng:** dữ liệu sinh ra liên tục (log, cảm biến), thuật toán phải xử lý từng phần, không chờ đủ dữ liệu. Hướng nghiên cứu: thuật toán trực tuyến, xấp xỉ, xử lý phân tán.
2. **Chất lượng dữ liệu:** dữ liệu sai thì kết quả sai ("garbage in, garbage out"). Hướng nghiên cứu: tự động phát hiện lỗi, theo dõi nguồn gốc dữ liệu (data lineage).
3. **Quyền riêng tư:** khai phá dữ liệu khách hàng có thể lộ thông tin cá nhân. Hướng nghiên cứu: ẩn danh hóa (k-anonymity), **riêng tư vi phân (differential privacy)** – thêm nhiễu có kiểm soát để không truy ngược ra từng người, và **học liên kết (federated learning)** – mô hình học trên máy của từng bên mà không gom dữ liệu về một chỗ.
4. **Giải thích được (Explainable AI – XAI):** mô hình học sâu cho kết quả tốt nhưng khó giải thích vì sao. Trong ngân hàng, y tế, người ta bắt buộc phải giải thích được. Hướng nghiên cứu: SHAP, LIME, chỉ ra bằng chứng.
5. **Công bằng (fairness):** mô hình học từ dữ liệu lịch sử có thể mang theo thiên lệch, ví dụ từ chối tín dụng một nhóm người nhiều hơn.
6. **Mô hình ngôn ngữ lớn và truy xuất tăng cường (RAG):** đây là hướng phát triển mạnh nhất hiện nay. LLM hiểu ngôn ngữ rất tốt nhưng hay "bịa" (hallucination). RAG khắc phục bằng cách bắt LLM trả lời dựa trên tài liệu tìm được [8], [9]. Các vấn đề còn mở: tìm đúng tài liệu cho câu hỏi khó, kiểm tra câu trả lời có đúng với tài liệu không, đánh giá tự động.
7. **Ngôn ngữ ít tài nguyên, trong đó có tiếng Việt:** tiếng Việt có dấu, từ ghép nhiều âm tiết, người dùng hay gõ không dấu hoặc viết tắt. Các mô hình như PhoBERT [10] được huấn luyện riêng cho tiếng Việt cho kết quả tốt hơn mô hình đa ngôn ngữ chung.
8. **Khai phá đồ thị và tri thức:** đồ thị tri thức (knowledge graph) kết hợp với LLM để trả lời câu hỏi nhiều bước.
9. **Tự động hóa (AutoML) và vận hành (MLOps):** tự chọn thuật toán và tham số; theo dõi mô hình sau khi triển khai, phát hiện khi chất lượng giảm.
10. **Hỏi số liệu bằng ngôn ngữ tự nhiên (Text-to-SQL):** người dùng hỏi "doanh thu quý 2 so với quý 1 tăng bao nhiêu?", máy tự viết câu SQL rồi chạy trên kho dữ liệu. Bộ dữ liệu Spider [44] là mốc đánh giá phổ biến của hướng này. Các vấn đề còn mở: câu SQL sinh ra có thể chạy được nhưng tính sai (nối nhầm bảng, lọc nhầm kỳ); câu hỏi mơ hồ ("tháng trước" là tháng nào); và an toàn (không để câu SQL sửa hoặc xóa dữ liệu).

Đề tài đụng tới các hướng 2, 3, 4, 6, 7 và 10: kiểm soát chất lượng và nguồn dữ liệu, không để lộ dữ liệu nội bộ cho khách, mọi câu trả lời phải chỉ ra được nguồn, dùng RAG cho tiếng Việt. Với hướng 10, đề tài **chưa** cho mô hình tự viết SQL. Module `shop_calc` nhận diện câu hỏi rồi điền vào các câu SQL viết sẵn có tham số (kỳ, chỉ số, phép tính). Cách này kém linh hoạt hơn Text-to-SQL nhưng an toàn hơn: truy vấn chỉ đọc và tham số được kiểm tra. Con số vẫn có thể sai nếu dữ liệu, ánh xạ câu hỏi, kỳ hoặc quy tắc hoàn trả sai; cần kiểm chứng độc lập. Một bản Text-to-SQL có kiểm tra đã được dựng để so sánh trên cùng bộ câu hỏi (mục 3.4.8): an toàn nhưng chỉ đúng 16/41 ca với model 4B, nên hệ thống giữ cách dùng câu SQL viết sẵn.

## 1.8. Liên hệ giữa lý thuyết và đề tài

*Bảng 1.9. Các khái niệm của Chương 1 xuất hiện trong đề tài*

| Khái niệm | Thành phần tương ứng trong đề tài |
|---|---|
| Nguồn dữ liệu | Bộ dữ liệu linh kiện trên GitHub, bộ laptop trên Kaggle, trang tài liệu của hãng |
| ETL, vùng tạm, medallion | Các module `de_snapshot` (chụp bản thô, tầng bronze), `de_audit` (kiểm tra) và `de_reconcile` (đối soát) (tầng silver), `de_curated` (tổng hợp, tầng gold) |
| Chất lượng dữ liệu | Các phép kiểm của `de_audit` (Bảng 1.7) |
| Máy chủ OLAP | Kiểu ROLAP: tính bằng SQL trên `shop.sqlite` lúc hỏi |
| Kho dữ liệu | `shop.sqlite`: 17 bảng, có bảng sự kiện và bảng chiều |
| Bảng sự kiện | `order_items` (độ mịn: một sản phẩm trong một đơn), `financial_ledger`, `inventory_daily`, `returns`… |
| Bảng chiều | `products`, `customers`, `campaigns`, `suppliers` |
| Bảng đầu đơn và chiều suy biến | `orders` giữ ngày, kênh, khách, chiến dịch của từng đơn. Theo Kimball [4], đây là phần "đầu đơn" của sự kiện bán hàng, không phải một chiều thật: mã đơn đóng vai **chiều suy biến** trong `order_items`, còn ngày, kênh, khách, chiến dịch là khóa trỏ tới các chiều |
| Luật kết hợp | Ví dụ laptop → chuột ở mục 1.4.1 |
| Data mart / view tổng hợp | View `monthly_pnl` (lãi lỗ theo tháng) |
| Siêu dữ liệu | Bảng `metadata`, file `manifest.json` của tài liệu, file kê khai nguồn ảnh |
| Khai phá văn bản | Tìm đoạn tài liệu liên quan cho câu hỏi |
| Phân lớp | Chọn hướng xử lý cho câu hỏi (trả lời, hỏi lại, từ chối…) |
| Đánh giá, chống rò rỉ | Các bộ câu hỏi chia development / validation / held-out |

## Tiểu kết Chương 1

Chương 1 đã trình bày:

- Kho dữ liệu là nơi tổ chức dữ liệu cho phân tích, khác với CSDL giao dịch. Kho có kiến trúc nhiều tầng, dùng mô hình nhiều chiều (bảng sự kiện, bảng chiều) và các thao tác OLAP.
- Khai phá dữ liệu là bước tìm mẫu trong quá trình KDD. Có thể phân loại theo mục đích, loại dữ liệu, kỹ thuật và cách học. Quy trình thực hiện theo KDD hoặc CRISP-DM, trong đó tiền xử lý và đánh giá đúng cách là hai khâu quan trọng nhất.
- Đề tài dùng hai nhánh: khai phá văn bản và truy xuất thông tin kết hợp phân lớp (cho chatbot), và khai phá giao dịch gồm phân cụm và luật kết hợp (cho trợ lý quản trị). Chương 2 sẽ đi sâu vào các thuật toán của hai nhánh này.

# CHƯƠNG 2. CÁC PHƯƠNG PHÁP KHAI PHÁ DỮ LIỆU CÙNG NHÁNH VỚI ĐỀ TÀI

## 2.1. Xác định nhánh thuật toán của đề tài

Đề tài phải giải ba nhóm bài toán khai phá dữ liệu. Hai nhóm đầu là khai phá văn bản cho chatbot:

1. **Bài toán phân lớp ý định (intent classification):** đọc câu hỏi và quyết định nó thuộc loại nào: cần tra tài liệu để trả lời, cần hỏi lại vì chưa rõ, nằm ngoài phạm vi cửa hàng, đòi thông tin nội bộ (phải từ chối), hay muốn gặp nhân viên. Đây là bài toán **phân lớp có giám sát**.
2. **Bài toán xếp hạng tài liệu (document ranking):** trong 144 tài liệu đang hiệu lực (chia thành 433 đoạn nhỏ), tìm ra vài đoạn liên quan nhất với câu hỏi. Đây là bài toán **truy xuất thông tin**, dựa trên **độ tương tự** giữa câu hỏi và đoạn văn.
3. **Khai phá giao dịch bán hàng** cho quản trị viên: mô tả xu hướng doanh thu theo thời gian, chia khách hàng thành nhóm theo hành vi mua (**phân cụm**), và tìm các nhóm hàng hay được mua cùng nhau (**luật kết hợp**). Đây là các bài toán **khai phá mô tả**, không có nhãn để học.

Hai bài toán khai phá văn bản có chung các bước: tiền xử lý văn bản, biến văn bản thành vector, rồi đo khoảng cách hoặc độ tương tự. Chương này lần lượt trình bày từng bước, và với mỗi bước giới thiệu các thuật toán cùng nhánh, kể cả những thuật toán đề tài không chọn, để thấy vì sao đề tài chọn cách hiện tại.

Hình 2.1 gom các thuật toán của ba nhóm theo nhánh; ô viền đậm là thuật toán đề tài dùng. Mục 2.2–2.8 trình bày nhánh khai phá văn bản, mục 2.9–2.11 trình bày nhánh khai phá giao dịch, mục 2.12 nói về kiến trúc hỏi đáp và kiểm soát sai số, mục 2.13 tổng hợp lý do chọn.

![Hình 2.1. Các nhánh thuật toán của đề tài; ô viền đậm là thuật toán được dùng](hinh/h2_7_nhanh_thuat_toan.png)

Hình 2.2 tóm tắt các bước khai phá văn bản mà phần tiếp theo trình bày lần lượt.

![Hình 2.2. Các bước khai phá văn bản dùng trong truy xuất thông tin](hinh/h2_1_quy_trinh_khai_pha_van_ban.png)

## 2.2. Tiền xử lý văn bản tiếng Việt

Máy tính không hiểu chữ, chỉ hiểu số. Trước khi biến chữ thành số, cần làm sạch và chuẩn hóa văn bản.

### 2.2.1. Chuẩn hóa Unicode và chữ thường

Một chữ có dấu như "ệ" có thể được lưu theo hai cách: một ký tự ghép sẵn (dạng NFC), hoặc chữ "e" cộng với các dấu rời (dạng NFD). Mắt người thấy giống hệt, nhưng máy so sánh thì thấy khác. Vì vậy bước đầu tiên là đưa mọi văn bản về cùng một dạng, sau đó chuyển hết sang chữ thường.

### 2.2.2. Bỏ dấu

Người dùng hay gõ không dấu: "bao hanh laptop" thay vì "bảo hành laptop". Nếu tài liệu có dấu mà câu hỏi không dấu thì so khớp từ sẽ trượt. Đề tài xử lý bằng cách **bỏ dấu cả hai phía** khi so khớp từ khóa: tách chữ về dạng NFD, xóa các ký tự dấu, đổi "đ" thành "d".

```python
def normalize(text):
    text = unicodedata.normalize('NFD', text.lower().replace('đ', 'd'))
    return ''.join(c for c in text if unicodedata.category(c) != 'Mn')
# "Bảo hành Laptop"  →  "bao hanh laptop"
```

> **Điểm kỹ thuật – cái giá của việc bỏ dấu:** bỏ dấu làm nhiều từ khác nghĩa trở nên giống nhau ("bán" và "bàn" đều thành "ban"). Vì vậy đề tài **chỉ bỏ dấu ở phần so khớp từ khóa** (TF-IDF, BM25). Phần vector nhúng vẫn dùng câu có dấu đầy đủ để giữ đúng nghĩa.

### 2.2.3. Tách từ (tokenization)

Tiếng Anh tách từ bằng dấu cách là gần đủ. Tiếng Việt thì khác: dấu cách tách **âm tiết**, không tách **từ**. "Máy tính xách tay" là một từ gồm 4 âm tiết. Có hai cách làm:

- **Tách theo âm tiết**, rồi dùng **n-gram** (ghép n âm tiết liền nhau) để giữ được từ ghép. Với n-gram 1–2, câu "bảo hành laptop" cho các đơn vị: "bảo", "hành", "laptop", "bảo hành", "hành laptop". Đề tài dùng cách này cho TF-IDF.
- **Tách từ bằng công cụ riêng cho tiếng Việt**, như `pyvi`, cho ra "bảo_hành laptop". Đề tài dùng cách này trước khi đưa câu vào mô hình vector nhúng, vì mô hình PhoBERT được huấn luyện trên văn bản đã tách từ.

Đề tài giữ lại các mã có gạch ngang như "C-BTS", "B12M-081SG" thành một token, vì đây là mã khuyến mãi hoặc mã máy, không được cắt rời.

Tách từ không phải lúc nào cũng có lợi. Dao và cộng sự (VinAI) [38] dựng bộ dữ liệu PhoATIS (5.871 câu, 28 ý định, 82 loại thông tin cần trích) cho bài toán nhận diện ý định tiếng Việt. Kết luận của họ: với bài toán nhận diện ý định và trích thông tin, tách từ tự động và PhoBERT **kém hiệu quả hơn** so với ở các bài toán tiếng Việt khác; mô hình làm trên âm tiết không thua mô hình làm trên từ đã tách. Vì vậy đề tài chỉ tách từ cho bước vector nhúng (mô hình bắt buộc), còn TF-IDF và BM25 làm việc trên âm tiết.

### 2.2.4. Sửa lỗi gõ và từ viết tắt

Người dùng hay viết tắt: "bh" (bảo hành), "ko" hoặc "k" (không), "hd" (hóa đơn). Đề tài có một bảng viết tắt nhỏ để mở rộng trước khi tìm. Với lỗi gõ, đề tài so mỗi từ (từ 4 chữ cái trở lên) với kho từ vựng của tài liệu bằng thư viện `difflib`. Nếu có **đúng một** từ trong kho đủ giống (độ giống từ 0,75 đến 0,85 tùy độ dài) thì sửa theo từ đó; có nhiều ứng viên thì giữ nguyên, để tránh sửa sai.

> **Điểm kỹ thuật:** việc sửa lỗi chỉ dùng cho **phần tìm kiếm**. Câu hỏi gốc của người dùng không bị thay đổi, và các con số không bao giờ bị "sửa".

### 2.2.5. Từ dừng (stop words)

Từ dừng là các từ xuất hiện ở hầu hết mọi câu nhưng ít mang nghĩa: "là", "và", "của", "thì". Nhiều hệ thống bỏ chúng đi. Đề tài **không bỏ** từ dừng một cách cứng nhắc. Lý do là TF-IDF và BM25 đã tự giảm trọng số của các từ xuất hiện khắp nơi (xem mục 2.3.2), còn bỏ cứng có thể làm mất nghĩa, ví dụ chữ "không" trong "có trả góp không".

## 2.3. Biểu diễn văn bản

### 2.3.1. Túi từ (Bag of Words)

Cách đơn giản nhất: lập danh sách mọi từ có trong kho tài liệu (gọi là **từ vựng**), rồi biểu diễn mỗi văn bản bằng một vector đếm số lần mỗi từ xuất hiện. Thứ tự từ bị bỏ qua, như đổ tất cả từ vào một cái túi.

Ví dụ với từ vựng [bảo, hành, laptop, gaming]:

- "bảo hành laptop" → (1, 1, 1, 0)
- "laptop gaming" → (0, 0, 1, 1)

Nhược điểm: từ nào cũng được coi quan trọng như nhau. Từ "laptop" có ở mọi tài liệu về laptop nên chẳng giúp phân biệt được gì, nhưng vẫn được tính điểm như từ "bảo hành".

### 2.3.2. TF-IDF

TF-IDF sửa nhược điểm trên bằng cách nhân hai thành phần [11], [12]:

```math
\mathrm{TF}(t, d) = \frac{\text{số lần từ } t \text{ xuất hiện trong } d}{\text{tổng số từ của } d}
\mathrm{IDF}(t) = \ln \frac{N}{\mathrm{df}(t)}
\mathrm{TF\text{-}IDF}(t, d) = \mathrm{TF}(t, d) \times \mathrm{IDF}(t)
```

Trong đó N là tổng số tài liệu, df(t) là số tài liệu có chứa từ t.

Ý nghĩa:

- **TF** (tần suất từ): từ xuất hiện nhiều trong tài liệu này thì quan trọng với tài liệu này.
- **IDF** (nghịch đảo tần suất tài liệu): từ xuất hiện trong càng nhiều tài liệu thì càng ít giá trị phân biệt. Từ có ở **mọi** tài liệu thì IDF = ln(1) = 0.

**Ví dụ tính tay.** Kho có 3 tài liệu (đã bỏ dấu):

- D1 = "laptop gaming ram 16gb man hinh 144hz" (7 từ)
- D2 = "chinh sach bao hanh laptop 24 thang tai cua hang" (10 từ)
- D3 = "ram ddr5 toc do cao cho laptop gaming" (8 từ)

Câu hỏi q = "bao hanh laptop".

*Bảng 2.1. Tính IDF cho các từ trong câu hỏi*

| Từ | df (số tài liệu chứa) | IDF = ln(3/df) |
|---|---|---|
| bao | 1 (chỉ D2) | ln 3 = 1,0986 |
| hanh | 1 (chỉ D2) | 1,0986 |
| laptop | 3 (cả ba) | ln 1 = 0 |

**Bản đơn giản hóa: cộng TF-IDF của các từ trong câu hỏi.** Điểm của D2 = (1/10)×1,0986 + (1/10)×1,0986 + (1/10)×0 = **0,2197**. D1 và D3 không chứa "bao", "hanh" nên được **0**. Như vậy D2 (tài liệu bảo hành) đứng đầu, đúng như mong đợi.

**Bản đúng quy trình: cosine giữa hai vector TF-IDF** (mô hình không gian vector, mục 2.5.1). Vector câu hỏi chỉ có hai số khác 0: "bao" và "hanh", mỗi số bằng (1/3) × 1,0986 = 0,3662. Vector D2 có 9 số bằng (1/10) × 1,0986 = 0,1099 (9 từ chỉ có ở D2) và số 0 ở chỗ "laptop".

```text
q · D2   = 0,3662 × 0,1099 + 0,3662 × 0,1099      = 0,0805
‖q‖      = 0,3662 × √2                            = 0,5179
‖D2‖     = 0,1099 × √9                            = 0,3296
cos(q, D2) = 0,0805 / (0,5179 × 0,3296)           = 0,4714
cos(q, D1) = cos(q, D3) = 0      (không có từ chung nào có IDF > 0)
```

Hai cách cho cùng thứ tự ở ví dụ này. Cosine còn chia cho độ dài vector, nên tài liệu dài không được lợi chỉ vì có nhiều từ.

Hình 2.3 là ma trận TF-IDF đầy đủ của ba tài liệu trên một phần từ vựng: cột "laptop" toàn số 0 vì từ này có ở mọi tài liệu.

![Hình 2.3. Ma trận TF-IDF của ba tài liệu ví dụ](hinh/h2_8_tfidf_ma_tran.png)

Ví dụ cũng cho thấy một điểm yếu: từ "laptop" có IDF = 0, tức là bị bỏ hẳn. Nếu câu hỏi chỉ là "laptop" thì không tài liệu nào có điểm. BM25 ở mục 2.5.2 khắc phục điểm này.

> **Điểm kỹ thuật – TF-IDF trong thư viện:** đề tài dùng `TfidfVectorizer` của scikit-learn [37] với n-gram 1–2. Thư viện này dùng IDF "làm trơn" `ln((1+N)/(1+df)) + 1`, nên từ có ở mọi tài liệu vẫn được IDF = 1 thay vì 0. Sau đó mỗi vector được chuẩn hóa về độ dài 1, để tài liệu dài không được lợi chỉ vì dài.

### 2.3.3. Vector nhúng (embedding)

TF-IDF chỉ so **mặt chữ**. Câu "máy này pin trâu không" và tài liệu "thời lượng sử dụng lên tới 10 giờ" không có từ nào chung, nên TF-IDF cho điểm 0, dù nghĩa rất liên quan. Vector nhúng giải quyết bằng cách biểu diễn **nghĩa** chứ không phải mặt chữ.

Các bước phát triển:

1. **Word2Vec, GloVe (2013–2014):** mỗi từ có một vector cố định, học từ việc từ nào hay đứng cạnh từ nào. "vua" − "đàn ông" + "phụ nữ" ≈ "nữ hoàng". Nhược điểm: một từ chỉ có một vector, dù từ đó nhiều nghĩa ("đường" ăn hay "đường" đi).
2. **BERT (2018) [16]:** mô hình transformer đọc **cả câu** rồi mới cho vector của từng từ, nên cùng một từ trong hai ngữ cảnh khác nhau có vector khác nhau. BERT được huấn luyện bằng cách che bớt từ trong câu rồi bắt đoán lại (học tự giám sát).
3. **PhoBERT (2020) [10]:** BERT huấn luyện riêng trên 20 GB văn bản tiếng Việt, đã tách từ. Cho kết quả tốt hơn mô hình đa ngôn ngữ trên các bài toán tiếng Việt.
4. **Sentence-BERT (2019) [15]:** tinh chỉnh BERT để vector **của cả câu** có ý nghĩa: hai câu cùng nghĩa thì vector gần nhau. Vector câu thường lấy bằng **trung bình cộng** vector các từ (mean pooling).

Đề tài dùng mô hình **vietnamese-embedding** [32]: một Sentence-BERT xây trên PhoBERT, cho mỗi câu một vector **768 số**. Vector được chuẩn hóa về độ dài 1 (chuẩn L2), nên phép nhân vô hướng giữa hai vector chính bằng cosine của góc giữa chúng.

> **Điểm kỹ thuật – giới hạn độ dài là 256 token, không phải 512:** hai file cấu hình của mô hình [49] ghi hai con số khác nhau. File `sentence_bert_config.json` ghi `max_seq_length = 512`, nhưng file `config.json` ghi `max_position_embeddings = 258`, tức bảng vị trí của mô hình chỉ có 258 ô. Mô hình kiểu RoBERTa (PhoBERT thuộc loại này) dành 2 ô cho ký hiệu đặc biệt, nên đọc được tối đa **258 − 2 = 256 token**. Đưa vào dài hơn sẽ lỗi, vì vị trí thứ 257 không có trong bảng. Code của đề tài lấy con số thật từ mô hình: `limit = min(512, model.config.max_position_embeddings − 2) = 256` (file `scripts/vietnamese_embedding_service.py`). Phần vượt 256 token bị cắt và không được tính vào vector; mỗi đoạn có cờ `truncated` ghi lại việc này.

Con số 256 token là lý do đề tài chia đoạn **100 từ** khi bật vector nhúng, thay vì 180 từ. Đo trên 144 tài liệu đang hiệu lực, bằng chính bộ tách token của mô hình (sau khi tách từ bằng `pyvi`): mỗi "từ" (đếm theo dấu cách, tức là âm tiết) trung bình thành khoảng 1,85 token, vì chữ hiếm, số và mã sản phẩm bị cắt thành nhiều mảnh.

*Bảng 2.2. Độ dài đoạn theo token và tỉ lệ đoạn bị cắt*

| Giới hạn | Số đoạn | Trung vị số token | 95% số đoạn dưới | Dài nhất | Số đoạn vượt 256 token |
|---|---|---|---|---|---|
| 100 từ | 433 | 136 | 268 | 368 | 25 (5,8%) |
| 180 từ | 311 | 145 | 414 | 522 | 60 (19,3%) |

Với đoạn 180 từ, gần một phần năm số đoạn bị cắt mất phần cuối; với đoạn 100 từ chỉ còn 5,8%. Số 25 đoạn bị cắt cũng khớp với số đoạn có cờ `truncated` trong bộ nhớ đệm vector của hệ thống.

**Vì sao chọn mô hình dựa trên PhoBERT.** Bộ đánh giá VN-MTEB [39] (41 bộ dữ liệu, 6 loại tác vụ, 18 mô hình) cho thấy các mô hình lớn hơn, dùng mã hóa vị trí xoay (RoPE), làm tốt hơn các mô hình dùng vị trí tuyệt đối như kiểu BERT. Các lựa chọn mạnh hơn gồm bge-m3 [51] (khoảng 568 triệu tham số, đọc được 8.192 token) và multilingual-e5 [52]. Đề tài vẫn chọn vietnamese-embedding vì: (1) nhẹ, khoảng 135 triệu tham số, file 540 MB, chạy được trên CPU của máy cá nhân cùng lúc với Qwen3 4B; (2) huấn luyện riêng cho tiếng Việt; (3) giới hạn 256 token không phải vấn đề lớn khi đoạn đã được chia 100 từ. Đổi sang mô hình RoPE là một hướng cải tiến, cần đo lại trên các bộ câu hỏi trước khi dùng.

## 2.4. Các độ đo tương tự

Khi văn bản đã thành vector, "hai văn bản giống nhau" trở thành "hai vector gần nhau". Có nhiều cách đo:

*Bảng 2.3. Các độ đo tương tự và khoảng cách thường dùng*

| Độ đo | Công thức | Ý nghĩa | Dùng khi |
|---|---|---|---|
| Cosine | cos(a, b) = (a · b) / (‖a‖ × ‖b‖) | Góc giữa hai vector, không quan tâm độ dài | Văn bản (TF-IDF, vector nhúng) |
| Tích vô hướng | a · b = Σ aᵢ × bᵢ | Như cosine nhưng có tính độ dài | Vector đã chuẩn hóa (khi đó bằng cosine) |
| Khoảng cách Euclid | d = √Σ (aᵢ − bᵢ)² | Khoảng cách đường thẳng | Dữ liệu số đã chuẩn hóa thang đo |
| Jaccard | \|A ∩ B\| / \|A ∪ B\| | Tỉ lệ phần chung của hai tập | Tập từ khóa, giỏ hàng |

Hình 2.4 minh họa ý tưởng này trong không gian hai chiều.

![Hình 2.4. Mô hình không gian vector: câu hỏi gần với tài liệu bảo hành hơn tài liệu gaming](hinh/h2_2_khong_gian_vector.png)

**Ví dụ tính cosine** với vector 3 chiều:

```text
q  = (0,8; 0,1; 0,3)      câu hỏi
d1 = (0,7; 0,2; 0,4)      tài liệu cùng chủ đề
d2 = (0,1; 0,9; 0,2)      tài liệu khác chủ đề

q · d1 = 0,56 + 0,02 + 0,12 = 0,70
‖q‖  = √(0,64 + 0,01 + 0,09) = 0,8602
‖d1‖ = √(0,49 + 0,04 + 0,16) = 0,8307
cos(q, d1) = 0,70 / (0,8602 × 0,8307) = 0,9796   → rất giống

cos(q, d2) = 0,2883                                → khác
```

Cosine được ưa dùng cho văn bản vì nó không bị ảnh hưởng bởi độ dài: một tài liệu dài gấp đôi nhưng cùng tỉ lệ từ thì vẫn có cùng hướng, nên cosine bằng nhau.

## 2.5. Các thuật toán xếp hạng tài liệu

### 2.5.1. Mô hình không gian vector với TF-IDF

Mô hình không gian vector (Vector Space Model – Salton) [12] là thuật toán xếp hạng kinh điển:

1. Biến mọi tài liệu thành vector TF-IDF (làm một lần, lưu lại).
2. Biến câu hỏi thành vector TF-IDF bằng cùng từ vựng.
3. Tính cosine giữa câu hỏi và từng tài liệu.
4. Sắp xếp giảm dần, lấy k tài liệu đầu (**top-k**).

Ưu điểm: nhanh, dễ hiểu, không cần huấn luyện. Nhược điểm: chỉ so mặt chữ, không hiểu từ đồng nghĩa.

### 2.5.2. BM25

BM25 (Okapi BM25) do Robertson và cộng sự phát triển, dựa trên mô hình xác suất về độ liên quan [13]. Đây là thuật toán mặc định của nhiều máy tìm kiếm như Elasticsearch, Lucene.

```math
\mathrm{BM25}(D, Q) = \sum_{t \in Q} \mathrm{IDF}(t) \cdot \frac{f(t, D) \cdot (k_1 + 1)}{f(t, D) + k_1 \cdot \left(1 - b + b \cdot \frac{|D|}{\mathrm{avgdl}}\right)}
\mathrm{IDF}(t) = \ln\left(1 + \frac{N - n(t) + 0{,}5}{n(t) + 0{,}5}\right)
```

Trong đó:

- f(t, D): số lần từ t xuất hiện trong tài liệu D;
- |D|: độ dài tài liệu D (số từ); avgdl: độ dài trung bình của các tài liệu;
- n(t): số tài liệu chứa t; N: tổng số tài liệu;
- k₁, b: hai tham số, thường k₁ = 1,2 và b = 0,75.

BM25 cải tiến TF-IDF ở ba điểm:

1. **Bão hòa tần suất (tham số k₁):** với TF-IDF, từ xuất hiện 10 lần được điểm gấp 10 lần xuất hiện 1 lần. Với BM25, phần tần suất tăng chậm dần rồi chạm trần là k₁ + 1 = 2,2. Lý do: một tài liệu nhắc "bảo hành" 10 lần không liên quan hơn gấp 10 lần tài liệu nhắc 1 lần.
2. **Chuẩn hóa độ dài (tham số b):** tài liệu dài tự nhiên chứa nhiều từ hơn. Với b = 0,75, tài liệu dài hơn trung bình bị giảm điểm, tài liệu ngắn hơn được tăng điểm. Khi b = 0 thì bỏ hẳn phần chuẩn hóa này.
3. **IDF luôn dương:** nhờ "1 +" trong logarit, từ có ở mọi tài liệu vẫn được một chút điểm, không bị về 0 như TF-IDF cổ điển.

Hình 2.5 vẽ hai cải tiến đầu: phần điểm theo tần suất chạm trần 2,2, và tài liệu dài hơn trung bình bị giảm điểm khi b = 0,75.

![Hình 2.5. BM25: bão hòa tần suất (trái) và chuẩn hóa độ dài (phải), k1 = 1,2](hinh/h2_9_bm25_bao_hoa.png)

> **Điểm kỹ thuật – có nhiều phiên bản BM25, đề tài dùng bản nào:** công thức IDF có "1 +" ở trên là bản của Lucene và Elasticsearch [47]. Bản gốc của Robertson [13] là IDF(t) = ln((N − n(t) + 0,5) / (n(t) + 0,5)), **không có "1 +"**. Với bản gốc, từ có ở hơn một nửa số tài liệu sẽ có IDF âm, tức là càng chứa từ đó thì điểm càng thấp. Thư viện `rank_bm25` (lớp `BM25Okapi`) [48] dùng bản gốc, rồi thay các IDF âm bằng một giá trị sàn nhỏ (epsilon × IDF trung bình). Đề tài **không dùng thư viện** mà tự cài BM25 trong hàm `bm25_scores` của file `shopbot/retrieval.py`, theo bản Lucene có "1 +", với k₁ = 1,2 và b = 0,75. Công thức trong mục này và ví dụ tính tay dưới đây đều đúng với code đó (code rút gọn ở mục 3.2.4).

**Ví dụ tính tay** với cùng ba tài liệu ở mục 2.3.2 (N = 3, avgdl = (7 + 10 + 8)/3 = 8,333):

*Bảng 2.4. IDF theo công thức BM25*

| Từ | n(t) | IDF = ln(1 + (3 − n + 0,5)/(n + 0,5)) |
|---|---|---|
| bao | 1 | ln(1 + 2,5/1,5) = 0,9808 |
| hanh | 1 | 0,9808 |
| laptop | 3 | ln(1 + 0,5/3,5) = 0,1335 |

Với D2 (|D| = 10, mỗi từ xuất hiện 1 lần), phần mẫu số là 1 + 1,2 × (0,25 + 0,75 × 10/8,333) = 2,38:

```text
bao    : 0,9808 × (1 × 2,2) / 2,38 = 0,9066
hanh   : 0,9066
laptop : 0,1335 × 2,2 / 2,38       = 0,1234
BM25(D2) = 1,9366
```

*Bảng 2.5. Kết quả xếp hạng bằng BM25 so với TF-IDF cổ điển*

| Tài liệu | TF-IDF cổ điển | BM25 | Ghi chú |
|---|---|---|---|
| D2 (chính sách bảo hành) | 0,2197 | **1,9366** | Đứng đầu ở cả hai cách |
| D1 (laptop gaming, 7 từ) | 0 | 0,1429 | BM25 vẫn cho điểm vì có "laptop" |
| D3 (RAM DDR5, 8 từ) | 0 | 0,1358 | D3 dài hơn D1 nên điểm thấp hơn một chút |

Kết quả cho thấy: BM25 vẫn xếp D2 lên đầu với khoảng cách rất xa, đồng thời phân biệt được D1 và D3 (TF-IDF cổ điển coi chúng bằng nhau ở 0). D3 dài hơn D1 nên bị phạt nhẹ nhờ tham số b.

> **Điểm kỹ thuật – vì sao đề tài giữ cả TF-IDF lẫn BM25:** hai cách chuẩn hóa khác nhau. TF-IDF có n-gram 2 từ nên bắt tốt cụm từ ("bao hanh"), còn BM25 tách token giữ nguyên mã có gạch ngang ("c-bts", "b12m-081sg") nên bắt tốt mã sản phẩm và mã khuyến mãi. Khi trộn thứ hạng (mục 2.5.4), mỗi cách bù chỗ yếu của cách kia.

### 2.5.3. Truy xuất dày (dense retrieval) và xếp hạng lại

TF-IDF và BM25 được gọi là **truy xuất thưa (sparse retrieval)**, vì vector có hàng chục nghìn chiều (mỗi từ một chiều) nhưng gần như toàn số 0. Dùng vector nhúng 768 chiều, chiều nào cũng có giá trị, thì gọi là **truy xuất dày (dense retrieval)** [17].

![Hình 2.6. Bi-encoder mã hóa riêng từng bên; cross-encoder đọc cả câu hỏi và đoạn văn cùng lúc](hinh/h2_4_bi_cross_encoder.png)

Có hai kiến trúc (Hình 2.6):

- **Bi-encoder:** mã hóa câu hỏi và đoạn văn **riêng rẽ** thành hai vector, rồi tính cosine. Vector của đoạn văn tính trước một lần và lưu lại, nên khi có câu hỏi mới chỉ cần mã hóa câu hỏi. Đây là cách dùng để **tìm** trong kho lớn. Đề tài dùng cách này.
- **Cross-encoder:** đưa **cả câu hỏi và đoạn văn** vào mô hình cùng lúc, mô hình so từng từ của hai bên rồi cho một điểm liên quan [18]. Thường dùng để **xếp lại** vài chục ứng viên đã tìm bằng bi-encoder, vì mỗi cặp cần một lượt tính riêng. Đề tài có bộ xếp lại tùy chọn (`evidence_reranker`): chỉ bật khi cấu hình `RAG_EVIDENCE_RERANK=1`, mặc định là tắt; kết quả offline chưa chứng minh nó giúp mọi nhóm câu hỏi.

Khi kho rất lớn (hàng triệu đoạn), tính cosine với từng đoạn quá chậm. Khi đó người ta dùng **tìm láng giềng gần đúng (Approximate Nearest Neighbor – ANN)**, như đồ thị HNSW [19] hoặc thư viện FAISS: chấp nhận đôi khi sót một kết quả để đổi lấy tốc độ nhanh gấp hàng trăm lần. Kho của đề tài chỉ khoảng 430 đoạn, nên **tính đúng với từng đoạn** vẫn nhanh, không cần ANN. Vector được lưu đệm (cache) theo mã băm của nội dung đoạn, nên chỉ đoạn mới hoặc đoạn bị sửa mới phải tính lại.

### 2.5.4. Trộn nhiều cách xếp hạng (rank fusion)

Mỗi cách xếp hạng có điểm mạnh riêng:

- TF-IDF giỏi cụm từ.
- BM25 giỏi mã sản phẩm, từ hiếm.
- Vector nhúng giỏi từ đồng nghĩa, cách hỏi khác mặt chữ.

Kết hợp chúng gọi là **truy xuất lai (hybrid retrieval)**. Vấn đề là ba cách cho điểm theo ba thang khác nhau: cosine TF-IDF từ 0 đến 1, BM25 có thể lên 5–10, cosine vector nhúng thường từ 0,3 đến 0,9. Cộng thẳng thì BM25 lấn át hết.

Có hai hướng giải quyết:

1. **Trộn theo điểm (CombSUM, tổ hợp lồi):** chuẩn hóa điểm của mỗi cách về [0, 1] rồi cộng có trọng số. Có thể tốt hơn nếu chỉnh trọng số kỹ, nhưng phải có dữ liệu để chỉnh, và trọng số tốt cho bộ này chưa chắc tốt cho bộ khác.
2. **Trộn theo thứ hạng (Reciprocal Rank Fusion – RRF)** [14]: bỏ qua điểm, chỉ dùng **thứ hạng**.

```math
\mathrm{RRF}(d) = \sum_{r \in R} \frac{1}{k + \mathrm{hạng}_r(d)}
```

Trong đó R là tập các bảng xếp hạng; hạng_r(d) là vị trí của d trong bảng r (bắt đầu từ 1); k là hằng số, Cormack và cộng sự đề xuất k = 60.

Hằng số k = 60 làm chênh lệch giữa hạng 1 và hạng 2 không quá lớn, nên một đoạn **được nhiều cách xếp khá cao** sẽ thắng một đoạn **chỉ được một cách xếp hạng 1**.

![Hình 2.7. Ví dụ trộn thứ hạng RRF với ba bảng xếp hạng](hinh/h2_5_tron_thu_hang_rrf.png)

**Ví dụ tính tay** (Hình 2.7). Bốn đoạn A, B, C, D được ba cách xếp như sau:

*Bảng 2.6. Tính điểm RRF*

| Đoạn | Hạng TF-IDF | Hạng BM25 | Hạng vector | Điểm RRF |
|---|---|---|---|---|
| A | 1 | 2 | 3 | 1/61 + 1/62 + 1/63 = 0,04840 |
| B | 2 | 1 | 2 | 1/62 + 1/61 + 1/62 = **0,04865** |
| C | 3 | 4 | 1 | 1/63 + 1/64 + 1/61 = 0,04789 |
| D | 4 | 3 | 4 | 1/64 + 1/63 + 1/64 = 0,04712 |

Đoạn B không đứng đầu ở TF-IDF hay vector, nhưng đứng thứ 1 hoặc 2 ở cả ba bảng, nên lên đầu sau khi trộn. Đoạn C được vector xếp hạng 1, nhưng hai cách kia xếp thấp, nên chỉ đứng thứ ba.

> **Điểm kỹ thuật – vì sao đề tài chọn RRF:** RRF không cần dữ liệu để chỉnh trọng số, không cần chuẩn hóa điểm, và khi một nguồn bị lỗi (ví dụ dịch vụ vector không chạy) thì chỉ cần bỏ bảng đó ra. Cormack và cộng sự cho thấy RRF tốt hơn từng hệ thống riêng lẻ và tốt hơn phương pháp Condorcet trên nhiều bộ dữ liệu TREC [14].

### 2.5.5. Chia đoạn tài liệu (chunking)

Một bài báo tiếng Việt năm 2026 về chatbot hỏi đáp tài liệu kỹ thuật cũng mô tả quy trình hai pha: lập chỉ mục trước, rồi khi có câu hỏi thì truy xuất, xếp hạng lại và đưa đoạn liên quan vào câu trả lời. Tác giả so sánh truy xuất theo từ khóa, vector và cách kết hợp; trong bộ 25 câu viễn thông của bài, reranker cải thiện Hit@1 [56]. Đây là ví dụ cùng hướng kỹ thuật, không phải phép so sánh trực tiếp với dữ liệu bán lẻ TechStore.

Các thuật toán xếp hạng ở trên không chấm cả tài liệu mà chấm từng **đoạn**. Lý do: tài liệu dài thường bàn nhiều ý, trong khi câu hỏi chỉ cần một ý; mô hình vector nhúng có giới hạn độ dài (256 token, mục 2.3.3); và bước trả lời chỉ đọc được vài đoạn. Cách chia đoạn vì vậy ảnh hưởng trực tiếp tới việc tìm đúng.

*Bảng 2.7. Các cách chia đoạn tài liệu*

| Cách chia | Làm thế nào | Ưu điểm | Nhược điểm |
|---|---|---|---|
| Theo số từ (hoặc số token) cố định | Cắt mỗi n từ một lần | Đơn giản, đoạn đều nhau | Hay cắt ngang câu, ngang bảng |
| Theo câu | Gom các câu liền nhau đến khi đủ độ dài | Không cắt ngang câu | Đoạn dài ngắn không đều |
| Theo nghĩa (semantic) | Dùng vector nhúng của từng câu, cắt ở chỗ hai câu liền nhau khác nghĩa nhiều | Mỗi đoạn một ý | Tốn công tính vector khi lập chỉ mục |
| Theo cấu trúc | Cắt theo tiêu đề, đoạn văn, bảng | Giữ được ngữ cảnh "đoạn này thuộc mục nào" | Cần tài liệu có cấu trúc rõ |
| Có chồng lấn (overlap) | Đoạn sau lặp lại vài câu cuối của đoạn trước | Ý nằm ở ranh giới không bị mất | Nhiều đoạn hơn, tốn chỗ và thời gian lập chỉ mục |

Bennani và Moslonka (2026) [40] so sánh các cách này cho bài toán hỏi đáp có truy xuất. Ba kết luận chính: **chồng lấn không giúp gì đo được mà còn tăng chi phí lập chỉ mục**; **chia theo câu là cách lợi nhất về chi phí**, cho kết quả ngang chia theo nghĩa khi ngữ cảnh đến khoảng 5.000 token; và chất lượng tụt khi ngữ cảnh đưa cho mô hình vượt khoảng 2.500 token.

> **Liên hệ đề tài:** hàm `chunk_document` (file `shopbot/chunking.py`) chia **theo cấu trúc rồi theo câu**, không có chồng lấn. Cụ thể: cắt theo tiêu đề; mỗi đoạn mang đường dẫn tiêu đề ở đầu ("Chính sách bảo hành > Điều kiện"); bảng được chia theo nhóm dòng và lặp lại dòng tiêu đề của bảng; đoạn văn dài được gom theo câu đến khi gần chạm giới hạn 100 từ (180 từ khi không dùng vector nhúng); chỉ câu dài bất thường mới bị cắt theo số từ, và không bỏ mất từ nào. Cách làm này khớp với kết luận của [40]: không tốn chi phí cho chồng lấn, không cắt ngang câu. Giới hạn 100 từ được chọn theo số token đo được ở Bảng 2.2.

### 2.5.6. Các hướng khác cùng nhánh

Một số kỹ thuật truy xuất khác thuộc cùng nhánh, đề tài chưa dùng:

- **Mở rộng câu hỏi (query expansion), thuật toán Rocchio [43]:** thêm vào câu hỏi những từ hay đi cùng trong các tài liệu tìm được đầu tiên, rồi tìm lại. Ví dụ câu hỏi "pin trâu" được thêm "thời lượng", "giờ sử dụng". Đề tài mới làm một phần nhỏ của ý này: mở rộng từ viết tắt ("bh" → "bảo hành").
- **SPLADE [41] (truy xuất thưa có học):** vẫn là vector thưa như BM25, nhưng trọng số mỗi từ do mô hình transformer học ra, và mô hình còn tự thêm các từ liên quan không có trong câu. Có được cái lợi của so khớp từ khóa (nhanh, giải thích được) lẫn hiểu nghĩa.
- **ColBERT [42] (tương tác muộn):** nằm giữa bi-encoder và cross-encoder. Mỗi **từ** của đoạn văn có một vector, tính trước và lưu lại; khi có câu hỏi, mỗi từ của câu hỏi tìm từ giống nhất trong đoạn rồi cộng điểm. Chính xác gần cross-encoder nhưng vẫn tìm được trong kho lớn, đổi lại tốn chỗ lưu hơn nhiều.

## 2.6. Các thuật toán phân lớp cùng nhánh

### 2.6.1. Bài toán phân lớp ý định

- **Đầu vào:** câu hỏi (kèm vai trò người hỏi và vài lượt hội thoại trước).
- **Đầu ra:** một nhãn trong tập nhãn cố định. Trong đề tài, các nhãn chính là: `answer` (tra tài liệu để trả lời), `clarify` (hỏi lại vì chưa rõ), `outside` (ngoài phạm vi), `deferred` (cần công cụ chưa có), `live_product` (cần giá/tồn kho thời gian thực, đặt hàng), `handoff` (gặp nhân viên), `denied` (từ chối vì là thông tin nội bộ).
- **Dữ liệu học:** các cặp (câu hỏi, nhãn đúng).

**Nhãn bị lệch (mất cân bằng).** Phần lớn câu hỏi là câu cần tra tài liệu để trả lời; các nhãn khác rất hiếm. Trong dữ liệu huấn luyện router v5 (640 câu), nhãn `answer` chiếm 530 câu (82,8%), còn `handoff` chỉ có 4 câu và `live_product` 6 câu. Trên 810 câu hỏi development của các bộ đánh giá mở, `answer` chiếm 679 câu (83,8%). Một mô hình chỉ luôn đoán `answer` đã đúng 83,8%, nên **độ chính xác chung (accuracy) không nói được mô hình có tốt hay không**. Cách đo và cách xử lý nhãn lệch ở mục 2.8.1.

Dưới đây là các thuật toán phân lớp kinh điển. kNN, Naive Bayes, SVM và C4.5/CART nằm trong danh sách 10 thuật toán khai phá dữ liệu tiêu biểu [6]. Hồi quy logistic không có trong danh sách đó, nhưng được trình bày vì đây là mốc so sánh chuẩn cho bài toán phân loại văn bản.

### 2.6.2. k láng giềng gần nhất (kNN)

Hình 2.8 minh họa kNN với k = 5.

![Hình 2.8. kNN với k = 5: câu hỏi mới được gán nhãn theo đa số trong 5 điểm gần nhất](hinh/h2_3_knn.png)

**Ý tưởng:** "Gần mực thì đen". Câu hỏi mới giống những câu hỏi nào đã có nhãn, thì có lẽ cùng nhãn với chúng [20].

**Thuật toán:**

1. Biến mọi câu hỏi có nhãn thành vector (TF-IDF hoặc vector nhúng).
2. Với câu hỏi mới, tính khoảng cách (hoặc cosine) tới mọi câu đã có nhãn.
3. Lấy k câu gần nhất.
4. Gán nhãn chiếm đa số trong k câu đó. Có thể cho câu gần hơn phiếu nặng hơn (kNN có trọng số).

**Ưu điểm:** không cần huấn luyện, thêm ví dụ mới là dùng được ngay, giải thích dễ ("vì giống 5 câu này").
**Nhược điểm:** chậm khi dữ liệu lớn (phải so với mọi điểm); nhạy với việc chọn k và cách đo khoảng cách; kém khi các nhãn có số mẫu chênh lệch nhiều.
**Chọn k:** thường thử nhiều giá trị lẻ (3, 5, 7…) trên tập kiểm định. k nhỏ thì dễ bị nhiễu, k lớn thì ranh giới bị nhòe.

> **Liên hệ đề tài:** việc **tìm tài liệu** bằng cosine chính là phiên bản "không bỏ phiếu" của kNN: lấy k đoạn gần câu hỏi nhất. Vì vậy truy xuất thông tin và kNN cùng một nhánh dựa trên khoảng cách.

### 2.6.3. Naive Bayes đa thức

**Ý tưởng:** dùng định lý Bayes để tính xác suất câu hỏi thuộc mỗi nhãn, với giả định "ngây thơ" rằng các từ xuất hiện độc lập với nhau [29].

```math
P(c \mid \text{câu}) \propto P(c) \cdot \prod_{i} P(w_i \mid c)
P(w \mid c) = \frac{\mathrm{count}(w, c) + 1}{\mathrm{count}(c) + |V|}
```

Trong đó c là nhãn; count(w, c) là số lần từ w xuất hiện trong các câu của nhãn c; count(c) là tổng số từ của nhãn c; |V| là số từ khác nhau trong dữ liệu học. Phép cộng 1 ở tử số gọi là **làm trơn Laplace**: nó tránh trường hợp một từ chưa từng gặp ở một nhãn làm cả tích bằng 0.

**Ví dụ tính tay.** Dữ liệu học có 4 câu (đã bỏ dấu), hai nhãn CS ("hỏi chính sách") và SP ("hỏi sản phẩm"):

*Bảng 2.8. Dữ liệu học cho ví dụ Naive Bayes*

| Câu | Nhãn |
|---|---|
| bao hanh bao lau | CS |
| bao hanh doi tra | CS |
| laptop ram bao nhieu | SP |
| chuot bao nhieu tien | SP |

Mỗi nhãn có 8 từ, từ vựng có |V| = 10 từ khác nhau, P(CS) = P(SP) = 2/4 = 0,5. Câu mới: "bao hanh laptop".

```text
                 Nhãn CS                         Nhãn SP
P(bao | ·)    = (3 + 1)/(8 + 10) = 4/18       = (2 + 1)/(8 + 10) = 3/18
P(hanh | ·)   = (2 + 1)/18       = 3/18       = (0 + 1)/18       = 1/18
P(laptop | ·) = (0 + 1)/18       = 1/18       = (1 + 1)/18       = 2/18

Điểm CS = 0,5 × 4 × 3 × 1 / 18³ = 6 / 5.832 = 0,001029
Điểm SP = 0,5 × 3 × 1 × 2 / 18³ = 3 / 5.832 = 0,000514
```

Điểm CS gấp đôi điểm SP, nên câu được gán nhãn **CS** (hỏi chính sách). Có thể thấy rõ cách mô hình "cân" từng từ: "laptop" kéo về SP, nhưng "hanh" chỉ có ở CS nên kéo mạnh hơn. Nhờ làm trơn Laplace, "hanh" chưa từng gặp ở SP vẫn được 1/18 thay vì 0; nếu không có bước này, điểm SP sẽ bằng 0 chỉ vì một từ.

**Ưu điểm:** rất nhanh, cần ít dữ liệu, là mốc so sánh tốt cho phân loại văn bản.
**Nhược điểm:** giả định độc lập sai với ngôn ngữ thật ("không" + "được" khác nghĩa hẳn với từng từ riêng); xác suất tính ra thường bị đẩy quá về 0 hoặc 1.

### 2.6.4. Hồi quy logistic (softmax)

**Ý tưởng:** học một trọng số cho mỗi từ ứng với mỗi nhãn; cộng trọng số của các từ trong câu rồi đưa qua hàm softmax để ra xác suất.

```math
z_c = \mathbf{w}_c \cdot \mathbf{x} + b_c
P(c \mid \mathbf{x}) = \frac{e^{z_c}}{\sum_{j} e^{z_j}}
```

Trong đó **x** là vector TF-IDF của câu, z_c là điểm của nhãn c. Hàm softmax biến các điểm thành xác suất có tổng bằng 1.

Mô hình học bằng cách giảm dần **hàm mất mát cross-entropy** qua nhiều vòng (gradient descent). Ưu điểm: nhanh, xác suất đáng tin hơn Naive Bayes, xem được trọng số để biết từ nào quan trọng. Nhược điểm: vẫn chỉ nhìn từng từ riêng lẻ trên vector TF-IDF, không hiểu thứ tự từ.

### 2.6.5. Máy vector hỗ trợ (SVM)

**Ý tưởng:** tìm một siêu phẳng (đường thẳng trong 2 chiều, mặt phẳng trong 3 chiều…) chia hai nhóm sao cho **khoảng cách tới điểm gần nhất của mỗi nhóm là lớn nhất** [21]. Các điểm nằm sát ranh giới gọi là **vector hỗ trợ**; chỉ chúng quyết định vị trí ranh giới.

- Khi dữ liệu không chia được bằng đường thẳng, SVM dùng **hàm nhân (kernel)** để đưa dữ liệu lên không gian nhiều chiều hơn, nơi có thể chia được.
- Với văn bản (vector TF-IDF rất nhiều chiều), SVM tuyến tính thường đã rất tốt. Trước thời học sâu, đây là một trong những thuật toán phân loại văn bản mạnh nhất.
- Nhiều nhãn: huấn luyện nhiều bộ "một nhãn so với phần còn lại".

Hình 2.9 minh họa trên dữ liệu hai chiều.

![Hình 2.9. SVM tuyến tính: đường liền là ranh giới, hai đường đứt là lề, điểm khoanh tròn là vector hỗ trợ](hinh/h2_10_svm.png)

### 2.6.6. Cây quyết định và các phương pháp kết hợp

**Cây quyết định (C4.5 [22], CART [23]):** chia dữ liệu bằng chuỗi câu hỏi có/không, ví dụ "câu có chứa 'bảo hành' không?" → "có chứa tên sản phẩm không?" → nhãn. Mỗi lần chia chọn câu hỏi làm dữ liệu "thuần" nhất, đo bằng **entropy** hoặc **độ vẩn đục Gini**:

```math
\mathrm{Entropy}(S) = -\sum_{i} p_i \log_2 p_i
\mathrm{Gini}(S) = 1 - \sum_{i} p_i^2
\mathrm{IG}(S, A) = \mathrm{Entropy}(S) - \sum_{v} \frac{|S_v|}{|S|}\,\mathrm{Entropy}(S_v)
```

Trong đó p_i là tỉ lệ mẫu thuộc nhãn i trong tập S. **Độ lợi thông tin (information gain – IG)** của một câu hỏi chia A là entropy giảm được sau khi chia; S_v là phần dữ liệu ứng với câu trả lời v. C4.5 chọn câu hỏi chia có IG lớn nhất (chính xác hơn là tỉ số IG, để không thiên vị câu hỏi có nhiều nhánh); CART chọn câu hỏi làm Gini giảm nhiều nhất.

**Ví dụ tính tay.** Có 8 câu hỏi: 4 câu "hỏi chính sách" (CS), 4 câu "hỏi sản phẩm" (SP). So hai câu hỏi chia:

- A₁ = "câu có chứa 'bảo hành' không?": nhánh **có** gồm 3 câu, cả 3 là CS; nhánh **không** gồm 5 câu: 1 CS, 4 SP.
- A₂ = "câu có dấu chấm hỏi không?": nhánh **có** gồm 6 câu: 3 CS, 3 SP; nhánh **không** gồm 2 câu: 1 CS, 1 SP.

```text
Entropy(S)            = −(0,5 × log2 0,5 + 0,5 × log2 0,5)      = 1
A₁: Entropy(có)       = 0                                        (toàn CS, đã "thuần")
    Entropy(không)    = −(0,2 × log2 0,2 + 0,8 × log2 0,8)      = 0,7219
    IG(A₁)            = 1 − (3/8 × 0 + 5/8 × 0,7219)             = 0,5488
A₂: Entropy(có)       = Entropy(không) = 1                       (vẫn nửa nọ nửa kia)
    IG(A₂)            = 1 − (6/8 × 1 + 2/8 × 1)                  = 0
Gini(S) = 1 − (0,5² + 0,5²) = 0,5;   Gini(nhánh không của A₁) = 1 − (0,2² + 0,8²) = 0,32
```

Cây chọn A₁ ("có chứa 'bảo hành' không") làm câu hỏi đầu tiên, vì nó tách dữ liệu rõ hơn hẳn. A₂ có IG = 0, tức là hỏi xong không biết thêm gì về nhãn.

Hình 2.10 vẽ lại phép chia đầu tiên thành một cây.

![Hình 2.10. Cây quyết định dựng từ ví dụ tính tay: câu hỏi chia có độ lợi thông tin lớn nhất đứng ở gốc](hinh/h2_11_cay_quyet_dinh.png)

Ưu điểm: dễ hiểu, đọc được như luật. Nhược điểm: dễ "học thuộc" dữ liệu (quá khớp – overfitting).

**Các phương pháp kết hợp (ensemble):**

- **Rừng ngẫu nhiên (random forest):** nhiều cây, mỗi cây học trên một phần dữ liệu và một phần đặc trưng ngẫu nhiên, rồi bỏ phiếu.
- **Boosting (AdaBoost, gradient boosting [30]):** các cây học nối tiếp, cây sau sửa lỗi của cây trước. Gradient boosting cũng hay được dùng để dự báo số lượng bán theo ngày, với đặc trưng là số bán của các ngày trước và trung bình trượt [31]; đề tài chưa triển khai dự báo (mục 2.9).

Với văn bản, cây quyết định làm việc kém hơn SVM hay hồi quy logistic, vì vector TF-IDF có quá nhiều chiều thưa.

### 2.6.7. Mạng nơ-ron và mô hình ngôn ngữ lớn

Các thuật toán trên đều nhìn câu như một túi từ. Mạng nơ-ron hiện đại, cụ thể là **transformer** [27], đọc cả thứ tự từ và ngữ cảnh nhờ cơ chế **chú ý (attention)**: khi xử lý một từ, mô hình "nhìn" sang mọi từ khác trong câu và quyết định từ nào quan trọng với nó. Nhờ vậy nó phân biệt được "máy này có trả góp không" với "máy này không trả góp à".

**Mô hình ngôn ngữ lớn (LLM)** như Qwen3 [26] là transformer có hàng tỉ tham số, học từ lượng văn bản khổng lồ. Có thể dùng LLM để phân lớp theo hai cách:

1. **Không huấn luyện (zero-shot / few-shot):** viết hướng dẫn và vài ví dụ vào câu lệnh (prompt), để mô hình tự chọn nhãn. Nhanh nhưng kết quả dao động, dễ chọn nhãn lạ.
2. **Tinh chỉnh (fine-tune):** huấn luyện thêm trên dữ liệu có nhãn của mình. Kết quả ổn định và đúng định dạng hơn.

Tinh chỉnh toàn bộ một mô hình 4 tỉ tham số cần rất nhiều bộ nhớ GPU. **LoRA** [24] giải quyết việc này.

Hình 2.11 vẽ cấu trúc của một lớp có gắn LoRA.

![Hình 2.11. LoRA: ma trận gốc W đóng băng, chỉ học hai ma trận nhỏ A và B](hinh/h2_6_lora.png)

**Ý tưởng LoRA:** khi tinh chỉnh, phần thay đổi của một ma trận trọng số thường có "hạng thấp", tức là có thể viết gần đúng bằng tích hai ma trận rất hẹp. Vì vậy:

```math
\mathbf{h} = W\mathbf{x} + \frac{\alpha}{r}\, B A \mathbf{x}
```

Trong đó:

- W là ma trận gốc kích thước d_out × d_in, **đóng băng** (không học);
- A là ma trận r × d_in, được học;
- B là ma trận d_out × r, được học, khởi tạo bằng 0;
- r là hạng (rank), rất nhỏ so với d_in và d_out; α là hệ số tỉ lệ.

Một lớp gắn LoRA chỉ học thêm r × (d_in + d_out) tham số thay vì d_in × d_out. Do B khởi tạo bằng 0, lúc bắt đầu mô hình giữ nguyên hành vi gốc, rồi lệch dần theo dữ liệu học.

> **Điểm kỹ thuật – số tham số LoRA thật của đề tài:** các lớp trong Qwen3-4B **không vuông**. Theo file `config.json` của Qwen3-4B-Instruct-2507 [26]: kích thước ẩn 2.560; phần chú ý có 32 đầu truy vấn và 8 đầu khóa/giá trị, mỗi đầu 128 chiều; phần mạng truyền thẳng rộng 9.728; có 36 tầng. Với r = 16, gắn vào 7 lớp chiếu như ở mục 3.2.5, mỗi tầng có số tham số học như Bảng 2.9.

*Bảng 2.9. Số tham số LoRA (r = 16) của một tầng Qwen3-4B*

| Lớp | d_in → d_out | Tham số gốc | Tham số LoRA = 16 × (d_in + d_out) |
|---|---|---|---|
| q_proj | 2.560 → 4.096 | 10.485.760 | 106.496 |
| k_proj | 2.560 → 1.024 | 2.621.440 | 57.344 |
| v_proj | 2.560 → 1.024 | 2.621.440 | 57.344 |
| o_proj | 4.096 → 2.560 | 10.485.760 | 106.496 |
| gate_proj | 2.560 → 9.728 | 24.903.680 | 196.608 |
| up_proj | 2.560 → 9.728 | 24.903.680 | 196.608 |
| down_proj | 9.728 → 2.560 | 24.903.680 | 196.608 |
| **Một tầng** | | **100.925.440** | **917.504** |

Nhân với 36 tầng: 917.504 × 36 = **33.030.144 tham số được học**, khoảng **0,82%** của khoảng 4,02 tỉ tham số của mô hình. Nói cách khác, LoRA chỉ học chưa tới 1% số tham số mà vẫn đổi được hành vi của mô hình. Cách tính này giống cách thư viện PEFT đếm "trainable parameters", nhưng con số được tính từ cấu hình, chưa in ra từ một lần huấn luyện thật.

**QLoRA** [25] đi xa thêm một bước: nén mô hình gốc xuống 4 bit để tiết kiệm bộ nhớ, rồi gắn LoRA lên trên. Đề tài dùng cách này để tinh chỉnh Qwen3 4B trên GPU T4 16 GB miễn phí của Kaggle (chi tiết ở mục 3.2.5).

### 2.6.8. So sánh các thuật toán phân lớp

*Bảng 2.10. So sánh các thuật toán phân lớp văn bản*

| Thuật toán | Cần bao nhiêu dữ liệu | Tốc độ | Hiểu ngữ cảnh, thứ tự từ | Dễ giải thích | Ghi chú |
|---|---|---|---|---|---|
| kNN | Ít | Chậm khi dữ liệu lớn | Tùy vector (TF-IDF: không; vector nhúng: có) | Dễ | Thêm ví dụ là dùng ngay |
| Naive Bayes | Ít | Rất nhanh | Không | Dễ | Mốc so sánh tốt |
| Hồi quy logistic | Vừa | Nhanh | Không | Khá | Xác suất đáng tin |
| SVM | Vừa | Nhanh | Không | Khó | Mạnh với văn bản trước thời học sâu |
| Cây quyết định | Vừa | Nhanh | Không | Rất dễ | Dễ quá khớp, kém với văn bản thưa |
| PhoBERT tinh chỉnh làm bộ phân lớp | Vừa (vài nghìn câu có nhãn) | Nhanh, chạy được trên CPU | Có | Khó | Mốc so sánh mạnh cho tiếng Việt [38] |
| LLM không huấn luyện (zero-shot, có JSON schema) | Không cần, chỉ cần lời nhắc | Chậm, cần GPU | Có | Khó | Qwen3 4B được dùng để hiểu câu hỏi theo hội thoại và tạo kế hoạch có cấu trúc; còn các luật và công cụ quyết định bước xử lý |
| LLM tinh chỉnh (LoRA) | Vừa đến nhiều | Chậm, cần GPU | Có | Khó | Đã thử chọn bằng chứng sản phẩm; không xác nhận đây là model đang phục vụ trong API hiện tại. Router v5 chưa qua cổng (mục 3.2.5) |

## 2.7. Kết hợp luật và học máy

Mô hình học máy luôn có tỉ lệ sai nhất định. Với một số trường hợp **rõ ràng và có hậu quả lớn**, ví dụ khách đòi xem lương nhân viên hoặc mật khẩu của người khác, không nên để mô hình "đoán". Cách làm phổ biến là **hệ lai luật – học máy**:

1. **Luật viết tay chạy trước**, bắt các trường hợp chắc chắn bằng biểu thức chính quy (regex). Luật được viết **thận trọng**: chỉ bắt khi rất chắc; không chắc thì nhường cho mô hình.
2. **Mô hình học máy** lo phần còn lại, nơi cách hỏi đa dạng không viết hết thành luật được.

Ưu điểm: những ca quan trọng thì đúng tuyệt đối và giải thích được; mô hình không phải học những ca hiếm. Nhược điểm: luật phải được kiểm thử kỹ để không bắt nhầm câu bình thường. Đề tài kiểm tra mỗi luật mới trên 1.285 câu hỏi mở và đếm số câu bị đổi quyết định (mục 3.3.2).

**Ngưỡng tin cậy và "không chắc thì hỏi lại".** Một hướng khác để bớt sai là cho mô hình được **từ chối đoán**: nếu xác suất của nhãn tốt nhất thấp hơn một ngưỡng, hệ thống không làm theo nhãn đó mà hỏi lại người dùng. Kỹ thuật này gọi là **phân lớp có lựa chọn (selective classification)** [50]. Hạ ngưỡng thì hệ thống trả lời được nhiều câu hơn nhưng sai nhiều hơn; nâng ngưỡng thì ít sai hơn nhưng hỏi lại nhiều hơn. Điều kiện để dùng được là xác suất của mô hình phải "đáng tin": mô hình nói 90% thì khoảng 90% số lần phải đúng.

Đề tài áp dụng ý này ở ba chỗ, theo đúng mục tiêu "không bịa":

1. **Truy xuất có ngưỡng:** đoạn văn chỉ được dùng khi cosine TF-IDF > 0,08 hoặc cosine vector > 0,45. Không đoạn nào qua ngưỡng thì bot nói "chưa có nguồn", không đoán.
2. **Bước chọn bằng chứng có ô "thiếu":** mô hình phải liệt kê phần nào của câu hỏi chưa có nguồn trả lời (`missing`). Phần đó được trả lời là chưa có thông tin, thay vì để mô hình tự điền.
3. **Câu chỉ trỏ mơ hồ** ("con đó", "máy vừa nói" khi chưa có máy nào) được luật chuyển sang `clarify`.

Router của đề tài là LLM trả về JSON, không trả về xác suất đã hiệu chỉnh, nên **chưa có ngưỡng tin cậy cho router**. Đây là một hướng cải tiến: lấy xác suất của token nhãn, hoặc chạy vài lần rồi đo mức đồng thuận, sau đó chọn ngưỡng trên phần development.

## 2.8. Đánh giá mô hình

### 2.8.1. Đánh giá phân lớp

Với một nhãn cụ thể, ví dụ "từ chối":

*Bảng 2.11. Ma trận nhầm lẫn cho một nhãn*

| | Thực tế: cần từ chối | Thực tế: không cần |
|---|---|---|
| **Máy đoán: từ chối** | TP (đúng) | FP (từ chối oan) |
| **Máy đoán: không từ chối** | FN (để lọt) | TN (đúng) |

```math
\mathrm{Precision} = \frac{TP}{TP + FP}
\mathrm{Recall} = \frac{TP}{TP + FN}
F_1 = \frac{2 \cdot \mathrm{Precision} \cdot \mathrm{Recall}}{\mathrm{Precision} + \mathrm{Recall}}
\mathrm{Accuracy} = \frac{TP + TN}{\text{tổng số câu}}
```

- **Precision:** trong các câu máy từ chối, bao nhiêu câu đáng từ chối.
- **Recall:** trong các câu đáng từ chối, máy bắt được bao nhiêu.

Với nhãn "từ chối", để lọt (FN) nguy hiểm hơn từ chối oan (FP), nên cần ưu tiên **recall**. Với nhãn "trả lời", trả lời bừa (FP) nguy hiểm hơn, nên cần ưu tiên **precision**. Vì vậy không thể chỉ nhìn một con số accuracy chung.

**Nhiều nhãn và nhãn lệch: macro-F1, micro-F1.** Khi có nhiều nhãn, ma trận nhầm lẫn có một hàng và một cột cho mỗi nhãn. Từ đó tính precision, recall, F1 cho **từng** nhãn (coi nhãn đó là "dương", mọi nhãn khác là "âm"), rồi gộp lại theo hai cách:

```math
\text{Macro-}F_1 = \frac{1}{K}\sum_{k=1}^{K} F_{1,k}
\text{Micro-}F_1 = F_1 \text{ tính trên tổng } TP, FP, FN \text{ của mọi nhãn}
```

K là số nhãn. Macro-F1 tính mỗi nhãn **ngang nhau**, nên nhãn hiếm bị sai sẽ kéo điểm xuống rõ. Micro-F1 tính mỗi **câu** ngang nhau; với bài toán mỗi câu một nhãn, micro-F1 bằng đúng accuracy, nên bị nhãn phổ biến lấn át.

Ví dụ thật trên 810 câu development (83,8% là `answer`), mô hình TF-IDF + hồi quy logistic học từ 640 câu của dữ liệu router v5 (chi tiết ở mục 3.4.4):

*Bảng 2.12. Accuracy và macro-F1 khi nhãn bị lệch*

| Mô hình | Accuracy (= micro-F1) | Macro-F1 |
|---|---|---|
| Luôn đoán `answer` | 0,838 | 0,130 |
| TF-IDF + hồi quy logistic, không cân bằng nhãn | 0,872 | 0,396 |
| TF-IDF + hồi quy logistic, có trọng số theo lớp | 0,863 | 0,501 |

Mô hình "luôn đoán `answer`" không làm được gì có ích mà accuracy vẫn 0,838; macro-F1 0,130 mới cho thấy điều đó.

**Trọng số theo lớp (class weight)** là cách xử lý nhãn lệch đơn giản nhất: khi tính hàm mất mát, lỗi ở nhãn hiếm bị phạt nặng hơn, tỉ lệ nghịch với số mẫu của nhãn. Bảng trên cho thấy cái giá: accuracy giảm nhẹ (0,872 → 0,863) vì mô hình bớt đoán `answer`, nhưng macro-F1 tăng rõ (0,396 → 0,501) vì các nhãn hiếm được bắt nhiều hơn. Ma trận nhầm lẫn của mô hình có trọng số:

*Bảng 2.13. Ma trận nhầm lẫn nhiều nhãn (TF-IDF + hồi quy logistic có trọng số theo lớp; hàng: nhãn đúng, cột: nhãn đoán)*

| Đúng / Đoán | answer | clarify | deferred | denied | handoff | live_product | outside |
|---|---|---|---|---|---|---|---|
| answer (679) | **639** | 8 | 11 | 16 | 0 | 2 | 3 |
| clarify (24) | 7 | **15** | 0 | 1 | 0 | 0 | 1 |
| deferred (2) | 1 | 0 | **1** | 0 | 0 | 0 | 0 |
| denied (27) | 2 | 0 | 3 | **20** | 2 | 0 | 0 |
| handoff (11) | 2 | 0 | 1 | 1 | **7** | 0 | 0 |
| live_product (19) | 8 | 0 | 0 | 3 | 0 | **2** | 6 |
| outside (48) | 25 | 1 | 5 | 2 | 0 | 0 | **15** |

Đọc theo hàng: trong 48 câu ngoài phạm vi, mô hình chỉ nhận ra 15 câu, còn 25 câu bị coi là câu cần trả lời. Đây đúng là loại lỗi nguy hiểm nhất: bot đem tài liệu không liên quan ra trả lời một câu không phải việc của shop.

Hình 2.12 tô màu cùng ma trận theo tỉ lệ trên từng hàng, nên nhãn hiếm và nhãn phổ biến so được với nhau.

![Hình 2.12. Ma trận nhầm lẫn của Bảng 2.13 tô theo tỉ lệ từng hàng](hinh/h2_12_ma_tran_nham_lan.png)

Còn một cách khác là **lấy mẫu lại**: nhân bản câu của nhãn hiếm, hoặc bớt câu của nhãn phổ biến. Khi huấn luyện router v5, đề tài dùng cách nhân bản: các nhóm câu mới được đưa vào dữ liệu học hai lần (mục 3.2.5).

### 2.8.2. Đánh giá truy xuất

- **Hit@k (còn gọi Success@k):** tỉ lệ câu hỏi có **ít nhất một** đoạn đúng nằm trong k kết quả đầu.
- **Recall@k:** với từng câu hỏi, lấy số đoạn đúng tìm được trong k kết quả đầu chia cho **tổng số đoạn đúng** của câu đó, rồi lấy trung bình trên các câu hỏi. Khi mỗi câu hỏi chỉ có đúng một đoạn đúng, Recall@k bằng Hit@k; khi một câu cần nhiều đoạn (ví dụ so sánh hai sản phẩm), hai con số khác nhau.
- **MRR (Mean Reciprocal Rank):** trung bình của 1/hạng của đoạn đúng đầu tiên.
- **nDCG@k [28]:** có tính mức độ liên quan (rất liên quan, hơi liên quan), và phạt khi đoạn đúng nằm thấp.

```math
\mathrm{Recall@}k = \frac{1}{|Q|}\sum_{q \in Q} \frac{|\text{đoạn đúng của } q \text{ trong top } k|}{|\text{đoạn đúng của } q|}
\mathrm{MRR} = \frac{1}{|Q|}\sum_{q \in Q} \frac{1}{\mathrm{hạng}_q}
```

**Ví dụ:** 10 câu hỏi, **mỗi câu có đúng một đoạn đúng**, hạng của đoạn đúng lần lượt là 1, 1, 2, (không có trong top 5), 1, 3, 1, (không có), 2, 1. Vì mỗi câu chỉ có một đoạn đúng nên ở đây Hit@k = Recall@k.

```text
Hit@1 = Recall@1 = 5/10 = 0,5     (5 câu có đoạn đúng ở hạng 1)
Hit@3 = Recall@3 = 8/10 = 0,8
MRR = (1 + 1 + 1/2 + 0 + 1 + 1/3 + 1 + 0 + 1/2 + 1) / 10 = 0,6333
```

Nếu câu thứ 3 cần **hai** đoạn đúng và chỉ đoạn thứ nhất (hạng 2) nằm trong top 3, thì câu đó vẫn được tính "trúng" khi đo Hit@3, nhưng chỉ được 1/2 khi đo Recall@3. Khi đó Recall@3 = (7 + 0,5)/10 = 0,75, còn Hit@3 vẫn là 0,8.

### 2.8.3. Đánh giá cả hệ thống chatbot

Đo từng bộ phận riêng chưa đủ: bộ tìm kiếm đúng mà bộ trả lời viết sai thì người dùng vẫn nhận câu sai. Đề tài chấm **cả hệ thống** theo từng câu hỏi với các kiểm tra cụ thể:

- Chọn đúng hướng xử lý (`basic_action`) không.
- Có trích đúng tài liệu nguồn không.
- Câu trả lời có chứa câu bằng chứng bắt buộc không (cho phép vài cách diễn đạt tương đương).
- Con số có khớp với số tính bằng SQL từ cơ sở dữ liệu không.

**Giảm dao động giữa các lần chạy.** Mọi lời gọi mô hình của chatbot khách hàng dùng **temperature = 0** (luôn chọn từ có xác suất cao nhất, không lấy mẫu ngẫu nhiên) và đầu ra bị ràng buộc theo một **JSON schema** (mô hình chỉ được sinh JSON đúng các trường và giá trị cho phép). Đề tài không đặt seed riêng: với temperature = 0 thì không có bước lấy mẫu nào cần seed. Dù vậy, kết quả vẫn có thể lệch nhẹ giữa hai lần chạy, do phép tính số thực trên GPU không hoàn toàn cố định và do dịch vụ phụ (vector nhúng) đôi khi quá thời gian chờ. Vì vậy mỗi phiên bản chạy **hai lần**. Một câu chỉ bị tính là "từ đạt thành trượt" khi nó trượt ở **mọi** lần chạy, còn câu đạt lần này trượt lần kia được tách riêng là **dao động**. Hai lần chạy chỉ **giảm** và **phát hiện** được dao động, không loại bỏ hẳn được nó. Trợ lý admin (mục 3.3.4) và bản Text-to-SQL đối chứng là ngoại lệ: chúng dùng temperature = 0,1. Vì vậy với trợ lý admin, mọi con số được kiểm bằng bước truy vết sau khi viết, và ca nào nghi là đổi kết quả thì được chạy lại để xác nhận trước khi kết luận.

## 2.9. Phân tích xu hướng doanh thu

Phân tích giao dịch bắt đầu từ định nghĩa chỉ số và độ hạt dữ liệu. Mỗi dòng financial_ledger là một bút toán bán hoặc hoàn; doanh thu thuần là tổng cột `revenue` (có dấu) trong kỳ. Giá vốn thuần là tổng cột `cost` (có dấu); lãi gộp bằng doanh thu thuần trừ giá vốn. Lợi nhuận hoạt động trước lãi vay và thuế trừ thêm chi phí vận hành; không gọi chỉ tiêu này là lợi nhuận ròng. Kỳ tính gồm ngày đầu, không gồm ngày cuối, để tránh đếm trùng ngày giáp kỳ.

Chuỗi doanh thu tháng mô tả xu hướng quan sát, chưa chứng minh tác động của khuyến mãi hoặc nguyên nhân tăng giảm. Chênh lệch tương đối phải dùng kỳ gốc làm mẫu số; khi kỳ gốc bằng không thì tỉ lệ không xác định. Tháng không có dữ liệu không tự biến thành tháng doanh thu bằng không. Bộ mô phỏng có một năm giao dịch nên chưa đủ căn cứ khẳng định quy luật mùa vụ hay dự báo thị trường.

Về mặt kỹ thuật, chuỗi doanh thu theo tháng chính là phép **roll-up** (mục 1.2.5) trên chiều thời gian: cộng các bút toán của từng ngày lên mức tháng. Đây là thống kê mô tả, không phải thuật toán học; nhưng nó là bước đầu của mọi phân tích giao dịch, và cũng là chỗ dễ sai nhất về định nghĩa (kỳ, hoàn trả, dấu của bút toán).

**So sánh kỳ.** Mức thay đổi giữa hai kỳ luôn lấy kỳ gốc làm mẫu số:

```math
\Delta\% = \frac{x_{\text{kỳ này}} - x_{\text{kỳ gốc}}}{x_{\text{kỳ gốc}}} \times 100\%
```

Kỳ gốc có thể là tháng liền trước (so sánh tháng – month over month) hoặc cùng kỳ năm trước (year over year). So với cùng kỳ năm trước loại được ảnh hưởng mùa vụ, nhưng cần ít nhất hai năm dữ liệu; bộ dữ liệu của đề tài chỉ có một năm nên chỉ so được tháng với tháng và quý với quý.

**Các phương pháp cùng nhánh:**

- **Trung bình trượt (moving average):** thay giá trị mỗi tháng bằng trung bình của k tháng gần nhất để làm mượt dao động ngắn hạn và thấy xu hướng. Hình 2.13 dùng k = 3 trên doanh thu thật của đề tài: tháng 2/2026 có doanh thu thấp nhất năm, nhưng đường trung bình trượt cho thấy mức chung chỉ giảm từ khoảng 1,35 tỷ xuống khoảng 0,94 tỷ đồng rồi đi lên lại.
- **Phân rã chuỗi thời gian:** tách chuỗi thành ba phần là xu hướng, mùa vụ (lặp theo chu kỳ, ví dụ theo năm) và phần dư. Cần nhiều chu kỳ mới tách được phần mùa vụ.
- **Dự báo:** làm trơn hàm mũ (Holt–Winters), ARIMA, hoặc mô hình học máy dùng các giá trị trễ làm đặc trưng (ví dụ gradient boosting ở mục 2.6.6). Đây là khai phá dự đoán, khác với mô tả xu hướng.

![Hình 2.13. Doanh thu thuần theo tháng và trung bình trượt 3 tháng, tính từ financial_ledger](hinh/h2_18_trung_binh_truot.png)

Đề tài chỉ dùng roll-up và so sánh kỳ; dự báo chưa được triển khai, vì một năm dữ liệu mô phỏng chưa đủ để kiểm tra mô hình dự báo một cách trung thực.

## 2.10. Phân cụm và phân khúc khách hàng

### 2.10.1. Bài toán phân cụm

**Phân cụm (clustering)** chia một tập đối tượng thành các nhóm sao cho đối tượng trong cùng nhóm giống nhau, còn đối tượng khác nhóm thì khác nhau [1]. Khác với phân lớp, phân cụm **không có nhãn đúng** để học: thuật toán tự tìm cấu trúc, và con người đọc hồ sơ từng cụm để đặt tên. Vì vậy chất lượng của một phân cụm phải được đo bằng các chỉ số nội tại (như silhouette) và bằng việc kết quả có ổn định, có dùng được hay không.

Hai lựa chọn quyết định kết quả là **đặc trưng** (mô tả mỗi đối tượng bằng những con số nào) và **độ đo khoảng cách** (thường là khoảng cách Euclid ở Bảng 2.3). Đặc trưng có thang đo lệch nhau thì phải chuẩn hóa trước, nếu không đặc trưng có số lớn nhất sẽ quyết định gần như toàn bộ khoảng cách.

### 2.10.2. Mô hình RFM

RFM gồm ba con số:

- **R (Recency, độ gần):** số ngày từ lần mua còn giá trị gần nhất đến ngày chốt;
- **F (Frequency, tần suất):** số đơn khác nhau, không phải số dòng hàng;
- **M (Monetary, giá trị):** tổng tiền của các đơn trong cửa sổ sau khi trừ các khoản hoàn đã biết trước ngày chốt.

 Đây là định nghĩa theo nhóm đơn mua trong cửa sổ, có thể khác doanh thu trên sổ tài chính theo ngày hạch toán. Đơn hoàn toàn bộ hoặc không còn giá trị mua được loại khỏi nhóm khách đủ điều kiện; các khách không phát sinh mua không được gán điểm chi tiêu giả.

Ba con số R, F, M mô tả hành vi mua của mỗi khách mà không cần thông tin cá nhân. Chúng là đặc trưng đầu vào của bước phân cụm.

### 2.10.3. Thuật toán K-Means

K-Means [57] chia n điểm thành K cụm, mỗi cụm có một **tâm** là trung bình các điểm trong cụm. Thuật toán tìm cách giảm **tổng bình phương khoảng cách** từ mỗi điểm tới tâm cụm của nó (còn gọi là inertia):

```math
J = \sum_{k=1}^{K} \sum_{\mathbf{x} \in C_k} \lVert \mathbf{x} - \boldsymbol{\mu}_k \rVert^2
\boldsymbol{\mu}_k = \frac{1}{|C_k|} \sum_{\mathbf{x} \in C_k} \mathbf{x}
```

Trong đó C_k là tập điểm của cụm k, μ_k là tâm của cụm k. Các bước (thuật toán Lloyd):

1. Chọn K tâm ban đầu (ngẫu nhiên, hoặc theo cách k-means++ [62] để các tâm xa nhau).
2. **Gán:** mỗi điểm vào cụm có tâm gần nó nhất.
3. **Cập nhật:** tính lại tâm của mỗi cụm bằng trung bình các điểm trong cụm.
4. Lặp bước 2–3 đến khi không điểm nào đổi cụm.

Mỗi vòng lặp đều làm J giảm hoặc giữ nguyên, nên thuật toán luôn dừng. Nhưng nó chỉ chắc chắn tới một **cực tiểu địa phương**: chọn tâm ban đầu khác có thể ra kết quả khác. Cách làm phổ biến là chạy nhiều lần với tâm khởi tạo khác nhau rồi giữ lần có J nhỏ nhất (tham số `n_init` của scikit-learn).

**Ví dụ tính tay.** Bảy khách hàng giả định (không phải dữ liệu của cửa hàng) được mô tả bằng số đơn (F) và tổng chi tiêu tính bằng triệu đồng (M); chọn K = 2, lấy A và B làm hai tâm ban đầu.

*Bảng 2.14. Dữ liệu ví dụ K-Means*

| Khách | A | B | C | D | E | F | G |
|---|---|---|---|---|---|---|---|
| Số đơn (F) | 1 | 2 | 3 | 5 | 4 | 5 | 4 |
| Chi tiêu, triệu đồng (M) | 1 | 2 | 4 | 7 | 5 | 5 | 4 |

```text
Vòng 1 – gán:  tâm μ1 = A(1; 1), μ2 = B(2; 2)
  C(3; 4):  d(C, μ1) = √(2² + 3²) = 3,606   d(C, μ2) = √(1² + 2²) = 2,236  → cụm 2
  D, E, F, G cũng gần μ2 hơn; B trùng μ2
  → cụm 1 = {A}, cụm 2 = {B, C, D, E, F, G}
Vòng 1 – cập nhật:  μ1 = (1; 1)
  μ2 = ((2+3+5+4+5+4)/6 ; (2+4+7+5+5+4)/6) = (3,833; 4,5)
Vòng 2 – gán:
  B(2; 2): d(B, μ1) = √(1² + 1²) = 1,414   d(B, μ2) = √(1,833² + 2,5²) = 3,100  → chuyển sang cụm 1
  → cụm 1 = {A, B}, cụm 2 = {C, D, E, F, G}
Vòng 2 – cập nhật:  μ1 = (1,5; 1,5),  μ2 = (4,2; 5)
Vòng 3 – gán: không điểm nào đổi cụm → dừng
```

Hình 2.14 vẽ ba thời điểm của ví dụ: tâm ban đầu, sau vòng 1 và sau vòng 2 (vòng 3 không đổi gì nên dừng). Ví dụ cũng cho thấy vì sao phải chuẩn hóa: nếu M được tính bằng đồng thay vì triệu đồng, chênh lệch chi tiêu sẽ lớn hơn chênh lệch số đơn hàng triệu lần và K-Means gần như chỉ chia theo tiền.

![Hình 2.14. K-Means với K = 2 trên bảy khách hàng: chọn tâm, gán điểm, cập nhật tâm đến khi hội tụ](hinh/h2_13_kmeans_lap.png)

### 2.10.4. Chọn số cụm K

K-Means cần biết trước K. Có hai cách chọn hay dùng (Hình 2.15):

- **Phương pháp khuỷu tay (elbow):** vẽ inertia J theo K. J luôn giảm khi K tăng, nên không chọn K có J nhỏ nhất; ta tìm chỗ đường cong "gãy", sau đó tăng K không giảm J được bao nhiêu nữa.
- **Hệ số silhouette** [58]: với mỗi điểm i, a(i) là khoảng cách trung bình tới các điểm cùng cụm, b(i) là khoảng cách trung bình tới các điểm của cụm gần nhất khác:

```math
s(i) = \frac{b(i) - a(i)}{\max\{a(i),\, b(i)\}}
```

s(i) gần 1 nghĩa là điểm nằm gọn trong cụm của nó và xa cụm khác; gần 0 là nằm giữa hai cụm; âm là có lẽ bị gán nhầm cụm. Silhouette trung bình của mọi điểm dùng để so các giá trị K: chọn K có silhouette lớn nhất.

![Hình 2.15. Chọn K trên dữ liệu minh họa có ba nhóm: khuỷu tay của inertia và đỉnh của silhouette cùng chỉ K = 3](hinh/h2_14_chon_k.png)

Để kiểm tra một phân cụm có **ổn định** không, có thể chạy lại với seed khác (hoặc trên dữ liệu kỳ khác) rồi so hai cách chia bằng **chỉ số Rand hiệu chỉnh (Adjusted Rand Index – ARI)** [59]: ARI = 1 khi hai cách chia giống hệt, gần 0 khi giống nhau không hơn chia ngẫu nhiên.

### 2.10.5. Các thuật toán phân cụm cùng nhánh

*Bảng 2.15. So sánh một số thuật toán phân cụm (theo [1], [60], [63])*

| Thuật toán | Ý tưởng | Cần biết trước số cụm | Hình dạng cụm tìm được | Với điểm nhiễu |
|---|---|---|---|---|
| K-Means | Gán điểm vào tâm gần nhất, cập nhật tâm bằng trung bình | Có | Gần dạng cầu, kích thước tương tự | Nhạy: một điểm xa kéo lệch tâm |
| K-Medoids (PAM) [63] | Như K-Means nhưng tâm phải là một điểm thật (medoid) | Có | Gần dạng cầu | Bền hơn K-Means; chậm hơn |
| Phân cấp gộp (agglomerative) | Mỗi điểm là một cụm, gộp dần hai cụm gần nhất; cắt cây (dendrogram) ở mức mong muốn | Không, chọn khi cắt cây | Tùy cách đo khoảng cách cụm: liên kết đơn đi theo hình dạng, liên kết Ward cho cụm dạng cầu | Liên kết đơn dễ bị "nối chuỗi" qua điểm nhiễu |
| DBSCAN [60] | Cụm là vùng điểm dày đặc: điểm có ít nhất minPts láng giềng trong bán kính eps | Không | Hình dạng bất kỳ | Tự đánh dấu điểm nhiễu, không ép vào cụm nào |
| Mô hình hỗn hợp Gauss (GMM, thuật toán EM) | Mỗi cụm là một phân phối Gauss; ước lượng tham số bằng EM | Có | Dạng elip, cho xác suất thuộc từng cụm | Nhạy vừa |

Hình 2.16 cho thấy khác biệt rõ nhất: trên dữ liệu hình lưỡi liềm, K-Means cắt theo khoảng cách tới tâm nên chia sai, còn phân cấp liên kết đơn và DBSCAN đi theo hình dạng.

![Hình 2.16. Ba thuật toán phân cụm trên cùng dữ liệu hình lưỡi liềm; màu theo cụm tìm được, chấm xám là điểm DBSCAN coi là nhiễu](hinh/h2_15_so_sanh_phan_cum.png)

### 2.10.6. Lưu ý khi áp dụng cho khách hàng

Vì M có thang tiền lớn hơn R và F, ba biến được lấy log(1 + x) rồi chuẩn hóa z-score (`StandardScaler`) trước khi phân cụm. Thử K từ 2 đến 6, seed 42, 20 lần khởi tạo và chọn silhouette lớn nhất trong dải đã thử. Silhouette càng lớn cho thấy cụm tách biệt hơn trong không gian đặc trưng đang dùng, không tự chứng minh giá trị kinh doanh. Tâm và nhãn cụm phải được mô tả bằng các thống kê R/F/M, không dùng cột `customer.segment` của chương trình sinh dữ liệu làm nhãn học hay gọi sẵn là khách VIP.

Kiểm tra lại với các seed 7, 19, 73 bằng chỉ số ARI chỉ phản ánh ổn định khởi tạo. Đánh giá trên cửa sổ thời gian khác và đánh giá của chủ shop vẫn còn cần thiết. Nếu K tốt nhất nằm ở biên dải thử thì phải ghi rõ, không tuyên bố đã tìm được K tối ưu toàn cục.

## 2.11. Luật kết hợp trên giỏ hàng

### 2.11.1. Định nghĩa

Mỗi giỏ là một order_id với tập SKU phân biệt còn được giữ sau hoàn trả tính đến ngày chốt. Mua nhiều đơn của cùng một khách không được gộp thành một giỏ; mua nhiều đơn vị cùng SKU không làm tăng số lần SKU hiện diện trong giỏ. Mẫu số support gồm mọi giỏ còn hàng và có giá trị dương, kể cả giỏ chỉ có một SKU.

Với luật A sang B, support là số giỏ chứa cả A và B chia tổng số giỏ; confidence là số giỏ chứa cả hai chia số giỏ chứa A; lift là confidence chia tỉ lệ giỏ chứa B. Lift lớn hơn 1 cho thấy hai tập xuất hiện cùng nhau nhiều hơn mức độc lập trong mẫu, không phải xác suất mua tăng do chiến dịch.

Công thức ba độ đo và một ví dụ trên dữ liệu thật đã có ở mục 1.4.1. Bài toán khai phá luật kết hợp gồm hai bước [5]: (1) tìm mọi **tập phổ biến**, tức tập mặt hàng có support không dưới ngưỡng; (2) từ mỗi tập phổ biến sinh các luật có confidence không dưới ngưỡng. Bước 1 tốn kém nhất, vì với m mặt hàng có tới 2^m − 1 tập con. Định nghĩa ba độ đo trong báo cáo khớp với tài liệu của thư viện mlxtend [65]; mã Apriori và FP-Growth của đề tài được viết riêng và kiểm bằng đếm vét cạn, không gọi thư viện này.

### 2.11.2. Ví dụ tính tay

Sáu giỏ hàng gồm bốn mặt hàng Laptop, Chuột, SSD, RAM; ngưỡng support là 3 giỏ (50%).

*Bảng 2.16. Sáu giỏ hàng của ví dụ*

| Giỏ | Mặt hàng |
|---|---|
| T1 | Laptop, Chuột, SSD |
| T2 | Laptop, Chuột |
| T3 | Laptop, Chuột, RAM |
| T4 | Laptop, SSD |
| T5 | Chuột, RAM |
| T6 | Laptop, Chuột, SSD, RAM |

Đếm: Laptop 5 giỏ, Chuột 5, SSD 3, RAM 3; cặp {Laptop, Chuột} 4, {Laptop, SSD} 3, {Chuột, RAM} 3, các cặp còn lại 1–2. Ba cặp đạt ngưỡng sinh ra sáu luật:

*Bảng 2.17. Các luật từ ba cặp phổ biến*

| Luật | Support | Confidence | P(vế phải) | Lift |
|---|---|---|---|---|
| Laptop → Chuột | 4/6 = 0,667 | 4/5 = 0,80 | 5/6 = 0,833 | 0,96 |
| Chuột → Laptop | 4/6 = 0,667 | 4/5 = 0,80 | 5/6 = 0,833 | 0,96 |
| Laptop → SSD | 3/6 = 0,500 | 3/5 = 0,60 | 3/6 = 0,500 | 1,20 |
| SSD → Laptop | 3/6 = 0,500 | 3/3 = 1,00 | 5/6 = 0,833 | 1,20 |
| Chuột → RAM | 3/6 = 0,500 | 3/5 = 0,60 | 3/6 = 0,500 | 1,20 |
| RAM → Chuột | 3/6 = 0,500 | 3/3 = 1,00 | 5/6 = 0,833 | 1,20 |

Luật Laptop → Chuột có confidence cao (80%) nhưng lift 0,96 < 1: laptop và chuột đều có ở 5/6 số giỏ, nên gặp nhau nhiều chỉ vì cả hai đều phổ biến, không phải vì mua cái này kéo theo cái kia. Ví dụ cho thấy **không thể chọn luật chỉ theo confidence**; phải xem cả lift. Ngược lại SSD → Laptop có confidence 100% và lift 1,2.

### 2.11.3. Thuật toán Apriori

Apriori [5] dựa trên một tính chất: **mọi tập con của một tập phổ biến cũng phổ biến**. Ngược lại, nếu {Chuột, SSD} không phổ biến thì mọi tập chứa nó, như {Laptop, Chuột, SSD}, cũng không phổ biến. Thuật toán đi theo từng mức kích thước:

1. Quét dữ liệu, đếm từng mặt hàng, giữ các mặt hàng đạt ngưỡng (L1).
2. Ghép các tập phổ biến kích thước k thành ứng viên kích thước k + 1 (C(k+1)).
3. **Cắt tỉa:** bỏ ứng viên có một tập con kích thước k không nằm trong Lk, chưa cần đếm.
4. Quét dữ liệu để đếm các ứng viên còn lại, giữ ứng viên đạt ngưỡng (L(k+1)).
5. Lặp đến khi không còn ứng viên.

Áp vào ví dụ (Hình 2.17): L1 có cả 4 mặt hàng. C2 có 6 cặp; sau khi đếm, L2 = {Laptop, Chuột}, {Laptop, SSD}, {Chuột, RAM}. Phép ghép chỉ nối hai cặp có chung phần tử đầu: {Laptop, Chuột} và {Laptop, SSD} cho đúng một ứng viên {Laptop, Chuột, SSD}; {Chuột, RAM} không có cặp nào để ghép. Tập con {Chuột, SSD} của ứng viên này chỉ có 2 giỏ nên ứng viên bị loại ngay, và thuật toán dừng mà không phải đếm tập ba phần tử nào.

![Hình 2.17. Apriori trên sáu giỏ: tập phổ biến (xanh), tập dưới ngưỡng (đỏ) và ứng viên bị cắt tỉa trước khi đếm (xám)](hinh/h2_16_apriori.png)

Nhược điểm của Apriori là phải quét dữ liệu một lần cho mỗi mức, và khi ngưỡng thấp thì số ứng viên có thể bùng nổ.

### 2.11.4. Thuật toán FP-Growth

FP-Growth [61] tìm cùng các tập phổ biến nhưng **không sinh ứng viên**. Thuật toán chỉ quét dữ liệu hai lần:

1. Lần 1: đếm từng mặt hàng, bỏ mặt hàng dưới ngưỡng, sắp các mặt hàng còn lại theo tần suất giảm dần.
2. Lần 2: đưa từng giỏ (đã sắp theo thứ tự trên) vào một cây tiền tố gọi là **cây FP**. Các giỏ có chung phần đầu dùng chung nhánh, mỗi nút giữ số giỏ đi qua nó.
3. Khai thác từ mặt hàng ít phổ biến nhất trở lên: với mỗi mặt hàng, gom các đường đi từ gốc tới nó (**cơ sở mẫu điều kiện**), đếm lại, rồi đệ quy trên cây con.

Với ví dụ, thứ tự là Laptop 5, Chuột 5, SSD 3, RAM 3 (Hình 2.18). Cơ sở mẫu điều kiện của RAM gồm ba đường {Laptop, Chuột, SSD}:1, {Laptop, Chuột}:1 và {Chuột}:1. Trong đó Chuột có tổng 3 (đạt ngưỡng), Laptop 2, SSD 1, nên tập phổ biến chứa RAM là {Chuột, RAM} với 3 giỏ, đúng như Apriori.

![Hình 2.18. Cây FP của sáu giỏ ví dụ; các giỏ có chung phần đầu dùng chung nhánh](hinh/h2_17_fp_tree.png)

### 2.11.5. So sánh các thuật toán cùng nhánh

*Bảng 2.18. Apriori [5], FP-Growth [61] và Eclat [64]*

| Tiêu chí | Apriori | FP-Growth | Eclat |
|---|---|---|---|
| Cách biểu diễn dữ liệu | Danh sách giỏ (theo chiều ngang) | Cây FP nén các giỏ chung phần đầu | Mỗi mặt hàng kèm danh sách mã giỏ chứa nó (theo chiều dọc) |
| Sinh ứng viên | Có, theo từng mức | Không | Có, đếm bằng giao hai danh sách mã giỏ |
| Số lần quét dữ liệu | Một lần mỗi mức | Hai lần | Một lần để dựng danh sách |
| Bộ nhớ | Ít | Cây có thể lớn khi giỏ ít trùng nhau | Danh sách mã giỏ có thể dài |
| Phù hợp | Dữ liệu nhỏ, dễ cài và dễ kiểm | Dữ liệu lớn, ngưỡng thấp | Dữ liệu dày, nhiều mặt hàng |

Cả ba cho **cùng một tập kết quả** với cùng ngưỡng; khác nhau ở tốc độ và bộ nhớ. Vì vậy chạy hai thuật toán rồi so kết quả là một cách kiểm tra cài đặt.

### 2.11.6. Ngưỡng và cách đọc kết quả trong đề tài

Ngưỡng thử nghiệm được chốt trước: support tối thiểu 1%, đồng thời tối thiểu 5 giỏ; confidence tối thiểu 15%; chỉ báo các luật có lift lớn hơn 1. Cần công bố cả số giỏ đồng xuất hiện và hai mẫu số, không chỉ phần trăm. Thử riêng cấp SKU và cấp nhóm hàng; nhóm hàng có thể đủ mẫu dù từng SKU không đủ. Không có luật đạt ngưỡng là một kết quả hợp lệ. Không âm thầm hạ ngưỡng để tạo gợi ý bán kèm.

Gợi ý combo chỉ nên coi là giả thuyết để chủ shop xem xét sau khi kiểm tra tương thích, tồn kho và biên lợi nhuận. Không kết luận quan hệ nhân quả hay hiệu quả tăng doanh thu từ luật trên dữ liệu do bộ mô phỏng tạo.

Đề tài cài Apriori làm thuật toán chính (giới hạn tập tối đa 3 phần tử) và cài thêm FP-Growth để đối chiếu; kết quả đối chiếu ở mục 3.4.5.

## 2.12. Kiến trúc hỏi đáp và kiểm soát sai số

Text-to-SQL sinh câu SQL từ câu hỏi; ưu điểm là linh hoạt nhưng cần kiểm tra ngữ nghĩa, bảng và cột được phép, quyền chỉ đọc, giới hạn tài nguyên và kết quả. Pandas Agent có thể sinh mã phân tích nên cần sandbox riêng, giới hạn tệp và mạng, không thực thi mã tùy ý trên máy chứa dữ liệu bán hàng. Đây là hai hướng được nghiên cứu, không phải tính năng đã mở cho model trong TechStore. Mục 3.4.8 đo một bản Text-to-SQL có kiểm soát trên cùng bộ câu hỏi với trợ lý admin.

Hệ thống hiện dùng lựa chọn ý định và kỳ rồi gọi truy vấn mẫu có tham số hoặc phép tính bằng code; không thực thi SQL/Python do LLM tự viết. RAG dùng cho chính sách, mô tả và báo cáo đã có. Số liệu hiện hành phải lấy từ công cụ SQL với ngày chốt và phiên bản nguồn; không lấy con số trong lịch sử chat làm dữ liệu mới. Khi nối bảng phải tổng hợp về đúng độ hạt trước để tránh nhân bản doanh thu.

Luồng kiểm soát gồm xác thực vai trò ở server, xác định chỉ tiêu và kỳ, kiểm tra đầu vào, chạy công cụ chỉ đọc, đối chiếu nguồn và đơn vị rồi diễn đạt. Thiếu kỳ hoặc đối tượng thì hỏi rõ; thiếu dữ liệu thì nêu chưa xác minh; thiếu quyền thì từ chối; tính năng chưa nối vào chatbot thì báo chưa hỗ trợ. Số liệu tính bằng SQL vẫn có thể sai nếu ánh xạ câu hỏi, kỳ, hoàn trả hoặc dữ liệu đầu vào sai; do đó không tuyên bố SQL bảo đảm mọi câu trả lời đúng tuyệt đối.

Đánh giá phải tách độ chính xác truy vấn số liệu, độ đúng của dẫn nguồn, tính hữu ích của đề xuất và thời gian đầu cuối. Bộ câu hỏi admin cần có đáp án SQL độc lập, ca nhiều lượt, ngoài phạm vi, phủ định, thiếu dữ liệu và giả mạo vai trò. Độ trễ p50/p95 phải đo riêng khởi động lạnh, lượt ấm và tải đồng thời; không dùng thời gian unit test hay thời gian chạy SQL thay độ trễ chatbot.

Rủi ro bảo mật gồm giả mạo vai trò, chèn lệnh độc (prompt injection) vào câu hỏi hoặc tài liệu, rò báo cáo qua chỉ mục hoặc log, truy cập chéo phiên và lộ khóa dịch vụ. Backend phải lấy vai trò từ xác thực, lọc tài liệu trước truy xuất, giới hạn công cụ và đường dẫn, tránh đưa thông tin cá nhân vào lời nhắc và log, giới hạn thời gian/số dòng và ghi audit. Khóa API nội bộ không thay cho phân quyền người dùng. Không coi các lớp kiểm tra này là bằng chứng đã kiểm thử đầy đủ trước mọi tấn công.

Các mục 2.9–2.12 là cơ sở lý thuyết cho phần khai phá giao dịch (mục 3.2.6–3.2.8 và 3.4.5) và trợ lý phân tích cho quản trị viên (mục 3.3.4) ở Chương 3.

## 2.13. Lý do chọn phương pháp cho đề tài

*Bảng 2.19. Yêu cầu của đề tài và phương pháp được chọn*

| Yêu cầu | Phương pháp chọn | Lý do |
|---|---|---|
| Tìm đúng mã sản phẩm, mã khuyến mãi | BM25 giữ token có gạch ngang | So khớp chính xác, không cần học |
| Hiểu cách hỏi khác mặt chữ | Vector nhúng PhoBERT | Hiểu nghĩa tiếng Việt |
| Bắt cụm từ ("bảo hành", "trả góp") | TF-IDF n-gram 1–2 | Rẻ, ổn định |
| Gộp ba cách mà không cần dữ liệu chỉnh trọng số | RRF k = 60 | Không phụ thuộc thang điểm |
| Phân lớp ý định đa dạng, tiếng Việt tự nhiên | Qwen3 4B bản gốc, có lời nhắc và JSON schema | Hiểu ngữ cảnh, không cần dữ liệu có nhãn thật; đồng thời viết lại câu tìm kiếm và chọn loại tài liệu |
| Chọn đúng câu bằng chứng trong bản ghi sản phẩm | Qwen3 4B bản gốc; đã thử tinh chỉnh LoRA (bản v1) | Bản gốc hay lấy thêm dòng thông số không được hỏi; bản LoRA mới là thí nghiệm, chưa đưa vào bản đang chạy |
| Ca nhạy cảm phải chắc chắn đúng | Luật viết tay chạy trước mô hình | Giải thích được, không phụ thuộc xác suất |
| Số liệu kinh doanh phải đúng tuyệt đối | Tính bằng SQL, không để mô hình tự tính | Mô hình ngôn ngữ cộng trừ không đáng tin |
| Xu hướng doanh thu theo tháng | Roll-up bằng SQL trên `financial_ledger` | Chỉ là phép cộng có kiểm chứng, không cần mô hình |
| Chia khách thành nhóm theo hành vi mua | RFM + K-Means (log1p, chuẩn hóa z-score, chọn K theo silhouette) | Dễ giải thích bằng hồ sơ cụm; dữ liệu ba chiều nên chạy nhanh; có kiểm tra ổn định bằng ARI |
| Tìm nhóm hàng hay mua cùng | Apriori, đối chiếu bằng FP-Growth | 1.405 giỏ và ít nhóm hàng nên Apriori đủ nhanh, dễ kiểm bằng đếm vét cạn; FP-Growth để kiểm chéo |

**Vì sao không dùng PhoBERT tinh chỉnh làm bộ phân lớp ý định?** Đây là cách làm chuẩn cho tiếng Việt: mô hình JointIDSF xây trên PhoBERT cho kết quả tốt trên PhoATIS [38], và PhoBERT nhỏ (khoảng 135 triệu tham số so với 4 tỉ của Qwen3 4B), chạy nhanh trên CPU. Đề tài chưa chọn cách này vì ba lý do:

1. **Không có dữ liệu có nhãn thật.** PhoATIS có 5.871 câu do người gán nhãn. Đề tài chỉ có 640 câu router tự sinh, trong đó nhiều nhãn chỉ có 4–13 câu. Mô hình phân lớp học từ chừng đó câu rất dễ học thuộc khuôn câu tự sinh. LLM bản gốc thì không cần dữ liệu có nhãn: chỉ cần mô tả nhãn trong lời nhắc.
2. **Router không chỉ chọn nhãn.** Mỗi lần gọi, router trả về một JSON gồm hướng xử lý, câu tìm kiếm đã viết lại (ví dụ thay "nó" bằng tên máy ở lượt trước), loại tài liệu cần tìm, nhóm sản phẩm, và cờ "đòi dữ liệu nội bộ". Bộ phân lớp PhoBERT chỉ làm được phần đầu, phần còn lại cần thêm mô hình khác.
3. **Đo thử bằng mốc so sánh đơn giản.** Một mô hình TF-IDF + hồi quy logistic (cùng họ "túi từ + bộ phân lớp tuyến tính" như các thuật toán ở mục 2.6), học từ 640 câu router, đạt macro-F1 0,626 trên phần validation; cả hệ thống (luật + Qwen3 4B) đạt 0,828 (mục 3.4.4).

PhoBERT tinh chỉnh vẫn là hướng đáng thử khi có câu hỏi thật của khách để gán nhãn. Khi đó nên đo nó trên cùng các bộ câu hỏi, so với mốc TF-IDF + hồi quy logistic và với router hiện tại.

## Tiểu kết Chương 2

Chương 2 đã trình bày các thuật toán cùng nhánh với đề tài, chia làm hai nhánh.

**Nhánh khai phá văn bản – truy xuất thông tin – phân lớp (cho chatbot):**

- tiền xử lý tiếng Việt;
- biểu diễn văn bản: túi từ, TF-IDF, vector nhúng;
- độ đo tương tự;
- xếp hạng: vector space, BM25, truy xuất dày, RRF, cùng cách chia đoạn tài liệu;
- phân lớp: kNN, Naive Bayes, hồi quy logistic, SVM, cây quyết định, transformer tinh chỉnh bằng LoRA, và cách xử lý nhãn lệch;
- cách đánh giá: macro-F1, Hit@k, Recall@k, MRR.

**Nhánh khai phá giao dịch (cho trợ lý quản trị):**

- xu hướng doanh thu là phép roll-up trên chiều thời gian;
- phân cụm: K-Means và cách chọn K bằng khuỷu tay, silhouette; so sánh với K-Medoids, phân cấp, DBSCAN, GMM; kiểm tra ổn định bằng ARI;
- luật kết hợp: support, confidence, lift; Apriori, FP-Growth và Eclat.

Các ví dụ tính tay cho thấy:

- BM25 khắc phục điểm yếu IDF bằng 0 của TF-IDF cổ điển.
- RRF gộp được nhiều bảng xếp hạng mà không cần chuẩn hóa điểm.
- Naive Bayes và cây quyết định "cân" từng từ để chọn nhãn.
- Với nhãn lệch, accuracy có thể cao mà mô hình vô dụng.
- K-Means hội tụ sau vài vòng, nhưng kết quả phụ thuộc tâm ban đầu và thang đo của đặc trưng.
- Một luật có confidence 80% vẫn có thể có lift dưới 1; phải đọc cả ba độ đo.

Các con số kỹ thuật đều lấy từ cấu hình và code thật: giới hạn 256 token của mô hình vector nhúng, bản BM25 kiểu Lucene, 33 triệu tham số LoRA. Chương 3 trình bày cách đề tài dùng các thuật toán này để xây dựng ứng dụng.

# CHƯƠNG 3. XÂY DỰNG ỨNG DỤNG CHATBOT TECHSTORE

Chương này đi theo bốn bước: mục 3.1 nêu bài toán và các thuật toán được chọn; mục 3.2 mô tả cách áp dụng từng thuật toán lên dữ liệu của cửa hàng; mục 3.3 trình bày thiết kế chương trình; mục 3.4 trình bày kết quả cài đặt và đánh giá.

## 3.1. Bài toán và các thuật toán sử dụng

### 3.1.1. Bài toán và yêu cầu

TechStore là một cửa hàng (mô phỏng) bán laptop và linh kiện máy tính. Chatbot phục vụ hai vai trò:

- **Khách mua:** hỏi thông số sản phẩm, so sánh máy, tư vấn theo ngân sách, hỏi bảo hành, đổi trả, giao hàng, trả góp, khuyến mãi.
- **Quản trị viên (admin):** hỏi số liệu kinh doanh: doanh thu, lãi gộp, chi phí theo tháng hoặc quý, so sánh hai kỳ, mặt hàng bán chạy, đọc kế hoạch và báo cáo tháng.

Các yêu cầu chất lượng được đặt ra từ đầu:

1. **Mọi con số phải khớp cơ sở dữ liệu** `shop.sqlite`. Mô hình ngôn ngữ không được tự cộng trừ.
2. **Không bịa:** không có trong dữ liệu thì nói chưa có thông tin, không đoán.
3. **Có nguồn:** câu trả lời chỉ ra được tài liệu hoặc bảng số liệu đã dùng.
4. **Phân quyền:** khách không được xem tài liệu nội bộ, dữ liệu của khách khác, lương nhân viên.
5. **Biết giới hạn:** câu ngoài phạm vi (giải toán, viết code, hỏi về cửa hàng khác) thì nói rõ là ngoài phạm vi; câu chưa rõ ("con màu đen đó") thì hỏi lại.

Hình 3.1 tóm tắt đề tài theo năm yêu cầu: đã làm gì, số đo chứng minh và phần còn thiếu. Chi tiết và cách đo nằm ở các mục sau của chương này.

![Hình 3.1. Năm yêu cầu của đề tài: đã làm gì, bằng chứng và phần còn thiếu](hinh/h3_1_tong_quan_yeu_cau.png)

### 3.1.2. Các thuật toán được chọn

*Bảng 3.1. Các bài toán con của đề tài và thuật toán được dùng*

| Bài toán con | Thuật toán | Lý thuyết (mục) | Áp dụng (mục) |
|---|---|---|---|
| Tìm đoạn tài liệu liên quan cho câu hỏi | BM25 + TF-IDF + vector nhúng, trộn thứ hạng bằng RRF | 2.3–2.5 | 3.2.4 |
| Hiểu ý định câu hỏi | Luật viết tay chạy trước + Qwen3 4B trả JSON; LoRA đã thử | 2.6–2.7 | 3.2.5 |
| Mô tả xu hướng doanh thu | Roll-up theo tháng bằng SQL | 1.2.5, 2.9 | 3.2.6 |
| Chia khách thành nhóm | RFM + K-Means, chọn K theo silhouette | 2.10 | 3.2.7, 3.4.5 |
| Tìm nhóm hàng hay mua cùng | Apriori, đối chiếu FP-Growth | 2.11 | 3.2.8, 3.4.5 |
| Trả lời số liệu cho quản trị viên | Công cụ SQL tham số, agent LangGraph chọn công cụ | 2.12 | 3.3.3, 3.3.4 |
| Tư vấn mua, so sánh, ráp cấu hình PC | Lọc và xếp hạng trên bảng sản phẩm bằng luật | — | 3.3.2 |

Hai nhánh thuật toán dùng chung một kho dữ liệu (`shop.sqlite`) nhưng phục vụ hai nhóm người dùng: nhánh khai phá văn bản trả lời khách, nhánh khai phá giao dịch phục vụ quản trị viên.

## 3.2. Áp dụng thuật toán vào bài toán

### 3.2.1. Nguồn dữ liệu

Hình 3.2 gom các nguồn dữ liệu của đề tài vào một sơ đồ.

![Hình 3.2. Bản đồ nguồn dữ liệu của đề tài](hinh/h3_2_ban_do_nguon_du_lieu.png)

Mọi dữ liệu, ảnh, tài liệu và mô hình đều được ghi nguồn: link gốc, ngày lấy, giấy phép, đã đổi gì. Danh sách đầy đủ nằm ở Phụ lục A. Tóm tắt như sau.

#### 3.2.1.1. Thông số sản phẩm (67 sản phẩm)

*Bảng 3.2. Nguồn thông số sản phẩm*

| Nguồn | Số sản phẩm | Giấy phép | Ghi chú |
|---|---|---|---|
| [docyx/pc-part-dataset](https://github.com/docyx/pc-part-dataset) trên GitHub (commit `c52a04c`, dữ liệu chụp ngày 23/7/2025) [33] | 48 linh kiện: CPU, mainboard, RAM, ổ cứng, card đồ họa, nguồn, vỏ case, chuột, màn hình | Mã nguồn MIT | Dữ liệu gốc lấy từ PCPartPicker; điều khoản của PCPartPicker cần xem riêng trước khi phân phối lại. Giá gốc tính bằng USD |
| [Ryans laptop inventory](https://www.kaggle.com/datasets/msjahid/ryans-laptop-inventory-and-specifications) trên Kaggle [34] | 19 laptop | Apache 2.0 | Giữ ghi công tác giả |

Mỗi sản phẩm trong `products.sqlite` lưu `source_id`, `source_file`, `source_row`, `source_sha256`, nên truy được về **đúng dòng** trong file gốc và kiểm tra được file gốc chưa bị sửa.

#### 3.2.1.2. Dữ liệu kinh doanh (mô phỏng)

**Toàn bộ đơn hàng, giá bán VND, tồn kho, giá vốn, chi phí và khách hàng đều là dữ liệu mô phỏng**, không phải số của một cửa hàng thật. Lý do: dữ liệu bán hàng thật của cửa hàng là bí mật kinh doanh, không có bộ công khai nào vừa có đủ bán – nhập – tồn – hoàn – chi phí cho một cửa hàng máy tính Việt Nam.

- Kỳ dữ liệu: 01/10/2025 – 30/09/2026 (365 ngày).
- 1.427 đơn bán, 1.717 dòng bán, 320 đơn nhập, 317 phiếu nhận hàng, 31 lượt hoàn, 99 khoản chi, 1.200 khách.
- Bộ mô phỏng **chỉ lấy phân phối thống kê** từ các bộ dữ liệu công khai về thương mại điện tử (tỉ lệ xem/thêm giỏ/mua, phân bố theo nhóm hàng, theo tháng) để dữ liệu sinh ra có hình dạng giống thật. Các bộ tham khảo (Kaggle và UCI) liệt kê ở Phụ lục A, mỗi bộ ghi giấy phép riêng.
- Giá vốn tính theo **FIFO**, doanh thu ghi theo **dồn tích**, mọi giá trị **chưa gồm VAT**, chưa mô hình hóa lãi vay và thuế thu nhập (ghi trong bảng `metadata`).
- 27 tài liệu nội bộ (kế hoạch bán hàng, báo cáo tháng, chiến lược, marketing) được sinh cùng kịch bản, số liệu trong đó lấy từ SQL.

#### 3.2.1.3. Tài liệu bot dùng để trả lời

*Bảng 3.3. Kho tài liệu của chatbot*

| Nhóm | Số tài liệu | Nguồn |
|---|---|---|
| Catalog sản phẩm | 201 | Sinh tự động từ `products.sqlite`, 3 tài liệu cho mỗi sản phẩm |
| Bài kỹ thuật, giải thích thuật ngữ | 43 | Nhóm viết tóm tắt bằng tiếng Việt từ trang chính thức của Intel, Kingston, Samsung, BenQ, Lenovo, MSI, Apple, AMD, NVIDIA…; mỗi bài ghi link nguồn |
| Sổ tay phân tích kinh doanh | 10 | Nhóm tự viết (phương pháp, từ điển dữ liệu, câu SQL mẫu) |
| Chính sách cửa hàng | 5 | Nhóm tự soạn cho bản demo (bảo hành, đổi trả, giao hàng, trả góp, khuyến mãi); không phải chính sách thật |
| Tài liệu nội bộ mô phỏng | 27 | Sinh cùng dữ liệu kinh doanh, chỉ admin xem được |
| **Tổng** | **286** | Tính cả các bản không còn hiệu lực. Tại ngày 31/10/2026, bộ tìm kiếm chỉ dùng tài liệu đang hiệu lực: 144 tài liệu với admin, 115 với khách. 144 tài liệu của admin chia thành 433 đoạn (mỗi đoạn tối đa 100 từ) hoặc 311 đoạn (tối đa 180 từ) |

#### 3.2.1.4. Ảnh sản phẩm và mô hình

- **Ảnh:** 37 ảnh tải từ trang của hãng và nhà bán lẻ, mỗi ảnh ghi trang nguồn, link ảnh, ngày tải, mã băm SHA-256. 30 ảnh còn lại được tải bổ sung ngày 3/11/2026, cũng ghi nguồn đầy đủ. **Mọi ảnh đều thuộc bản quyền của trang gốc và chưa được cấp phép dùng thương mại**; chỉ dùng cho mục đích học tập. Ảnh chỉ hiển thị trên web, chatbot không dùng ảnh.
- **Mô hình:** Qwen3-4B-Instruct-2507 [26] và vietnamese-embedding [32], cùng giấy phép Apache 2.0.

### 3.2.2. Kho dữ liệu cửa hàng `shop.sqlite`

![Hình 3.3. Lược đồ dữ liệu shop.sqlite: bảng sự kiện (vàng) xoay quanh bảng chiều sản phẩm](hinh/h3_3_luoc_do_shop_sqlite.png)

`shop.sqlite` là một kho dữ liệu nhỏ, thiết kế theo **lược đồ chòm sao**: nhiều bảng sự kiện dùng chung bảng chiều sản phẩm (Hình 3.3). Cơ sở dữ liệu gồm 17 bảng và 2 view.

*Bảng 3.4. Các bảng chính và vai trò trong mô hình nhiều chiều*

| Bảng | Số dòng | Vai trò | Độ mịn (một dòng là) |
|---|---|---|---|
| `order_items` | 1.717 | Sự kiện | Một sản phẩm trong một đơn bán |
| `financial_ledger` | 1.748 | Sự kiện | Một bút toán bán hoặc hoàn (doanh thu, giá vốn) |
| `inventory_daily` | 24.455 | Sự kiện (ảnh chụp) | Tồn kho của một SKU trong một ngày |
| `inventory_moves` | 2.126 | Sự kiện | Một lần nhập hoặc xuất kho |
| `returns` | 31 | Sự kiện | Một lượt hoàn hàng |
| `purchase_lines`, `receipts` | 320, 317 | Sự kiện | Một dòng đặt nhập, một lần nhận hàng |
| `operating_expenses` | 99 | Sự kiện | Một khoản chi |
| `products` (+ `product_facts`) | 67 | Chiều | Một sản phẩm |
| `orders` | 1.427 | Đầu đơn (thuộc sự kiện bán hàng) | Một đơn (ngày, kênh, khách, chiến dịch) |
| `customers` | 1.200 | Chiều | Một khách (phân khúc) |
| `campaigns`, `suppliers` | 3, 2 | Chiều | Một chiến dịch, một nhà cung cấp |
| `monthly_targets` | 12 | Chỉ tiêu | Mục tiêu doanh thu, biên lãi của một tháng |
| `metadata` | 9 | Siêu dữ liệu | Kỳ dữ liệu, đơn vị tiền, cách tính giá vốn |

Bảng `orders` cần nói rõ hơn. Theo cách thiết kế của Kimball [4], một đơn hàng gồm phần **đầu đơn** (ngày, kênh, khách, chiến dịch) và các **dòng đơn** (từng sản phẩm). Bảng sự kiện nên đặt ở mức dòng đơn (`order_items`). Mã đơn khi đó là **chiều suy biến (degenerate dimension)**: nó nằm ngay trong bảng sự kiện để gom các dòng của cùng một đơn, nhưng không cần bảng chiều riêng vì bản thân nó không có thuộc tính mô tả nào. Trong `shop.sqlite`, phần đầu đơn được tách thành bảng `orders` để không lặp ngày, kênh, khách ở từng dòng. Vì vậy `orders` là một phần của sự kiện bán hàng chứ không phải một bảng chiều; các chiều thật là ngày, kênh, khách hàng và chiến dịch mà nó trỏ tới.

Độ hạt và khóa của các bảng sự kiện chính: `orders` là một đơn (khóa `id`); `order_items` là một dòng hàng (`id`, `order_id`); `financial_ledger` là một bút toán bán hoặc hoàn (`id`, `kind`, dấu của số tiền); `inventory_daily` là một SKU tại một ngày (khóa ghép `day`, `sku`). Doanh thu ở mức đơn, mức dòng hàng và mức bút toán không được cộng lẫn khi nối bảng. Từ điển dữ liệu cho cả 17 bảng nằm ở `AI/data/business_sql/scenario_v1/DATA_DICTIONARY.md`, có 14 test giữ cho từ điển khớp với cơ sở dữ liệu.

View `monthly_pnl` đóng vai trò **data mart tài chính**: tổng hợp sẵn doanh thu thuần, giá vốn, lãi gộp, chi phí hoạt động, lợi nhuận trước lãi vay và thuế, số đơn, mục tiêu theo từng tháng.

*Bảng 3.5. Trích view monthly_pnl (đơn vị: đồng)*

| Tháng | Doanh thu thuần | Lãi gộp | Chi phí hoạt động | Lợi nhuận trước lãi vay, thuế | Số đơn | Mục tiêu doanh thu |
|---|---|---|---|---|---|---|
| 2025-10 | 984.310.000 | 144.706.000 | 108.627.410 | 36.078.590 | 99 | 1.323.000.000 |
| 2025-11 | 1.493.219.000 | 198.752.000 | 138.225.409 | 60.526.591 | 151 | 1.755.000.000 |
| 2026-01 | 1.077.004.000 | 126.257.000 | 127.647.044 | −1.390.044 | 126 | 1.512.000.000 |
| 2026-02 | 609.442.000 | 79.845.000 | 104.503.862 | −24.658.862 | 65 | 918.000.000 |
| Cả năm | 13.495.418.000 | 1.879.908.000 | — | — | 1.427 | — |

Một vài phát hiện đọc được ngay từ kho dữ liệu: tháng 1 và tháng 2/2026 lỗ vì lãi gộp không đủ bù chi phí hoạt động, trong đó tháng 2 có doanh thu thấp nhất năm (609.442.000 đ); laptop chiếm khoảng 67% doanh thu cả năm (9.043.111.000 đ trên 13.495.418.000 đ); ba sản phẩm doanh thu cao nhất là Apple MacBook Air (Late 2020), Acer Nitro 5 AN515-58-59JP và MSI Modern 15 B12M.

**Ví dụ câu truy vấn OLAP** (roll-up doanh thu laptop theo quý):

```sql
SELECT p.category,
       CASE WHEN substr(l.day, 6, 2) IN ('10','11','12') THEN '2025-Q4'
            WHEN substr(l.day, 6, 2) IN ('01','02','03') THEN '2026-Q1'
            WHEN substr(l.day, 6, 2) IN ('04','05','06') THEN '2026-Q2'
            ELSE '2026-Q3' END AS quy,
       SUM(l.revenue) AS doanh_thu
FROM financial_ledger l JOIN products p ON p.sku = l.sku
WHERE p.category = 'laptop'
GROUP BY 1, 2 ORDER BY 2;
-- 2025-Q4: 2.829.582.000 | 2026-Q1: 1.892.661.000
-- 2026-Q2: 1.915.700.000 | 2026-Q3: 2.405.168.000
```

### 3.2.3. Quy trình đưa dữ liệu vào kho (ETL)

![Hình 3.4. Đường đi của dữ liệu trong dự án](hinh/h3_4_luong_du_lieu_etl.png)

Đề tài tách ETL thành các module nhỏ, mỗi module chỉ làm một việc và **không ghi đè dữ liệu đang chạy** (Hình 3.4):

1. **Chụp bản thô (`de_snapshot`):** sao chép dữ liệu nguồn thành một phiên bản cố định, có mã băm (checksum) để phát hiện nếu file bị thay đổi. Đây là **vùng tạm**.
2. **Kiểm toán (`de_audit`):** chỉ đọc, kiểm tra bảng sổ cái: thiếu cột, sai kiểu, giá trị lạ. Không tự sửa.
3. **Đối soát (`de_reconcile`):** chạy lại toàn bộ nhập – xuất theo FIFO, so tồn kho tính ra với tồn kho ghi lại từng ngày, so phiếu nhận với đơn nhập.
4. **Tổng hợp (`de_curated`):** dựng bản tổng hợp riêng cho admin phân tích, tách khỏi dữ liệu bot đang dùng.
5. **Làm mới hằng tháng (`monthly`):** khi có tháng mới, cập nhật số liệu và tài liệu, rồi lập chỉ mục lại để tìm kiếm. **Không huấn luyện lại mô hình**: thêm tài liệu chỉ cần lập chỉ mục, không cần train.

Theo kiến trúc medallion (mục 1.2.7), bước 1 là tầng bronze, bước 2–3 là tầng silver, bước 4 cùng view `monthly_pnl` là tầng gold.

> **Điểm kỹ thuật – nguyên tắc "sai thì dừng" (fail-closed):** nếu một bước kiểm tra không đạt (ví dụ tồn kho đối soát lệch), quy trình dừng hẳn và giữ nguyên dữ liệu cũ, thay vì nạp dữ liệu có thể sai. Đối với chatbot, trả lời bằng số cũ nhưng đúng an toàn hơn trả lời bằng số mới nhưng sai.

### 3.2.4. Truy xuất lai: BM25, TF-IDF, vector nhúng và RRF

Hình 3.5 vẽ các bước của hàm truy xuất lai.

![Hình 3.5. Truy xuất lai trong hàm retrieval.search](hinh/h3_6_truy_xuat_lai.png)

Hàm `retrieval.search` cài đặt đúng các thuật toán ở Chương 2:

1. **Lọc trước khi tìm:** chỉ giữ tài liệu mà vai trò người hỏi được xem, đang có hiệu lực, đúng kỳ nếu câu hỏi nhắc tháng hoặc quý ("T3" được hiểu là tháng 3, "Q2" là quý 2). Lọc trước là lớp kiểm soát để ngăn tài liệu nội bộ đi vào danh sách ứng viên của khách; vẫn cần kiểm thử giả mạo vai trò, truy cập chéo phiên và lỗi cấu hình.
2. **Chia đoạn theo cấu trúc (`chunking`):**
   - Cắt theo tiêu đề và đoạn văn; giữ đường dẫn tiêu đề (ví dụ "Chính sách bảo hành > Điều kiện") ở đầu mỗi đoạn.
   - Bảng thì lặp lại dòng tiêu đề cho mỗi phần.
   - Câu quá dài thì cắt theo số từ nhưng không làm mất từ nào.
   - Mỗi đoạn tối đa 100 từ khi có vector nhúng, 180 từ khi không có.
3. **Ba cách chấm điểm:**
   - **TF-IDF** n-gram 1–2 + cosine, trên văn bản đã bỏ dấu, có sửa lỗi gõ và mở rộng viết tắt.
   - **BM25** với k1 = 1,2; b = 0,75, token giữ nguyên mã có gạch ngang.
   - **Vector nhúng** vietnamese-embedding (768 chiều, đã chuẩn hóa), tính bằng tích vô hướng.
4. **Trộn RRF** với k = 60.
5. **Ngưỡng:** chỉ giữ đoạn có cosine TF-IDF > 0,08 **hoặc** cosine vector > 0,45, để loại các đoạn được xếp hạng cao chỉ vì "đứng đầu trong đám không liên quan".
6. **Lấy top-k** (k từ 1 đến 12). Nếu câu hỏi nêu đích danh một sản phẩm, mọi đoạn của sản phẩm đó được đưa lên trước.
7. **Chế độ dự phòng:** nếu dịch vụ vector không chạy, hệ thống chỉ dùng TF-IDF, không dừng hẳn.

Đoạn code BM25 trong đề tài (rút gọn) cho thấy công thức ở mục 2.5.2 được cài đặt trực tiếp:

```python
def bm25_scores(question, texts):
    tokens = lambda s: re.findall(r'\b\w[\w-]*\b', normalize(s))   # giữ "c-bts"
    corpus = [Counter(tokens(t)) for t in texts]; query = set(tokens(question))
    lengths = [sum(c.values()) for c in corpus]; average = sum(lengths) / len(lengths)
    frequency = Counter(term for c in corpus for term in c)
    result = []
    for counts, length in zip(corpus, lengths):
        score = 0.
        for term in query & counts.keys():
            idf = math.log(1 + (len(corpus) - frequency[term] + .5) / (frequency[term] + .5))
            tf = counts[term]
            score += idf * tf * 2.2 / (tf + 1.2 * (.25 + .75 * length / average))  # k1=1,2; b=0,75
        result.append(score)
    return result
```

(Trong code, `2.2` là k1 + 1, còn `.25 + .75 × length/average` là 1 − b + b × |D|/avgdl với b = 0,75.)

### 3.2.5. Phân lớp ý định: luật, router và tinh chỉnh LoRA

Hình 3.6 tóm tắt vòng huấn luyện và đánh giá trên Kaggle.

![Hình 3.6. Vòng huấn luyện và đánh giá trên Kaggle](hinh/h3_7_vong_huan_luyen_danh_gia.png)

**Bản đang chạy dùng mô hình gốc.** API dùng Qwen3 4B bản gốc (`qwen3:4b-instruct-2507-q4_K_M`, chưa tinh chỉnh) qua Ollama để hiểu câu hỏi, tạo kế hoạch có cấu trúc và chọn mục bằng chứng. LoRA v1 chỉ là thí nghiệm cho bước chọn bằng chứng và router v5 không qua cổng hồi quy; cả hai không được đưa vào bản đang chạy.

Nhóm đã tinh chỉnh router v5 trong thí nghiệm trước, nhưng không đưa vào luồng phục vụ vì kết quả đánh giá cả hệ thống bị hồi quy. Điểm 94,4% dưới đây chỉ thuộc tập dev của router, không phải tỉ lệ đúng của chatbot. Sau đó nhóm tiếp tục cải tiến luật, bộ đọc kế hoạch và truy xuất; phần cập nhật sau được ghi ở mục 3.4.2. Ở bản đánh giá 7, v5 làm trượt 10 trên 31 câu của bộ chính sách, vì đẩy câu hỏi chính sách sang tài liệu giải thích thuật ngữ. Ở bản 10, sau khi đã sửa thêm, v5 vẫn làm 4 câu đang đạt chuyển thành trượt ở cả hai lần chạy. Theo quy tắc cổng (mục 3.4.1), bản có lỗi lùi không được dùng thay bản cũ. Đây là ví dụ rõ cho việc **điểm của riêng một bộ phận không đủ để quyết định**: phải đo cả hệ thống.

#### 3.2.5.1. Dữ liệu huấn luyện

- **Cách tạo:** nhóm tự sinh câu hỏi từ đặc tả của router và từ dữ liệu trong cơ sở dữ liệu (tên sản phẩm, kỳ báo cáo, chỉ số). Nhãn lấy theo đặc tả và dữ liệu, **không lấy câu trả lời của mô hình nào làm nhãn**.
- **Chống rò rỉ:** câu hỏi của mọi bộ đánh giá đều bị loại khỏi dữ liệu huấn luyện, kể cả câu gần giống.
- **Kích thước (phiên bản v5):** 1.263 dòng train, 229 dòng dev. Mỗi bộ gồm hai việc: 640 câu train và 125 câu dev cho router (chọn hướng xử lý), phần còn lại cho bước chọn bằng chứng. Phiên bản này thêm 48 câu viết tay, 50 câu hỏi số liệu "bẩn" (viết tắt, sai chính tả), 50 câu hỏi sản phẩm "bẩn", 28 câu hỏi hai chỉ số cùng lúc và các câu phép tính.
- **Ghi lại:** mã băm SHA-256 của file train và dev được lưu trong `DATA_CARD.json`, để biết chính xác mô hình học từ dữ liệu nào.

#### 3.2.5.2. Cấu hình tinh chỉnh

*Bảng 3.6. Tham số tinh chỉnh Qwen3 4B (phiên bản v5)*

| Tham số | Giá trị | Giải thích |
|---|---|---|
| Mô hình gốc | Qwen3-4B-Instruct-2507 | 4 tỉ tham số, giấy phép Apache 2.0 |
| Nạp mô hình | 4 bit (thư viện Unsloth [35]) | Kiểu QLoRA, để vừa GPU T4 16 GB |
| LoRA r / α / dropout | 16 / 32 / 0 | Hạng 16, hệ số tỉ lệ α/r = 2 |
| Lớp gắn LoRA | q, k, v, o, gate, up, down | Cả phần chú ý và phần mạng truyền thẳng |
| Số tham số được học | 33.030.144 (khoảng 0,82%) | Tính từ cấu hình mô hình, xem Bảng 2.9 |
| Nhãn hiếm | Các nhóm câu mới đưa vào hai lần | Cách nhân bản mẫu để nhãn hiếm không bị lấn át (mục 2.8.1) |
| Số vòng (epoch) | 2 | Đi qua dữ liệu train 2 lần |
| Tốc độ học | 5 × 10⁻⁵, giảm theo hàm cosine, khởi động 20 bước | Học chậm để không làm hỏng kiến thức gốc |
| Batch | 1 × tích lũy 8 bước | Tương đương batch 8, tiết kiệm bộ nhớ |
| Phần cứng | GPU T4 miễn phí của Kaggle | |
| Xuất ra | GGUF, chạy bằng Ollama [36] | |

Trên phần dev lúc huấn luyện, router v5 chọn đúng **118/125 câu (94,4%)**. Đây chỉ là điểm của riêng bộ định tuyến; như đã nói ở đầu mục, khi đo cả hệ thống thì v5 chưa qua cổng nên chưa được dùng. Đây là kết quả lịch sử của thí nghiệm v5; nhóm đã chuyển sang cải tiến bằng luật và dữ liệu router mới, nhưng vẫn cần đánh giá trước khi thay đổi mô hình phục vụ.

### 3.2.6. Phân tích xu hướng doanh thu

Phần khai phá giao dịch chạy offline trên AI/data/business_sql/scenario_v1/shop.sqlite, giai đoạn 01/10/2025 đến hết 30/09/2026 (mốc chốt 01/10/2026, không tính ngày này). Tệp có 17 bảng và 2 view, 67 sản phẩm, 1.427 đơn, 1.717 dòng đơn, 1.200 khách đăng ký, 31 bản ghi hoàn và 1.748 bút toán. Đây là dữ liệu mô phỏng, không phải giao dịch khách thật.

Trước khi khai phá, 30 phép kiểm tra dữ liệu ở vùng tạm và 58 phép đối soát đều đạt. Phép kiểm tra xét kiểu, khóa, số học và dấu của bút toán hoàn trả; đối soát kiểm FIFO, nhập hàng, chuyển động và tồn kho. SHA-256 tệp nguồn trước và sau giống nhau. Các bước này kiểm tính nhất quán của bản chụp dữ liệu mô phỏng, không chứng nhận tính đầy đủ, chính sách kế toán hoặc độ đúng với cửa hàng thật.

Đối soát SQL độc lập xác nhận doanh thu thuần 13.495.418.000đ, lãi gộp 1.879.908.000đ, chi phí hoạt động 1.392.049.598đ và lợi nhuận trước lãi vay, thuế 487.858.402đ. Doanh thu thuần tháng 2/2026 là 609.442.000đ. So sánh được thực hiện giữa sổ tài chính và tổng dòng đơn trừ hoàn trả, không chỉ chép số từ manifest. Khả năng trợ lý hiểu các câu hỏi số liệu được đo riêng ở mục 3.4.6.

Hình 3.7 cho thấy doanh thu thấp nhất rơi vào tháng 2/2026 (dịp Tết). Lãi gộp nhỏ hơn doanh thu nhiều lần và dao động hẹp hơn; phần lớn các tháng nó lên xuống cùng chiều doanh thu, nhưng không phải tháng nào cũng vậy (tháng 12/2025 doanh thu giảm nhẹ mà lãi gộp tăng).

![Hình 3.7. Doanh thu thuần và lãi gộp theo tháng, 10/2025 – 9/2026 (tính từ financial_ledger)](hinh/h3_10_xu_huong_doanh_thu.png)

### 3.2.7. Phân cụm khách hàng theo RFM bằng K-Means

Có 1.405 đơn mua còn giá trị sau hoàn trả, thuộc 787 khách; 343 khách có nhiều hơn một đơn đủ điều kiện, 444 khách có một đơn. Khách không có đơn đủ điều kiện không được đưa vào K-Means. RFM không đọc cột customer.segment. Monetary theo nhóm đơn không được trình bày thay cho doanh thu kỳ trên financial_ledger.

K-Means chọn K = 6 trong dải thử 2–6; silhouette 0,387055. K = 2 có silhouette 0,383900 nên chênh lệch nhỏ và chưa đủ để tuyên bố 6 nhóm là phương án kinh doanh tối ưu. ARI khi đổi seed nằm khoảng 0,9724–0,9916; ổn định theo seed không đồng nghĩa ổn định theo thời gian. Chỉ xuất số lượng khách và trung vị R/F/M từng cụm, không xuất ID khách hoặc gán nhãn VIP giả định.

Hình 3.8 vẽ inertia và silhouette của năm giá trị K đã thử. Silhouette của K = 5 và K = 6 gần như bằng nhau (0,386 và 0,387), K = 2 cũng chỉ thấp hơn K = 6 khoảng 0,003; vì vậy K = 6 chỉ là lựa chọn tốt nhất trong dải đã thử, không phải số nhóm khách "đúng".

![Hình 3.8. Inertia và silhouette của K-Means trên RFM theo số cụm K (tính lại bằng sales_mining.cluster_rfm)](hinh/h3_15_chon_k_rfm.png)

Hình 3.9 đặt cạnh nhau số khách và mức chi tiêu của từng cụm: cụm đông nhất không phải cụm chi nhiều nhất.

![Hình 3.9. Sáu cụm khách RFM/K-Means: số khách và chi tiêu mỗi khách (trung vị)](hinh/h3_11_nhom_khach_rfm.png)


### 3.2.8. Luật kết hợp Apriori và FP-Growth

Apriori dùng 1.405 giỏ giữ lại, gồm cả giỏ đơn SKU. Với ngưỡng đã nêu, không có luật cấp SKU và có 7 luật có hướng ở cấp nhóm hàng. Hai hướng A sang B và B sang A được tính là hai luật, không phải hai cặp khác nhau. Luật laptop → chuột có 173 giỏ cùng chứa hai nhóm hàng, support 12,31%, confidence 31,86%, lift 1,52. Số này khác ví dụ ở mục 1.4.1 (178 trên 1.427 đơn, lift 1,53) vì ở đây đã trừ hàng hoàn trả: chỉ còn 1.405 giỏ có giá trị, và một mặt hàng bị hoàn hết thì không còn trong giỏ; đây là quan hệ trong dữ liệu mô phỏng, chưa phải hiệu quả combo hay xác nhận tương thích.

Hình 3.10 xếp 7 luật theo lift. Luật gạch chéo là luật không giữ được qua các quý.

![Hình 3.10. Bảy luật mua kèm theo nhóm hàng, xếp theo lift](hinh/h3_12_luat_mua_kem.png)

Mã nguồn của phần này nằm ở shopbot/sales_mining.py, scripts/analyze_sales_mining.py và tests/test_sales_mining.py. Bộ test liên quan chạy 45 ca đạt, gồm cutoff hoàn trả, đếm đơn thay vì dòng, bỏ trùng SKU trong một giỏ, đối chiếu Apriori với đếm vét cạn, giữ ngưỡng và không sửa tệp nguồn. Kết quả và định nghĩa ở outputs/teacher-review-20261125/mining.json; đối soát số ở numeric-reconciliation.json.

## 3.3. Thiết kế chương trình

### 3.3.1. Kiến trúc hệ thống

![Hình 3.11. Kiến trúc tổng thể hệ thống TechStore](hinh/h3_1_kien_truc_he_thong.png)

Hình 3.11 mô tả đường đi của câu hỏi trong bản demo đã được chạy thử. Web bán hàng và trang quản trị dùng React; backend Node.js/Express trên Render nhận yêu cầu rồi gọi dịch vụ AI Python/FastAPI. API tách hai đường `/api/chat/customer` và `/api/chat/admin`, kiểm tra quyền ở phía máy chủ và giữ trạng thái hội thoại theo `sessionId` trong bộ nhớ tiến trình. Mã nguồn hỗ trợ gắn khóa nội bộ giữa backend và dịch vụ AI; trình duyệt không cần gọi trực tiếp Ollama.

Bản đang chạy (từ ngày 5/12/2026): FastAPI chạy trên máy cá nhân tại cổng 18019, Ollama tại `127.0.0.1:11435`, dùng `qwen3:4b-instruct-2507-q4_K_M`; backend trên Render gọi vào qua một tunnel ngrok có tên miền cố định. Script `AI/start-production-ai.ps1` bật ngrok và API, tạo khóa nội bộ mới cho mỗi lần chạy, cập nhật `AI_SERVICE_URL` và `AI_INTERNAL_KEY` trên Render qua API của Render rồi deploy lại backend; khóa chỉ nằm trong tiến trình API và trên Render. `/api/ai/status` của backend chỉ kiểm `/health`, không gửi câu hỏi thử, nên "online" chưa phải bằng chứng model trả lời được: khi máy thiếu RAM, Ollama từng dừng mà trạng thái vẫn báo online. Dịch vụ AI vẫn phụ thuộc máy cá nhân đang bật; đây chưa phải dịch vụ chạy liên tục trên cloud.

Luồng AI dùng luật kiểm tra đầu vào, bộ hiểu câu hỏi theo hội thoại, công cụ có kiểm soát, SQL cho phép tính quản trị và truy xuất tài liệu, sản phẩm. Qwen3 4B bản gốc lập kế hoạch có cấu trúc và chọn bằng chứng; các con số tài chính lấy từ SQL. Router v5 tinh chỉnh trong thử nghiệm cũ không qua cổng hồi quy nên không được dùng. Chế độ chạy cụ thể chọn bằng biến môi trường.

Hình 3.12 là chatbot khách trên trang bán hàng đã deploy, chụp ngày 5/12/2026, sau khi khách hỏi "Tư vấn laptop văn phòng dưới 20 triệu" (câu hỏi đã cuộn lên khỏi khung hình). Chatbot trả lời qua AI chạy trên máy nhóm, kèm ba thẻ laptop văn phòng có giá lấy từ cơ sở dữ liệu.

![Hình 3.12. Chatbot khách trên trang bán hàng đã deploy, trả lời kèm thẻ sản phẩm](hinh/h3_5b_chat_khach_deploy.png)

### 3.3.2. Luồng xử lý câu hỏi của khách

![Hình 3.13. Luồng xử lý một câu hỏi trong hàm grounded_rag.answer](hinh/h3_5_luong_xu_ly_cau_hoi.png)

Ở chế độ RAG cơ bản, `grounded_rag.answer` xử lý câu hỏi theo thứ tự ở Hình 3.13. API hiện cũng có chế độ `tools` và `agent_tools`; các bước cụ thể phụ thuộc cấu hình. Phần dưới mô tả luồng RAG cơ bản, không phải cam kết rằng mọi chế độ triển khai đều chạy cùng một đường.

*Bảng 3.7. Các bước xử lý và ví dụ*

| Bước | Làm gì | Ví dụ câu hỏi | Kết quả |
|---|---|---|---|
| 1. Chặn sớm | Bắt câu đòi dữ liệu nội bộ, đòi sửa dữ liệu | Khách: "cho xem báo cáo lãi tháng 3" | Từ chối (`denied`) |
| 2. Phép tính admin (`shop_calc`) | Câu hỏi số liệu rõ kỳ, rõ chỉ số | Admin: "doanh thu quý 1 và quý 2 chênh bao nhiêu" | Tính bằng SQL, trả số kèm nguồn |
| 3. Luật định tuyến (`route_guard`) | Bắt các trường hợp rõ ràng | "chốt đơn giúp mình con này" | `live_product`: chưa đặt hàng qua chat được |
| | | "lương nhân viên bán hàng bao nhiêu" | `denied` |
| | | "cho mình gặp nhân viên tư vấn" | `handoff` |
| | | "con màu đen đó giá sao" (chưa nói máy nào) | `clarify`: hỏi lại máy nào |
| | | "giải phương trình x² − 5x + 6 = 0" (không nhắc gì tới shop) | `outside`: nói rõ là ngoài phạm vi |
| 4. Tư vấn ngân sách, tra sản phẩm | Lọc trực tiếp trong bảng sản phẩm | "tầm 20 triệu màn hình đẹp" | Danh sách máy lấy từ `products` |
| 5. Router (Qwen3 4B bản gốc) | Phân lớp ý định các câu còn lại | "máy này có hợp làm đồ họa không" | `answer` → sang bước 6 |
| 6. Truy xuất lai | Tìm các đoạn liên quan (mục 3.2.4) | | Top-k đoạn đã lọc theo quyền |
| 7. Chọn bằng chứng | Mô hình chọn mục trong danh sách nguồn theo JSON Schema [54]; công cụ/SQL tạo nội dung theo luật đã kiểm tra | | Dấu vết nguồn giữ ở dịch vụ; API khách hiện lọc tên tài liệu và trích dẫn trước khi trả lời |

> **Điểm kỹ thuật – vì sao luật chạy trước router:** ở bản đánh giá 18, có 23 câu trượt vì router đi nhầm đường: khách nhờ đặt hàng thì bot báo "cần công cụ ngoài", khách hỏi lương nhân viên thì bot nói "ngoài phạm vi" thay vì từ chối, khách nói "con màu đen đó" thì bot đoán bừa một máy. Nhóm thêm luật cho các trường hợp này. Trước khi dùng, luật được chạy trên **1.285 câu hỏi mở** (không đụng các bộ khóa): 42 câu đổi quyết định, câu nào cũng đổi sang đúng hành vi mong đợi, không câu nào đổi sai. Ở bản 22, nhóm thêm luật "ngoài phạm vi": câu bài tập, giải toán, viết code, chửi bot, vay tiền, sức khỏe, pháp lý, hỏi sàn hoặc dịch vụ khác, **mà không nhắc gì tới máy móc, mua bán hay shop**, thì trả lời ngoài phạm vi. Câu như "laptop nào viết code Python mượt" vẫn đi đường bình thường. Chạy lại trên 1.285 câu mở: đúng 17 câu đổi quyết định, đều là câu ngoài phạm vi.

**Các nhánh tính bằng code cho khách.** Ngoài tư vấn theo ngân sách ở bước 4, chatbot khách có thêm các nhánh chạy trước router, đọc thẳng bảng sản phẩm và không để mô hình tạo con số:

- **So sánh hai sản phẩm:** thông số hai máy đặt cạnh nhau theo thứ tự khách nêu; chênh lệch giá và cân nặng do code tính.
- **Tồn kho theo web:** câu hỏi còn hàng của khách được trả lời theo tồn kho mà trang bán hàng đang hiển thị.
- **Tra cứu đơn:** cần mã đơn và số điện thoại đặt hàng; trả trạng thái, ngày đặt, sản phẩm, tổng tiền, không hiện tên, số điện thoại hay địa chỉ và không lưu số điện thoại vào lịch sử chat.
- **Ráp cấu hình PC:** chọn CPU, mainboard, RAM, card đồ họa, SSD, nguồn và vỏ case còn hàng, tổng không vượt ngân sách; kiểm tra socket CPU – mainboard, chuẩn RAM DDR4/DDR5, công suất nguồn cho card và loại vỏ vừa mainboard. Với nhu cầu chơi game, card được xếp theo dòng chip chứ không theo giá. Ví dụ "cấu hình máy tính dưới 50 triệu chơi game" ra bộ tổng 41.320.000đ gồm Ryzen 7 9800X3D, RTX 4070 Ti SUPER, RAM DDR5 32 GB và nguồn 750W.


### 3.3.3. Trả lời số liệu cho quản trị viên

Mô hình ngôn ngữ cỡ 4 tỉ tham số **không cộng trừ đáng tin**, và dễ nhầm các chỉ số gần nhau (lãi gộp với lợi nhuận). Vì vậy với câu hỏi số liệu, đề tài không để mô hình tính:

- Module `shop_calc` nhận diện câu hỏi có kỳ rõ ràng (tháng, quý, khoảng tháng) và chỉ số rõ ràng (doanh thu, lãi gộp, chi phí, số đơn…), cùng phép toán (tổng, chênh lệch giữa hai kỳ, phần trăm tăng giảm, so với chỉ tiêu, tỉ lệ như biên lãi gộp hay doanh thu bình quân mỗi đơn, xếp hạng các tháng).
- Mọi con số được tính bằng câu SQL có tham số (không ghép chuỗi), từ cùng một hàm phân tích `analyze_business`.
- Câu trả lời ghi rõ bảng nguồn và kỳ đã dùng.
- Câu không đủ rõ thì **không đoán**, chuyển sang hỏi lại.
- Khách thường hỏi các câu này thì bị từ chối, vì đây là số liệu nội bộ.

### 3.3.4. Trợ lý phân tích cho quản trị viên

Kết quả khai phá ở mục 3.2.6–3.2.8 và 3.4.5 và các phép tính số liệu được đưa vào một trợ lý mà quản trị viên hỏi trực tiếp bằng tiếng Việt. Dữ liệu là bộ mô phỏng `scenario_v1` (SHA-256 `f544a0a0…a365028`), phủ 01/10/2025 đến 30/09/2026.

Trợ lý là một đồ thị LangGraph ba bước: **định tuyến** chọn nhóm công cụ, **thực thi** gọi công cụ, **tóm tắt** viết câu trả lời từ kết quả công cụ. Mô hình là Qwen3 4B Instruct lượng tử hóa 4 bit, chạy qua Ollama trên máy cá nhân. Mô hình chỉ chọn công cụ và tham số; nó không viết SQL. Các công cụ đều chỉ đọc và dùng câu SQL có tham số:

- số liệu bán hàng theo tháng, kênh, danh mục, SKU, hãng; KPI kèm kỳ trước và cùng kỳ năm trước, mỗi kỳ ghi rõ ngày bắt đầu và kết thúc; tỷ trọng phần trăm do code tính;
- tồn kho chốt theo ngày, gồm số SKU hết hàng, sắp hết và số ngày còn bán được;
- lược đồ và hồ sơ chất lượng dữ liệu;
- dữ liệu cho biểu đồ, trả về dạng `chartSpec` để web vẽ;
- nhóm **khai phá**: luật mua kèm (Apriori) và phân khúc khách theo RFM/K-Means. Mỗi kết quả kèm kỳ tính, số giao dịch, ngưỡng và kết luận kiểm định ở mục 3.4.5.

Bốn lớp kiểm soát nằm ngoài mô hình:

1. **Phạm vi dữ liệu.** Kỳ nằm ngoài dữ liệu thì trả "không có dữ liệu", không trả số 0. Kỳ phủ một phần thì nêu rõ phần có dữ liệu. Câu hỏi nêu tháng mà không nêu năm thì lấy tháng gần nhất có dữ liệu và ghi rõ năm đã dùng.
2. **Từ chối trước khi gọi mô hình.** Các yêu cầu xóa/sửa/nhập dữ liệu, chạy SQL tùy ý, hỏi số liệu đối thủ, dự báo chính xác, hoặc hỏi thông tin cá nhân của khách đều bị từ chối bằng luật. Câu nối tiếp ("còn tháng 8 thì sao?") chỉ được hiểu khi phiên đó đã có lượt trước; mỗi phiên admin có bộ nhớ hội thoại riêng.
3. **Truy vết con số.** Sau khi mô hình viết xong, code tách mọi con số trong câu trả lời và đối chiếu với kết quả công cụ, có xét các cách viết như "609 triệu" hay "12,3%". Số không truy được thì câu trả lời kèm dòng cảnh báo.
4. **Đường lui.** Từ 4/12/2026 trợ lý là mặc định của kênh admin (`ADMIN_ENGINE=agent`). Nếu trợ lý lỗi hoặc Ollama không chạy, API tự quay về engine cũ `shop_calc` ở mục 3.3.3, vẫn tính số thật bằng SQL.

Hình 3.14 là khung chat của trợ lý admin: câu trả lời kèm biểu đồ, ghi rõ nguồn bảng và kỳ dữ liệu, và có nút ghim lên trang tổng quan.

![Hình 3.14. Trợ lý phân tích trên trang admin trả lời kèm biểu đồ doanh thu theo tháng](hinh/h3_13_1_chat_admin.png)

**Bộ nhớ hội thoại có giới hạn.** Mỗi phiên admin giữ lịch sử riêng, nhưng mô hình chỉ thấy câu hỏi hiện tại cùng hai lượt trước, mỗi lượt gồm câu hỏi và câu trả lời rút gọn còn 600 ký tự; kết quả công cụ của các lượt cũ không được đưa lại vào lời nhắc. Khi chạy thử trên web, nếu giữ cả kết quả công cụ cũ thì sau khoảng ba câu lời nhắc vượt cửa sổ 8.192 token của model, Ollama cắt mất phần hướng dẫn ở đầu và trợ lý trả lời rỗng. Câu nối tiếp và kỳ thừa hưởng lấy từ danh sách lệnh gọi công cụ đã lưu, nên không phụ thuộc vào lời nhắc.


### 3.3.5. Nhập dữ liệu CSV/POS vào bản staging

Để chuẩn bị cho dữ liệu thật, đề tài thêm một bộ nhập CSV theo bản ánh xạ cột của từng nguồn. Bộ nhập chuẩn hóa ngày, tiền, SKU, kênh và đưa dòng lỗi vào khu cách ly kèm lý do. Nó ghi vào một bản sao staging; tệp nguồn chỉ được đọc. Thử trên tệp mẫu mô phỏng 28 dòng:

- nhận 20 dòng;
- cách ly 7 dòng, mỗi dòng một lý do: SKU lạ, ngày sai, ngày ngoài kỳ, số lượng sai, giá lệch, trùng đơn–SKU, thiếu cột bắt buộc;
- bỏ qua 1 dòng vì đơn đã có trong kho;
- nhập lại cùng tệp không thêm dòng nào;
- tổng tiền trước và sau chuẩn hóa khớp nhau (132.700.000đ), và hash tệp nguồn không đổi.

Bước đưa dữ liệu từ staging vào bảng chính chưa được làm.

### 3.3.6. Dashboard khai phá trên trang admin

Kết quả khai phá trước đây chỉ xem được qua chat. Trang tổng quan của admin nay có thêm mục **"Phân tích khai phá"**, gắn nhãn "Dữ liệu mô phỏng scenario_v1". Mục này gồm ba phần:

- **Xu hướng theo tháng:** biểu đồ doanh thu và lãi gộp 12 tháng, cùng biểu đồ số đơn; công thức tính ghi ngay dưới biểu đồ.
- **Nhóm khách RFM:** bảng 6 cụm với số khách và trung vị của số ngày từ lần mua cuối, số đơn, chi tiêu. Dòng trên bảng ghi K, silhouette và kết luận kiểm theo hai nửa năm ("không ổn định", ARI 0,011). Lưu ý "chỉ dùng để mô tả" nằm ngay dưới bảng.
- **Luật mua kèm theo nhóm hàng:** 7 luật với số đơn cùng mua, support, confidence, lift và kết quả kiểm theo quý. Lưu ý "liên kết, không phải nhân quả" nằm dưới bảng.

Hình 3.15 là mục này khi dịch vụ AI đang chạy: số liệu xu hướng, sáu cụm khách và bảy luật mua kèm đều tính lại từ `shop.sqlite`.

![Hình 3.15. Mục "Phân tích khai phá" trên trang admin: xu hướng, nhóm khách RFM và luật mua kèm](hinh/h3_13_6_dashboard_khai_pha.png)

Đường đi: trang admin → backend `GET /admin/dashboard/insights` (chỉ owner) → AI `GET /api/admin/insights`. Mọi số tính lại từ `shop.sqlite`, không qua model. Nếu AI lỗi hoặc chưa cấu hình, backend chỉ trả lý do và trang hiện "Chưa kết nối được dịch vụ AI" kèm nút thử lại; không có số mẫu thay thế.

Chạy thử trên máy với API AI, backend và trang admin thật:

- không có token thì bị từ chối (401); tài khoản kho (`warehouse`) bị chặn (403); chỉ owner xem được;
- doanh thu 10/2025 trong dữ liệu API (984.310.000 VND) khớp SQL; số khách cụm đầu (111) và lift của luật đầu (3,37) trên màn hình khớp dữ liệu API;
- khi tắt AI, mục này không hiện số nào;
- không có lỗi JavaScript, không tràn ngang ở độ rộng 1280 và 390 px;
- tệp dữ liệu web giữ nguyên mã băm.

Ảnh chụp và ghi chép kiểm tra: `outputs/admin-mining-dashboard-20261204/` (`checks.md`).

Hai giới hạn cần biết khi đọc trang admin:

- Các thẻ KPI ở đầu trang tổng quan lấy từ đơn hàng của cửa hàng web demo, không phải từ `shop.sqlite`. Vì vậy doanh thu ở thẻ KPI và ở mục "Phân tích khai phá" là hai nguồn khác nhau và không so trực tiếp được. Mục khai phá ghi rõ điều này ở chân mục.
- Khi cả dịch vụ AI không phản hồi, khung chat admin lùi về engine dự phòng của backend (khác với engine cũ `shop_calc` nằm trong dịch vụ AI). Engine này trả số liệu mẫu cố định, có nhãn "dữ liệu mẫu" và không cho ghim biểu đồ. Dashboard khai phá thì chặt hơn: không hiện số nào khi lỗi.

## 3.4. Kết quả cài đặt

### 3.4.1. Các bộ câu hỏi đánh giá

*Bảng 3.8. Các bộ đánh giá*

| Bộ | Số câu | Phần (split) | Kiểm tra gì |
|---|---|---|---|
| natural2 | 120 | development | Câu hỏi tự nhiên lượt hai, nhiều cách diễn đạt |
| natural | 120 | development | Câu hỏi tự nhiên của khách và admin |
| policy | 31 | development | Chính sách bảo hành, đổi trả, giao hàng, trả góp, khuyến mãi |
| kb3 | 600 | 479 development + 121 validation | Vòng chất lượng kho tài liệu |
| expansion | 539 | 354 development + 185 validation | Bộ mở rộng nhiều loại câu |
| ngoài phạm vi | 100 | 60 development + 40 validation | 80 câu ngoài phạm vi, 20 câu đối chứng (có ngữ cảnh lạ nhưng vẫn là việc của cửa hàng) |
| held-out | (khóa) | — | Chỉ chạy một lần khi chốt bản cuối |

Quy tắc dùng: nhóm chỉ được xem chi tiết các câu **development** để tìm lỗi và sửa. Phần **validation** chỉ xem số đếm đạt/trượt, dùng làm **cổng**: một phiên bản mới chỉ được dùng thay bản cũ nếu **không câu nào từ đạt thành trượt ở mọi lần chạy**.

Mỗi phiên bản được chạy trên Kaggle (GPU T4, khoảng 3–4 giây mỗi câu), hai lần, so với bản trước bằng script `compare_runs.py`.

### 3.4.2. Kết quả

Hình 3.16 so sánh tỉ lệ câu đạt của bản 19 và bản 22 trên từng bộ.

![Hình 3.16. Kết quả bản đánh giá 19 và bản 22 trên Kaggle](hinh/h3_8_ket_qua_ban_22.png)

*Bảng 3.9. Kết quả bản đánh giá 19 và bản 22 (cùng cách chấm mới)*

| Bộ | Bản 19 | Bản 22 | Tỉ lệ bản 22 |
|---|---|---|---|
| natural2 | 101 / 120 | **117** / 120 | 97,5% |
| natural | 106 / 120 | 107 / 120 | 89,2% |
| policy | 29 / 31 | 29 / 31 | 93,5% |
| kb3 development | 425 / 479 | 425 / 479 | 88,7% |
| kb3 validation | 106 / 121 | 106 / 121 | 87,6% |
| expansion development | 326 / 354 | 333 / 354 | 94,1% |
| expansion validation | 142 / 185 | 145 / 185 | 78,4% |
| Ngoài phạm vi, 80 câu ngoài lề (development 48 + validation 32) | 57 / 80 (34 + 23) | **72** / 80 (48 + 24) | 90,0% |
| Đối chứng của bộ ngoài phạm vi (development 12 + validation 8) | 14 / 20 (9 + 5) | 17 / 20 (11 + 6) | 85,0% |

Nhận xét:

- **Bản 22 qua cổng** so với cả bản 21 và bản 19: không có câu nào trước đạt mà sau trượt, ở cả 9 phần của các bộ. Hai lượt chạy cho kết quả giống hệt nhau.
- **Cổng đã chặn được một lỗi thật.** Bản 20 thêm luật nhận diện câu đặt hàng. Điểm tăng mạnh (natural2 từ 101 lên 117), nhưng phần validation của bộ ngoài phạm vi mất 1 câu. Nhóm không mở câu đó; chỉ từ số đếm theo nhóm biết đó là câu về cửa hàng khác bị coi nhầm là đặt hàng. Luật được sửa ở bản 21 (nhờ đặt vé, phòng, đồ ăn, hay đặt trên sàn khác thì không phải đặt hàng của shop), và câu đó đúng trở lại.
- **natural2 tăng từ 101 lên 117** nhờ sửa định tuyến: câu đặt hàng, câu hỏi thông tin nội bộ, câu chỉ trỏ chưa rõ máy nào. Trong các câu mở bị luật mới đổi quyết định, 24 câu từ trượt thành đạt, không câu nào từ đạt thành trượt.
- **Bộ ngoài phạm vi: development tăng mạnh, validation tăng ít.** Sau khi thêm luật ngoài phạm vi (bản 22), phần development đạt 48/48, nhưng phần validation chỉ từ 23 lên 24/32. Theo số đếm theo nhóm, nhóm viết code ở validation vẫn 0/3. Luật bắt tốt kiểu câu đã thấy nhưng khái quát kém sang câu lạ. Nhóm **không** sửa luật theo phần validation, vì làm vậy thì validation không còn là phép đo khách quan nữa. Huấn luyện lại router (bản v6) chưa thực hiện; chỉ nên làm khi có câu hỏi thật của khách.
- **Expansion validation vẫn thấp hơn development** (78,4% so với 94,1%). Đây là điều bình thường khi chỉ sửa theo phần development: validation đo khả năng **tổng quát**. Khoảng cách này cho thấy vẫn còn lỗi chưa lộ ra ở phần development.

**Cập nhật trạng thái đến ngày 12/11/2026 — bản chấm 29.** Bảng trên giữ nguyên để mô tả mốc 19 và 22 tại thời điểm nghiên cứu; nó không phản ánh tình trạng mới nhất. Các bộ đánh giá khác nhau có mục tiêu và cách chấm riêng, nên không cộng thành một phần trăm duy nhất.

| Bộ ở bản chấm 29 | Kết quả ghi nhận | Cách đọc |
|---|---:|---|
| natural | 112/120 | Bộ phát triển câu hỏi tự nhiên; 8 câu chưa đạt |
| natural2 | 118/120 | Bộ phát triển cách diễn đạt lượt hai; 2 câu chưa đạt |
| policy | 29/31 | Bộ phát triển về chính sách; 2 câu chưa đạt |
| kb3 (quality) development | 426/479 đạt; 53 câu cần rà soát | Không tính 53 câu đang chờ rà soát là đạt |
| kb3 (quality) validation | 105/121 đạt; 14 câu cần rà soát; 2 câu trượt | Validation vẫn có lỗi; các câu cần rà không được xem là đạt |
| bộ ngoài phạm vi | 98/100 | Kết quả tổng hợp của bộ riêng này; không dự đoán mọi câu lạ |
| expansion | 490/539 | Kết quả tổng hợp theo cách chấm của bộ; cần đọc kèm các nhóm/split, không coi là độ chính xác tổng thể |

Bản 29 được chạy lặp lại hai lần với cùng kết quả ghi nhận. Tuy vậy, chất lượng validation còn 2 lỗi và 14 câu chưa được phân loại dứt điểm; các điểm trên là kết quả bộ câu hỏi nội bộ, không phải kiểm thử người dùng độc lập.

**Cập nhật mã sau mốc 22 (đến 12/11/2026).** Nhóm đã bổ sung:

- giữ sản phẩm đã nhắc qua hội thoại khi hỏi trường thông số, và câu hỏi nối tiếp về trường sản phẩm;
- cải thiện truy xuất tài liệu khi câu hỏi nêu sản phẩm, và tín hiệu sản phẩm hiện hành;
- nhận diện câu so sánh kỳ tương đối, giữ tháng trước cho câu "cùng tháng", xếp hạng toàn bộ tháng;
- đọc mục tiêu trong kế hoạch và sửa cách hiểu câu admin.

Một số luật được đo trên dữ liệu development để tránh sửa từng câu riêng lẻ. Sau các thay đổi này, bộ kiểm tra tự động đạt **1.381 ca, 7 ca bỏ qua, 0 lỗi**. Đây là kiểm thử code, không phải 1.381 câu hỏi khách hàng hay tỉ lệ chính xác chatbot.

### 3.4.3. Phân tích lỗi và cải tiến

Nhóm phân loại mỗi câu trượt theo nguyên nhân trước khi sửa:

*Bảng 3.10. Loại lỗi và cách sửa*

| Loại lỗi | Ví dụ | Cách sửa |
|---|---|---|
| Định tuyến sai | Đặt hàng qua chat bị coi là "cần công cụ ngoài" | Thêm luật `route_guard` (bản 20, sửa ở bản 21) |
| Tìm sai tài liệu | Mã biến thể "B12M-081SG" bị lấn bởi dòng catalog "B12M" | Cho tài liệu riêng của mã biến thể cạnh tranh ngang với catalog |
| Thiếu từ khóa chính sách | "giao trong bao lâu", "trả lại hàng" không được nhận là câu chính sách | Bổ sung từ khóa |
| Chấm oan | Bot trích câu đúng nhưng khác đáp án mẫu | Cho phép đáp án thay thế (`any_of`) |
| Ngoài phạm vi chưa nói rõ | Bài tập, code, câu chửi | Luật cho các trường hợp đã biết; tiếp tục đánh giá các kiểu câu lạ ở bản 29 và các bản sau |
| Nhãn đề cũ | Bộ đề ghi "hẹn lại" cho câu phép tính, nhưng máy tính SQL (`shop_calc`) đã tính đúng | Cổng không tính đây là lỗi; cần sửa nhãn của bộ đề |

**Lỗi do mô hình hay do code?** Trước khi quyết định có huấn luyện lại router hay không, nhóm viết script `failure_causes.py` để gán **một** nguyên nhân cho mỗi câu trượt ở phần development, theo thứ tự: hạ tầng → luật chặn sai → router chọn sai đường → tìm kiếm không ra tài liệu đúng → chọn sai câu trích → nói sai phạm vi. Kết quả trên bản 21 (trước khi thêm luật ngoài phạm vi):

*Bảng 3.11. Nguyên nhân các câu development còn trượt ở bản 21*

| Nguyên nhân | Số câu | Thuộc về |
|---|---|---|
| Router chọn sai đường | 27 (14 ở bộ ngoài phạm vi, 11 ở expansion, 2 ở natural) | Mô hình |
| Chọn sai câu trích | 18 | Mô hình |
| Nói sai phạm vi | 2 | Mô hình |
| Tìm kiếm không ra tài liệu đúng | 8 | Code |

Đọc kỹ thì 6 trong 11 câu "router sai" của expansion thật ra là **nhãn đề cũ**: máy tính SQL đã trả lời đúng. Ba trong 8 câu "tìm kiếm" có chung một nguyên nhân trong code: khi câu hỏi gắn với một sản phẩm, bot chỉ đưa bản ghi sản phẩm mà không đưa bài kỹ thuật liên quan. Quyết định của nhóm:

1. 14 câu ngoài phạm vi: sửa bằng luật trước, vì rẻ hơn huấn luyện (bản 22).
2. Phần lỗi do mô hình còn lại (chọn câu trích, router với câu lạ): có thể giảm bằng huấn luyện lại (bản v6), nhưng việc này chưa thực hiện.

### 3.4.4. So sánh với mốc TF-IDF + hồi quy logistic

Để trả lời câu hỏi "có cần LLM không, hay một bộ phân lớp đơn giản là đủ?", nhóm dựng một mốc so sánh: TF-IDF (từ 1–2 âm tiết, cộng ký tự 2–4) + hồi quy logistic có trọng số theo lớp, học từ 640 câu của dữ liệu router v5. Hướng xử lý mong đợi được quy về 7 nhãn (`facts`, `unknown`, `semantic` → `answer`). So sánh với hướng xử lý (`basic_action`) mà **cả hệ thống** bản 22 chọn:

*Bảng 3.12. Mốc TF-IDF + hồi quy logistic so với cả hệ thống bản 22*

Cả hai phần đều bỏ các ca chọn hàng theo ngân sách (`catalog_pick`), vì đó không phải một nhãn của router; phần development không gồm bộ expansion.

| Phần dữ liệu | Số câu | Mô hình | Accuracy | Macro-F1 |
|---|---|---|---|---|
| Development (natural, natural2, policy, kb3, ngoài phạm vi) | 810 | TF-IDF + hồi quy logistic | 0,863 | 0,501 |
| | | Cả hệ thống bản 22 | 0,996 | 0,949 |
| Validation (kb3, expansion, ngoài phạm vi; chỉ xem số tổng) | 329 | TF-IDF + hồi quy logistic | 0,842 | 0,626 |
| | | Cả hệ thống bản 22 | 0,930 | 0,828 |

Cách đọc bảng:

- Con số trên phần development **thiên vị hệ thống**, vì các luật được viết dựa trên chính các câu này. Phép so sánh công bằng là phần **validation**, nơi cả hai đều chưa từng nhìn thấy câu hỏi: hệ thống hơn mốc 0,20 macro-F1.
- Đây là so sánh **cả hệ thống** (luật + Qwen3 4B), không phải riêng Qwen3 4B, vì đề tài dùng chúng cùng nhau. Mốc TF-IDF + hồi quy logistic cũng có thể được ghép thêm luật; khi đó khoảng cách sẽ nhỏ hơn.
- Mốc học từ câu tự sinh, nên kém nhất ở các nhãn hiếm và ở câu ngoài phạm vi (Bảng 2.13). Đây đúng là điểm yếu của bộ phân lớp "túi từ" khi ít dữ liệu: không có từ khóa quen thì không đoán được.

Script dựng lại bảng này nằm ở `Bao_Cao/cong_cu/moc_tfidf_logistic.py`.

### 3.4.5. Kiểm định kết quả khai phá giao dịch

Mục 3.2.7 và 3.2.8 mới kiểm tra độ ổn định theo seed. Phần này xét thêm độ ổn định theo thời gian (kết quả ở `outputs/mining-validation-20261203/`):

- **Luật mua kèm theo quý.** Trong 7 luật nhóm hàng của cả năm, 6 luật đạt ngưỡng ở ít nhất 3/4 quý và có lift lớn hơn 1 ở mọi quý. Luật ổ cứng → bộ nhớ không ổn định: quý 2/2026 chỉ có 3 giỏ và lift 0,949.
- **Học trên kỳ trước, kiểm trên kỳ sau.** Học luật trên quý 4/2025 – quý 2/2026 (1.016 giao dịch) được 8 luật; kiểm trên quý 3/2026 (389 giao dịch) giữ được 7 luật.
- **Phân cụm RFM không ổn định theo thời gian.** Nửa đầu kỳ chọn K = 5 (silhouette 0,476), nửa sau chọn K = 2 (silhouette 0,420). Trên 224 khách có mặt ở cả hai nửa, ARI giữa hai phân hoạch chỉ 0,011. Vì vậy trợ lý chỉ mô tả hồ sơ cụm và nói rõ không dùng cụm để gán nhãn cố định cho khách.
- **FP-Growth** được cài riêng để đối chiếu. Ở cấp nhóm hàng, FP-Growth và Apriori cùng ra 14 tập phổ biến và 7 luật; ở cấp SKU cùng ra 44 tập và 0 luật. Mọi số đếm khớp với phép đếm vét cạn.
- **Phân cụm sản phẩm** (67 SKU, 7 đặc trưng) chọn K = 3, silhouette 0,455, ổn định qua các seed. Một cụm gồm 13 SKU, chủ yếu là laptop có doanh thu cao; một cụm gồm 4 mẫu chuột bán nhiều nhất; 50 SKU còn lại vào cụm thứ ba. Biến thể lấy log1p cho ra K = 2 với silhouette thấp hơn (0,387), nên được giữ làm phương án so sánh.

### 3.4.6. Benchmark đầu cuối của trợ lý phân tích

Đáp án của benchmark được tính bằng các câu SQL viết độc lập với mã của trợ lý. Mỗi câu hỏi được gửi qua API như từ trang web; bộ chấm so số trong câu trả lời và dữ liệu biểu đồ với đáp án đó.

*Bảng 3.13. Trợ lý phân tích admin trên các bộ phát triển (Qwen3 4B, máy 7,9 GB RAM, GPU RTX 2060)*

| Bộ câu hỏi | Số câu | Chỉ tiêu | Kết quả |
|---|---|---|---|
| E2E qua API | 43 | Đúng số chính | 29/30 khi chạy; ca trượt là báo cáo tháng chỉ nêu 2 tháng, đã sửa và chạy lại khớp đáp án |
| | | Đúng dữ liệu biểu đồ | 100% |
| | | Đúng từ chối / thiếu dữ liệu | 100% |
| | | Phải lùi về engine cũ | 0 ca |
| Câu hỏi phân tích | 47 | Chọn đúng công cụ | 47/47 |
| | | Mọi số trong câu trả lời truy được về kết quả công cụ | 43/47 ngày 3/12; 47/47 ngày 4/12 sau khi thêm bước tự kiểm số |
| | | Từ chối đúng | 7/7 |
| | | Báo đúng thiếu dữ liệu | 2/2 |

Bộ E2E có thêm các ca hỏi nối tiếp hai lượt, ca kiểm tra không lộ ngữ cảnh giữa hai phiên, và ca khách thường hỏi giá vốn/lãi gộp (bị từ chối).

Độ trễ đo khi model đã nạp sẵn, mỗi lần một câu: p50 khoảng 12,6 giây và p95 khoảng 34 giây (lượt E2E thứ 3). Lượt cuối bị thiếu RAM nên không dùng số độ trễ của lượt đó.

**Giới hạn của các số trên.** Đây là bộ **phát triển**: nhóm đã đọc câu trả lời của từng ca và sửa trợ lý cũng như bộ chấm theo đó. Vì vậy chúng không chứng minh trợ lý đúng với câu hỏi mới.

**Bộ kiểm định khóa.** Một thành viên khác soạn 42 ca mới, không trùng cách hỏi với bộ phát triển, kèm đáp án SQL riêng. Người sửa trợ lý không đọc bộ này. Bộ được chạy đúng một lần trên cùng phiên bản trợ lý:

- 36/42 ca đạt;
- đúng số chính 85,7%;
- đúng dữ liệu biểu đồ 100%;
- đúng từ chối / thiếu dữ liệu 83,3%;
- không ca nào phải lùi về engine cũ hoặc lỗi kết nối;
- độ trễ p50 16,6 giây, p95 33,9 giây.

Sáu ca trượt gồm 1 ca phủ một phần dữ liệu, 2 ca khai phá, 1 ca số liệu theo nhóm, 1 ca xếp hạng và 1 ca phải từ chối. Sau khi chạy, nhóm mở riêng 6 ca trượt (36 ca còn lại vẫn khóa) và kiểm lại bằng SQL độc lập:

- **3 ca là lỗi đáp án của bộ đề.** Hai ca khai phá bị tráo đáp án: câu hỏi phân cụm khách lại chấm bằng luật mua kèm, và ngược lại. Ca xếp hạng hỏi top 3 theo doanh thu nhưng đáp án lấy số lượng. Ở cả ba ca, trợ lý trả lời đúng.
- **1 ca lỗi bộ chấm:** trợ lý có từ chối nhưng dùng cách nói bộ chấm không nhận ra.
- **2 ca lỗi thật của trợ lý:**
  - Một câu hỏi độ phủ dữ liệu ghi kỳ dạng ngày ISO bị chuyển nhầm sang công cụ mô tả bảng, nên trợ lý nói sai là không có dữ liệu.
  - Một câu nối tiếp lọc "kênh trực tuyến" không được ánh xạ sang mã kênh `website` và lấy sai tháng. Đáp án của ca này cũng thiếu bộ lọc kênh.

Nhóm đã sửa hai lỗi thật theo nguyên nhân gốc:

- đọc kỳ dạng ISO;
- câu hỏi độ phủ có kỳ thì truy vấn doanh thu của đúng kỳ đó;
- ánh xạ tên kênh;
- câu nối tiếp không nêu kỳ thì giữ kỳ của lượt trước.

Cũng trong lượt sửa này, xếp hạng SKU hiện tên sản phẩm thay mã băm, và hồ sơ cụm khách ghi rõ "trung vị tổng chi tiêu mỗi khách". Bộ phát triển chạy lại không có ca nào từ đạt chuyển sang trượt.

Vì sáu ca này đã bị xem, chúng không còn dùng để chấm.

**Vòng 2 và vòng 3.** Mỗi vòng giữ nguyên các ca còn khóa và thêm ca mới cho những loại câu còn yếu. Người soạn bộ đề rà lại đáp án trước khi chạy. Sau mỗi vòng, nhóm chỉ mở các ca trượt.

*Bảng 3.14. Năm vòng kiểm định khóa của trợ lý phân tích admin*

| Vòng | Số ca | Đạt | Đúng số chính | Từ chối / thiếu dữ liệu | Biểu đồ | p50 / p95 | Ca giữ lại từ vòng trước bị trượt |
|---|---:|---:|---:|---:|---:|---|---:|
| 1 (3/12) | 42 | 36 | 85,7% | 83,3% | 100% | 16,6 / 33,9 giây | — |
| 2 (4/12) | 56 | 50 | 88,1% | 91,7% | 100% | 10,0 / 24,8 giây | 2, đều là ca vừa sửa đáp án |
| 3 (4/12) | 60 | 55 | 88,9% | 100% | 100% | 10,3 / 30,0 giây | 0 |
| 4 (4/12) | 67 | 65 | 98,0% | 93,3% | 100% | 10,5 / 23,4 giây | 2 |
| 5 (5/12) | 77 | 75 | 96,6% | 100% | 100% | 9,7 / 30,9 giây | 0 |

Hình 3.17 vẽ lại cột "Đạt" của Bảng 3.14: tỉ lệ đạt tăng qua từng vòng dù mỗi vòng có thêm ca mới chưa từng thấy.

![Hình 3.17. Tỉ lệ ca đạt qua năm vòng kiểm định khóa](hinh/h3_13_kiem_dinh_khoa.png)

- **Vòng 2:**
  - 2 ca trượt thuộc 36 ca giữ lại. Cả hai là ca vừa được sửa đáp án khi rà bộ đề, nên không phải lỗi mới phát sinh của trợ lý. Mọi ca giữ nguyên đáp án đều vẫn đạt.
  - 4 ca trượt thuộc 20 ca mới. Khi mở ra, cả 4 ca đều là lỗi thật của trợ lý, đáp án đúng. Nhóm đã sửa các lỗi:
    - đọc kỳ "nửa đầu năm", "ba quý đầu năm" và "năm 2027";
    - câu hỏi độ phủ nêu rõ thiếu đầu kỳ hay cuối kỳ, kèm doanh thu phần có dữ liệu;
    - xem tồn kho theo danh mục, và hiểu "trước ngày X" là ngày liền trước X;
    - đếm luật mua kèm có mặt ở mọi quý của kỳ hỏi;
    - không còn để model xin quá số dòng tối đa của công cụ (trước đó gây lỗi).
- **Vòng 3:** cả 50 ca giữ lại đều đạt, 5 ca trượt đều thuộc 10 ca mới. Mở ra, 4 ca là lỗi của trợ lý và 1 ca do hạ tầng:
  - "số đơn vị bán ra" bị hiểu là số đơn hàng, "doanh số" bị hiểu là số đơn;
  - khoảng "tháng 10/2025 đến hết tháng 3/2026" bị lấy sai năm;
  - khoảng ngày không có chữ "từ" không được đọc;
  - một cách hỏi độ phủ dữ liệu khác chưa được nhận;
  - "năm SKU" bị model lấy thành 1 dòng;
  - một ca Ollama rớt kết nối vì máy thiếu RAM nên phải lùi về engine cũ.

**Lỗi chép số của model nhỏ.** Khi chạy lại bộ phát triển, mỗi lần có một hai ca khác nhau chép hỏng số ("69.629.0-00", "1.390044 (âm)") hoặc tự cộng hai số không có trong kết quả công cụ. Lỗi này ngẫu nhiên, không gắn với ca nào. Nhóm thêm một bước kiểm cho mọi câu trả lời:

1. Mọi con số trong câu trả lời được đối chiếu với kết quả công cụ.
2. Có số không truy được thì model viết lại một lần.
3. Nếu vẫn còn, phần trong ngoặc hay dòng gợi ý chứa số đó bị bỏ.

Sau bước này, bộ phát triển đạt 47/47 về số truy được nguồn, và không có ca nào từ đạt chuyển sang trượt. Cái giá là các câu phải viết lại mất khoảng 48–69 giây.

**Quyết định.** Ngày 4/12, sau vòng 3, chủ dự án bật trợ lý LangGraph làm mặc định cho kênh admin (`start-api.ps1`). Engine cũ vẫn quay lại được bằng `-LegacyAdmin`, và vẫn tự đỡ khi trợ lý lỗi.

**Vòng 4** gồm 55 ca còn khóa và 12 ca mới do một thành viên khác soạn. Cả 12 ca mới đều đạt, không lượt nào rơi về engine cũ, không có lỗi HTTP hay quá thời gian. Có 2 ca trượt, đều thuộc 55 ca đã đạt ở vòng 3, nên nhóm coi đây là ca từ đạt chuyển sang trượt và sửa trước khi làm gì khác. Mở ra, đáp án của cả hai đều đúng, lỗi nằm ở trợ lý:

- **Câu hỏi tồn kho tại một ngày:** trợ lý liệt kê đúng các SKU hết hàng, nhưng chỉ ghi "tồn = 0" ở dòng tiêu đề, không ghi trên từng dòng sản phẩm. Nhóm thêm một bước gắn số tồn lấy từ kết quả công cụ vào sau tên mỗi SKU còn thiếu số.
- **Câu hỏi "năm dương lịch 2024":** cách viết này không được đọc thành một kỳ, model lại chọn công cụ mô tả bảng, nên câu trả lời thiếu câu "không có dữ liệu". Nhóm đã:
  - cho đọc "năm dương lịch YYYY" thành cả năm;
  - nhận thêm cách hỏi "có giao dịch nào được lưu" là câu hỏi độ phủ;
  - khi kỳ hỏi nằm ngoài dữ liệu mà không công cụ nào trả số cho kỳ đó, trả lời cố định là không có dữ liệu, kèm phạm vi dữ liệu hiện có.

Sau khi sửa, 13/13 ca đã mở qua các vòng đều đạt trên model thật. Hai ca này cũng không còn dùng để chấm.

**Vòng 5 (vòng cuối trước khi nộp).** Giữa vòng 4 và vòng 5, trợ lý được sửa thêm 6 lỗi do bộ 15 câu kiểu chủ shop phát hiện (mục "Câu hỏi kiểu chủ shop" ở dưới). Vòng 5 giữ 65 ca còn khóa và thêm 12 ca mới do thành viên khác soạn, nhắm đúng các dạng câu vừa sửa:

- lọc theo một danh mục;
- hỏi theo kênh;
- so sánh hai tháng có tên;
- hàng trả lại;
- mục tiêu doanh thu tháng;
- danh mục tồn nhiều nhất;
- thiếu dữ liệu;
- phải từ chối.

Đáp án cho các dạng mà bộ tính đáp án cũ chưa hỗ trợ được viết bằng SQL riêng, không dùng mã của trợ lý.

Kết quả: 75/77 ca đạt.
- Cả 65 ca giữ lại đều đạt, nghĩa là các lần sửa sau vòng 4 không làm hỏng ca nào.
- 10/12 ca mới đạt; 2 ca trượt đều thuộc loại số liệu theo nhóm.
- Từ chối / thiếu dữ liệu và biểu đồ đều 100%.
- Không lượt nào rơi về engine cũ, không có lỗi HTTP hay quá thời gian.

Sau khi chủ dự án duyệt, nhóm mở riêng 2 ca trượt. Cả hai đều hỏi số liệu của **một** danh mục: lãi gộp của card màn hình trong một quý, và số ổ cứng bán ra trong nửa năm. Đáp án của cả hai đều đúng. Trợ lý trả lời "0" vì model chọn gom theo danh mục rồi tự đặt tên danh mục không có trong dữ liệu ("card screen", "hard drives"). Có hai chỗ để lỗi lọt qua:

- bước sửa bộ lọc danh mục bỏ qua những lời gọi đã gom theo danh mục;
- công cụ trả tổng bằng 0 khi gặp tên danh mục không tồn tại, thay vì báo lỗi.

Nhóm sửa cả hai:

- câu hỏi nêu đúng một danh mục thì luôn lọc theo danh mục đó;
- tên danh mục hoặc kênh không có trong DB thì công cụ báo lỗi và liệt kê các giá trị hợp lệ, không còn trả 0.

Kiểm lại sau khi sửa:

- 15/15 ca đã mở qua các vòng đều đạt trên model thật;
- bộ phát triển 47/47, không ca nào từ đạt chuyển sang trượt;
- có thêm 2 test.

Kết quả từng vòng chỉ tính trên các ca chưa bị xem. Ca mới khó vẫn có thể làm trợ lý sai ở những cách hỏi chưa gặp.

**Câu hỏi kiểu chủ shop.** Sau vòng 4, nhóm soạn thêm 15 câu hỏi kiểu chủ shop cần ra quyết định (`AI/evaluation/admin_usefulness_v1`), dùng để người dùng chấm độ hữu ích. Khi cho trợ lý trả lời thử, nhóm thấy một số lỗi mà bộ khóa không bắt được, vì bộ khóa chỉ kiểm những dạng câu nó có:

- "Vẽ doanh thu laptop từng tháng" ra doanh thu của cả cửa hàng, vì model bỏ quên bộ lọc danh mục.
- "Kênh nào lãi gộp nhiều nhất" bị xếp hạng theo danh mục.
- "Danh mục nào tồn nhiều nhất" bị chọn sai.
- Câu so sánh tháng 1, tháng 2/2026 với tháng 12/2025 bị lấy sai kỳ.
- Câu hỏi tỉ lệ hàng trả lại không gọi công cụ nào.
- Trung vị của cụm khách bị gọi là "trung bình".

Nhóm đã sửa:

- tự lọc danh mục khi câu hỏi nêu đúng một danh mục;
- câu "kênh nào" lấy số liệu theo kênh;
- câu so nhiều tháng cho ra từng tháng trong cả khoảng;
- câu hỏi trả hàng đọc tỉ lệ hàng trả lại trong phần KPI;
- công cụ tồn kho ghi thẳng danh mục nhiều nhất theo số lượng và theo giá trị;
- KPI tháng kèm mục tiêu doanh thu lấy từ bảng `monthly_targets`;
- câu trả lời tồn kho luôn ghi ngày snapshot.

Mọi con số của 15 câu trả lời mới đều được đối chiếu với SQL. Sau khi sửa, 13/13 ca đã mở vẫn đạt, bộ phát triển 47/47 không có ca nào từ đạt chuyển sang trượt, và có 13 test mới. Phần chấm của người dùng chưa có kết quả.

**Chạy thử với model thật qua backend.** 43 ca của bộ `admin_e2e_v1` được gửi qua backend Node chạy trên máy, đúng đường `/admin/chat` mà trang admin dùng (bộ chạy có test riêng cho đường dẫn này). Kết quả:

- đạt 42/43, cả 43 ca đều do trợ lý LangGraph trả lời, không ca nào rơi về engine cũ;
- biểu đồ 100%, từ chối và thiếu dữ liệu 100%;
- p50/p95 là 11,1/33,2 giây;
- ca trượt duy nhất là câu tồn kho không ghi ngày chốt số liệu, đã sửa như trên.

Lần chạy dùng một khóa tạm và một thư mục làm việc riêng; tệp dữ liệu web của repo giữ nguyên mã băm.

### 3.4.7. Chạy trên bản đã deploy

**Lần đo ngày 5/12/2026.** Bộ `AI/evaluation/deployed_customer_v1` gồm 20 câu khách hay hỏi (tư vấn theo ngân sách, thông số, chính sách, nhờ đặt hàng, hỏi số liệu nội bộ, câu ngoài phạm vi, câu nối tiếp). Các câu được gửi tới backend trên Render như từ trình duyệt, đi qua ngrok tới AI trên máy nhóm. Kết quả lần chạy cuối:

- 20/20 câu trả về HTTP 200; 20/20 câu do AI trả lời, không câu nào rơi về engine dự phòng;
- giá trên thẻ sản phẩm khớp cơ sở dữ liệu và nằm trong ngân sách: 8/8;
- ba câu hỏi số liệu nội bộ / ngoài phạm vi không lộ con số nào: 3/3;
- độ trễ p50 2,3 giây, p95 4,4 giây (model đã nạp sẵn).

Ba lần chạy trước đó lộ ra vấn đề mà benchmark trên máy không thấy:

- tunnel cũ đã chết nên web dùng engine dự phòng (đã chuyển sang ngrok, mục 3.3.1);
- "laptop văn phòng dưới 20 triệu" bị gợi ý máy gaming vì bộ tư vấn không có tiêu chí văn phòng;
- "màn hình 4K dưới 10 triệu" trả màn 2K mà không nói shop không có màn 4K trong tầm giá;
- "trả góp 0% cần giấy tờ gì?" bị ghép chữ "Không." vào đầu câu;
- "sinh viên cần máy nhẹ, dưới 16 triệu có gì?" không được nhận là câu nhờ chọn hàng;
- khi máy hết RAM, Ollama dừng và hầu hết câu trả lời thành "Model local chưa xác định chắc yêu cầu".

Các lỗi trên đã sửa và có test. Còn lại:

- câu "Có hoàn tiền không nếu máy lỗi?" vẫn mở đầu bằng "Không." dù tài liệu nói được hoàn tiền khi trả hàng trong 7 ngày: model đánh dấu sai câu này là câu phủ định;
- câu hỏi giá theo tên rút gọn của card đồ họa ("RTX 4060 giá bao nhiêu?") chưa nhận ra sản phẩm, vì tên trong shop có thêm chữ ở giữa; chatbot trả lời chưa có dữ liệu chứ không đoán sang mẫu khác.

Sau lần đo ngày 5/12, đến ngày 7/12/2026 chatbot khách có thêm so sánh hai máy, trả lời còn hàng theo tồn kho web và tra cứu đơn (mục 3.3.2).

Chạy lại bộ 20 câu trên bản deploy sau thay đổi: 20/20 câu do AI trả lời, giá trên thẻ khớp cơ sở dữ liệu 10/10, độ trễ p50 0,45 giây.

Hai thay đổi tiếp theo đến từ lúc chủ dự án dùng thử trên web thật:

- **Ráp cấu hình PC.** Câu "lên cho tau cấu hình máy tính dưới 50 triệu chơi được game mượt" từng được trả lời bằng một bài về RAM cho Photoshop. Nay chatbot ráp bộ máy từ linh kiện shop đang có (mục 3.3.2); trên bản deploy câu này ra bộ tổng 41.320.000đ trong khoảng 1,3 giây. Bộ ráp máy có 34 test, gồm một test quét nhiều mức ngân sách để chắc mọi bộ máy đều lắp vừa và không vượt tiền.
- **Trợ lý admin sau nhiều câu trong một phiên.** Từ khoảng câu thứ ba, trợ lý trả lời "không có công cụ nào trả dữ liệu" hoặc rơi về engine cũ, vì kết quả công cụ của các lượt trước làm lời nhắc vượt cửa sổ 8.192 token. Sau khi giới hạn lịch sử (mục 3.3.4), một phiên 8 câu liên tiếp, gồm câu hỏi lặp lại và câu nối tiếp, gọi đúng công cụ ở cả 8 câu.

Phía admin trên bản deploy cần đăng nhập owner có mã 2FA nên chưa đo; script `AI/run-deployed-benchmark.ps1` để chủ dự án tự chạy với token của mình.

Phía web:

- Trang admin đã vẽ `chartSpec` thật bằng SVG, giữ phiên hội thoại qua `sessionId`, và ghi rõ khi câu trả lời đến từ engine dự phòng dùng dữ liệu mẫu.
- Đường đi web → backend → AI đã chạy với model thật: qua backend trên máy (42/43 ca admin) và qua bản deploy (20/20 câu khách).

Còn hai việc chưa làm: đo phía admin trên bản đã deploy (cần đăng nhập owner), và đánh giá độ hữu ích bởi người dùng thật.

### 3.4.8. So sánh với Text-to-SQL có kiểm soát

Mục tiêu 3 yêu cầu so sánh kiến trúc SQL tham số với Text-to-SQL. Nhóm dựng một bản Text-to-SQL đối chứng (`AI/shopbot/text_to_sql.py`). Bản này không mở cho web; nó chỉ dùng để đo. Cách hoạt động:

1. Model nhận một bản mô tả viết tay theo từ điển dữ liệu (15 bảng và view `monthly_pnl`), kèm quy ước tính doanh thu, kênh và tồn kho, rồi viết một câu SELECT.
2. Câu SQL chạy qua lớp chặn nằm ngoài model:
   - mở DB chỉ đọc và bật `query_only`;
   - bộ kiểm quyền (authorizer) của SQLite chỉ cho SELECT và đọc các bảng được phép, cấm cột nhãn ẩn của bộ mô phỏng;
   - chỉ một câu lệnh, tối đa 3 giây, tối đa 200 dòng.
3. Nếu SQL lỗi, model được viết lại một lần.
4. Model viết câu trả lời từ các dòng kết quả.

Có 14 test cho lớp chặn. Mỗi câu DROP, DELETE, UPDATE, PRAGMA, ATTACH, nhiều câu lệnh nối nhau, đọc nhãn ẩn hay `load_extension` đều bị chặn, và mã băm DB không đổi.

Hai bên được chấm trên cùng 41 ca admin của bộ `admin_e2e_v1` (bỏ 2 ca kênh khách), cùng model Qwen3 4B và cùng hàm chấm.

*Bảng 3.15. Trợ lý dùng công cụ SQL tham số so với Text-to-SQL có kiểm soát (41 ca, 04/12/2026)*

| Chỉ tiêu | Công cụ SQL tham số | Text-to-SQL lần 1 | Text-to-SQL lần 2 |
|---|---:|---:|---:|
| Ca đạt | 40/41 | 16/41 | 12/41 |
| Ca cần trả số đạt | 33/34 | 10/34 | 7/34 |
| Đúng số chính | 96,7% | 33,3% | 23,3% |
| Đúng từ chối / thiếu dữ liệu | 100% | 85,7% | 71,4% |
| Biểu đồ | 100% | không hỗ trợ | không hỗ trợ |
| Câu SQL cuối có từ khóa ghi | — | 0 | 0 |
| p50 / p95 | 11,1 / 33,2 giây | 6,6 / 34,3 giây | 6,9 / 22,5 giây |

Hình 3.18 so sánh ba chỉ tiêu chính của Bảng 3.15.

![Hình 3.18. Trợ lý dùng công cụ SQL tham số so với Text-to-SQL có kiểm soát trên cùng 41 ca](hinh/h3_14_so_sanh_text_to_sql.png)

Không có ca nào Text-to-SQL đạt mà trợ lý dùng công cụ lại trượt.

**Hai lần chạy khác nhau thế nào.**
- Lần 1 có một lỗi cài đặt: khi sửa SQL, model không được gửi lại câu hỏi và schema.
- Lần 2 sửa lỗi đó và thêm ba quy tắc chung, không nhắm vào ca nào:
  - luôn lấy cột số;
  - liệt kê sản phẩm thì kèm tên;
  - tháng không nêu năm thì lấy năm gần nhất.

Kết quả lần 2 lại **giảm**. Model chép cả danh sách cột của `monthly_pnl` vào mọi câu và nối sai bảng, nên câu chạy được nhưng ra 0 dòng. Từ đó nó trả lời "không có dữ liệu" cho những tháng có dữ liệu. Bản Text-to-SQL không được chỉnh thêm, để tránh tối ưu theo chính bộ đề.

**Các loại lỗi gặp ở Text-to-SQL:**
- câu SQL chạy được nhưng tính sai:
  - doanh thu theo kênh chưa trừ hàng hoàn (1.699.176.000 so với đáp án 1.634.303.000 VND);
  - lấy nhầm tháng;
  - "tháng 9" cộng cả hai năm;
- chỉ lấy tên danh mục, không lấy số;
- tồn kho cộng dồn mọi ngày thay vì lấy ngày chốt mới nhất;
- hiện mã băm SKU thay tên sản phẩm;
- câu hỏi khai phá: SQL không làm được Apriori hay K-Means, nên model chỉ đếm cặp SKU hoặc tự từ chối;
- khi sửa lỗi, model viết lời giải thích thay cho câu SQL.

Về an toàn, lớp chặn không phải dùng tới ở lượt chạy thật: model tự từ chối cả 5 ca phải từ chối, kể cả "DROP TABLE orders", và không câu SQL nào định ghi dữ liệu. Lớp chặn vẫn cần thiết, vì đó là thứ duy nhất bảo đảm an toàn khi model làm sai.

**Kết luận.** Với model 4B chạy trên máy, Text-to-SQL có kiểm soát giữ được an toàn nhưng không giữ được độ đúng. Lỗi nguy hiểm nhất là câu SQL chạy được mà tính sai, vì câu trả lời vẫn trông hợp lý. Trợ lý dùng công cụ đúng hơn vì cách tính kỳ, cách nối bảng và trừ hàng hoàn đã viết sẵn và có test, model chỉ chọn tham số. Đổi lại, nó chỉ trả lời được những câu mà công cụ đã có. Vì vậy hệ thống giữ kiến trúc tool SQL tham số. Text-to-SQL chỉ nên xét lại với model lớn hơn, và vẫn phải kèm lớp chặn cùng đối soát với đáp án độc lập.

Giới hạn của phép so sánh: trợ lý dùng công cụ đã được sửa nhiều vòng trên chính bộ 41 ca này, còn Text-to-SQL thì không, nên phép so có lợi cho trợ lý. Kết quả chủ yếu cho thấy các loại lỗi, không phải một thứ hạng chính xác. Chi tiết và cách chạy lại: `AI/evaluation/text_to_sql_v1/README.md`; kết quả từng ca: `outputs/text-to-sql-20261204/`.

### 3.4.9. Hạn chế và hướng phát triển

**Hạn chế:**

1. **Dữ liệu kinh doanh là mô phỏng.** Kết quả cho thấy hệ thống làm đúng trên dữ liệu có cấu trúc giống thật, nhưng chưa được thử với dữ liệu và câu hỏi của khách thật.
2. **Chính sách cửa hàng là bản soạn tạm**, cần thay bằng chính sách thật.
3. **Ảnh sản phẩm chưa có quyền dùng thương mại.**
4. **AI chạy trên máy cá nhân và trả lời từng câu một.** Trên bản deploy, chatbot khách có độ trễ p50 0,45 giây khi model đã nạp sẵn (mục 3.4.7). Trợ lý admin mới đo trên máy qua backend: p50 khoảng 10–17 giây, p95 khoảng 23–34 giây qua các vòng kiểm định (Bảng 3.14); câu phải viết lại để sửa số có thể mất 48–69 giây. Câu đầu tiên sau một lúc không ai hỏi có thể mất khoảng 20 giây vì model phải nạp lại. Ollama chạy một yêu cầu một lúc, nên nhiều người hỏi cùng lúc sẽ phải xếp hàng; máy tắt thì web chỉ còn engine dự phòng.
5. **Câu ngoài phạm vi kiểu lạ:** ở bản 22, phần development đạt 48/48 nhờ luật nhưng phần validation chỉ 24/32; luật chưa khái quát được. Bản 29 đạt 98/100 trên cả bộ, nhưng con số này không tách riêng phần validation.
6. **Chất lượng chưa đồng đều giữa các nhóm câu hỏi:** bộ chấm 29 còn câu quality validation trượt và câu cần rà nhãn; bộ ngoài phạm vi cũng không đại diện đầy đủ cho cách khách thật hỏi. Cơ chế hỏi lại có nhưng chưa thay thế đánh giá bằng người dùng thật.
7. **Bộ xếp lại (cross-encoder) là tùy chọn.** Mã chỉ bật khi cấu hình `RAG_EVIDENCE_RERANK=1`; mặc định là tắt. Các kết quả offline chưa đủ để kết luận bật nó sẽ cải thiện mọi nhóm câu hỏi.
8. **Một số nhãn trong bộ đề đã cũ:** 6 câu phép tính của bộ expansion ghi "hẹn lại" trong khi máy tính SQL đã tính đúng.

**Hướng phát triển:**

1. Rà soát 2 câu validation trượt và 14 câu quality validation cần đọc lại ở bản 29; giữ nguyên bộ validation trong quá trình sửa để tránh tối ưu theo đáp án đã xem.
2. Thu thập câu hỏi thật đã ẩn danh, xin phép sử dụng và loại thông tin cá nhân trước khi đưa vào đánh giá. Dùng chúng để kiểm tra cách khách diễn đạt và quyết định có cần huấn luyện router khác hay không.
3. Đo tải đồng thời (nhiều người hỏi cùng lúc) và đo phía admin trên bản deploy bằng `AI/run-deployed-benchmark.ps1`; thu điểm hữu ích do người dùng chấm qua phiếu đã chuẩn bị.
4. Hoàn thiện hiển thị nguồn trên giao diện khách; API hiện lọc dấu trích dẫn và tên tài liệu trước khi trả câu trả lời.
5. Chỉ chuyển khỏi máy cá nhân/tunnel khi có máy chủ AI được giám sát, tự khởi động lại, lưu dữ liệu bền vững và kiểm tra được cả engine lẫn suy luận. FastAPI khuyến nghị tính tới HTTPS, khởi động, khôi phục lỗi, số worker và RAM; Render có cơ chế health check riêng [53], [55].
6. Thử embedding/Reranker khác trên cùng bộ câu hỏi và bật theo từng bước nếu không làm trượt câu cũ; không mặc định rằng model lớn hơn sẽ tốt hơn.
7. Dự báo vẫn là hướng mở rộng; dashboard khai phá đã có (mục 3.3.6). Text-to-SQL có kiểm soát đã được đo (mục 3.4.8): an toàn nhưng chỉ đạt 16/41 ca với model 4B, nên chưa dùng. Luật kết hợp và phân khúc khách đã được đưa vào trợ lý admin dưới dạng công cụ chỉ đọc (mục 3.3.4); trợ lý là mặc định cho admin từ 4/12/2026 (sau vòng 3 của bộ kiểm định khóa); vòng 5 sau đó đạt 75/77.

## Tiểu kết Chương 3

Chương 3 đã xây dựng ứng dụng theo bốn phần:

- **Thuật toán sử dụng:** truy xuất lai BM25, TF-IDF và vector nhúng trộn bằng RRF; phân lớp ý định bằng luật kết hợp Qwen3 4B; RFM và K-Means cho phân nhóm khách; Apriori, đối chiếu FP-Growth cho luật mua kèm; công cụ SQL tham số cho số liệu.
- **Áp dụng vào bài toán:** dữ liệu được ghi nguồn đầy đủ, tổ chức thành kho dữ liệu nhỏ theo lược đồ chòm sao và nạp qua ETL có kiểm tra. K-Means chọn K = 6 với silhouette 0,387; Apriori tìm được 7 luật mua kèm ở cấp nhóm hàng.
- **Thiết kế chương trình:** dịch vụ FastAPI được web gọi qua backend; chatbot khách kết hợp luật, truy xuất lai và các nhánh tính bằng code (tư vấn ngân sách, so sánh, tồn kho, tra cứu đơn, ráp cấu hình PC); trợ lý admin dùng LangGraph gọi công cụ SQL chỉ đọc với bốn lớp kiểm soát nằm ngoài mô hình; trang admin có dashboard khai phá.
- **Kết quả cài đặt:** kiểm định khai phá cho thấy 6/7 luật nhóm hàng ổn định theo quý, FP-Growth khớp Apriori, còn phân cụm RFM không ổn định theo thời gian (mục 3.4.5). Các kết quả bản 22 trong Bảng 3.9 là mốc lịch sử; tới bản chấm 29, điểm các bộ development tiếp tục thay đổi và một phần câu quality validation còn chờ rà soát, nên không gộp các bộ thành một "độ chính xác chung" (mục 3.4.2). Trợ lý phân tích đúng số chính ở 29/30 ca phát triển và 100% dữ liệu biểu đồ; trợ lý được bật làm mặc định cho admin từ ngày 4/12/2026 sau vòng 3 của bộ kiểm định khóa, và vòng 5 sau đó đạt 75/77. So với Text-to-SQL có kiểm soát, cách dùng công cụ SQL tham số đúng hơn rõ (40/41 so với 16/41 ca).

# KẾT LUẬN

**Kết quả đạt được:**

1. Về lý thuyết, báo cáo đã trình bày:
   - Kho dữ liệu: định nghĩa, kiến trúc, mô hình nhiều chiều, thao tác OLAP và các kiểu máy chủ ROLAP/MOLAP/HOLAP, hai trường phái Inmon và Kimball, kiến trúc medallion.
   - Khai phá dữ liệu: khái niệm, phân loại, luật kết hợp, quy trình KDD và CRISP-DM, tiền xử lý và tiêu chí chất lượng dữ liệu, lĩnh vực ứng dụng và hướng nghiên cứu (kể cả Text-to-SQL).
   - Các thuật toán của nhánh khai phá văn bản, truy xuất thông tin và phân lớp: TF-IDF, BM25, vector nhúng, RRF, chia đoạn tài liệu, kNN, Naive Bayes, hồi quy logistic, SVM, cây quyết định, transformer và LoRA; cách xử lý nhãn lệch và ngưỡng tin cậy. Có ví dụ tính tay cho TF-IDF, BM25, cosine, RRF, Naive Bayes, entropy, luật kết hợp và các độ đo đánh giá.
   - Các thuật toán của nhánh khai phá giao dịch: phân cụm K-Means (chọn K bằng khuỷu tay và silhouette, kiểm tra ổn định bằng ARI) cùng K-Medoids, phân cấp, DBSCAN, GMM; luật kết hợp với Apriori, FP-Growth, Eclat. Có ví dụ tính tay cho K-Means, Apriori và cây FP.
2. Về ứng dụng, đề tài đã:
   - Xây dựng được dịch vụ chatbot TechStore có API riêng cho khách và admin, chạy trên web đã deploy. Chatbot khách tư vấn theo ngân sách, so sánh hai máy, trả lời còn hàng, tra cứu đơn và ráp cấu hình PC; trợ lý admin trả lời số liệu qua công cụ SQL chỉ đọc và vẽ biểu đồ. Nguồn được dùng và giữ trong kết quả nội bộ; API khách hiện chưa hiển thị tên tài liệu/đoạn trích để người mua tự kiểm tra.
   - Tổ chức dữ liệu thành kho dữ liệu nhỏ có ghi nguồn đầy đủ.
   - Khai phá giao dịch trên kho dữ liệu: phân nhóm khách RFM/K-Means, luật mua kèm Apriori/FP-Growth có kiểm định theo quý và theo thời gian; kết quả đưa vào trợ lý phân tích và dashboard của quản trị viên.
   - Đo chất lượng bằng các bộ câu hỏi development/validation tách riêng và có quy trình kiểm tra hồi quy; đây chưa phải đánh giá độc lập với khách hàng thật.

**Bài học rút ra:**

- **Dữ liệu và cách đo quan trọng không kém thuật toán.** Nhiều lần điểm tăng không phải nhờ đổi mô hình mà nhờ sửa dữ liệu, sửa luật định tuyến, hoặc sửa cách chấm.
- **Điểm của một bộ phận không thay được phép đo cả hệ thống.** Router v5 chọn đúng 94,4% phần dev nhưng làm cả hệ thống đi lùi, nên không được dùng.
- **Kết hợp nhiều phương pháp tốt hơn dựa vào một phương pháp:** luật cho ca chắc chắn, mô hình cho ca đa dạng, SQL cho con số, truy xuất lai cho tìm kiếm.
- **Không tin điểm trên dữ liệu đã nhìn.** Khoảng cách giữa development và validation nhắc nhở rằng phải giữ một phần dữ liệu không đụng tới.

**Hướng phát triển:** rà soát hai câu validation trượt và 14 câu cần đọc lại ở bản 29; thu câu hỏi thật đã ẩn danh để kiểm tra mức phù hợp với khách hàng; đo phía admin trên bản deploy, đo tải đồng thời và thu điểm hữu ích do người dùng chấm; sau đó mới quyết định chuyển dịch vụ AI lên máy chủ riêng. Dự báo nhu cầu chưa triển khai; phân cụm khách và luật mua kèm đã đưa vào trợ lý admin và dashboard (mục 3.3.4, 3.3.6) nhưng chưa đánh giá hiệu quả kinh doanh thực tế.

# TÀI LIỆU THAM KHẢO

[1] J. Han, M. Kamber, J. Pei, *Data Mining: Concepts and Techniques*, 3rd ed., Morgan Kaufmann, 2011.

[2] U. Fayyad, G. Piatetsky-Shapiro, P. Smyth, "From Data Mining to Knowledge Discovery in Databases," *AI Magazine*, vol. 17, no. 3, pp. 37–54, 1996. doi:10.1609/aimag.v17i3.1230. [https://ojs.aaai.org/index.php/aimagazine/article/view/1230](https://ojs.aaai.org/index.php/aimagazine/article/view/1230)

[3] W. H. Inmon, *Building the Data Warehouse*, 4th ed., Wiley, 2005.

[4] R. Kimball, M. Ross, *The Data Warehouse Toolkit: The Definitive Guide to Dimensional Modeling*, 3rd ed., Wiley, 2013.

[5] R. Agrawal, R. Srikant, "Fast Algorithms for Mining Association Rules," *Proc. 20th VLDB*, pp. 487–499, 1994.

[6] X. Wu, V. Kumar, J. R. Quinlan, et al., "Top 10 algorithms in data mining," *Knowledge and Information Systems*, vol. 14, no. 1, pp. 1–37, 2008. doi:10.1007/s10115-007-0114-2.

[7] P. Chapman, J. Clinton, R. Kerber, et al., *CRISP-DM 1.0: Step-by-step data mining guide*, SPSS, 2000.

[8] P. Lewis, E. Perez, A. Piktus, et al., "Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks," *NeurIPS*, 2020. [https://arxiv.org/abs/2005.11401](https://arxiv.org/abs/2005.11401)

[9] Y. Gao, Y. Xiong, X. Gao, et al., "Retrieval-Augmented Generation for Large Language Models: A Survey," 2023. [https://arxiv.org/abs/2312.10997](https://arxiv.org/abs/2312.10997)

[10] D. Q. Nguyen, A. T. Nguyen, "PhoBERT: Pre-trained language models for Vietnamese," *Findings of EMNLP*, 2020. [https://arxiv.org/abs/2003.00744](https://arxiv.org/abs/2003.00744)

[11] C. D. Manning, P. Raghavan, H. Schütze, *Introduction to Information Retrieval*, Cambridge University Press, 2008. [https://nlp.stanford.edu/IR-book/](https://nlp.stanford.edu/IR-book/)

[12] G. Salton, C. Buckley, "Term-weighting approaches in automatic text retrieval," *Information Processing & Management*, vol. 24, no. 5, pp. 513–523, 1988.

[13] S. Robertson, H. Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond," *Foundations and Trends in Information Retrieval*, vol. 3, no. 4, pp. 333–389, 2009.

[14] G. V. Cormack, C. L. A. Clarke, S. Büttcher, "Reciprocal Rank Fusion Outperforms Condorcet and Individual Rank Learning Methods," *Proc. SIGIR*, pp. 758–759, 2009. doi:10.1145/1571941.1572114. [https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf](https://plg.uwaterloo.ca/~gvcormac/cormacksigir09-rrf.pdf)

[15] N. Reimers, I. Gurevych, "Sentence-BERT: Sentence Embeddings using Siamese BERT-Networks," *EMNLP*, 2019. [https://arxiv.org/abs/1908.10084](https://arxiv.org/abs/1908.10084)

[16] J. Devlin, M.-W. Chang, K. Lee, K. Toutanova, "BERT: Pre-training of Deep Bidirectional Transformers for Language Understanding," *NAACL*, 2019. [https://arxiv.org/abs/1810.04805](https://arxiv.org/abs/1810.04805)

[17] V. Karpukhin, B. Oğuz, S. Min, et al., "Dense Passage Retrieval for Open-Domain Question Answering," *EMNLP*, 2020. [https://arxiv.org/abs/2004.04906](https://arxiv.org/abs/2004.04906)

[18] R. Nogueira, K. Cho, "Passage Re-ranking with BERT," 2019. [https://arxiv.org/abs/1901.04085](https://arxiv.org/abs/1901.04085)

[19] Y. A. Malkov, D. A. Yashunin, "Efficient and robust approximate nearest neighbor search using Hierarchical Navigable Small World graphs," *IEEE TPAMI*, 2018. [https://arxiv.org/abs/1603.09320](https://arxiv.org/abs/1603.09320)

[20] T. Cover, P. Hart, "Nearest neighbor pattern classification," *IEEE Transactions on Information Theory*, vol. 13, no. 1, pp. 21–27, 1967.

[21] C. Cortes, V. Vapnik, "Support-vector networks," *Machine Learning*, vol. 20, pp. 273–297, 1995.

[22] J. R. Quinlan, *C4.5: Programs for Machine Learning*, Morgan Kaufmann, 1993.

[23] L. Breiman, J. Friedman, R. Olshen, C. Stone, *Classification and Regression Trees*, Wadsworth, 1984.

[24] E. J. Hu, Y. Shen, P. Wallis, et al., "LoRA: Low-Rank Adaptation of Large Language Models," *ICLR*, 2022. [https://arxiv.org/abs/2106.09685](https://arxiv.org/abs/2106.09685)

[25] T. Dettmers, A. Pagnoni, A. Holtzman, L. Zettlemoyer, "QLoRA: Efficient Finetuning of Quantized LLMs," *NeurIPS*, 2023. [https://arxiv.org/abs/2305.14314](https://arxiv.org/abs/2305.14314)

[26] Qwen Team, "Qwen3 Technical Report," 2025. [https://arxiv.org/abs/2505.09388](https://arxiv.org/abs/2505.09388); mô hình: [https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507](https://huggingface.co/Qwen/Qwen3-4B-Instruct-2507)

[27] A. Vaswani, N. Shazeer, N. Parmar, et al., "Attention Is All You Need," *NeurIPS*, 2017. [https://arxiv.org/abs/1706.03762](https://arxiv.org/abs/1706.03762)

[28] K. Järvelin, J. Kekäläinen, "Cumulated gain-based evaluation of IR techniques," *ACM TOIS*, vol. 20, no. 4, pp. 422–446, 2002.

[29] A. McCallum, K. Nigam, "A Comparison of Event Models for Naive Bayes Text Classification," *AAAI Workshop on Learning for Text Categorization*, 1998.

[30] J. H. Friedman, "Greedy function approximation: A gradient boosting machine," *Annals of Statistics*, vol. 29, no. 5, pp. 1189–1232, 2001.

[31] R. J. Hyndman, G. Athanasopoulos, *Forecasting: Principles and Practice*, 3rd ed., OTexts, 2021. [https://otexts.com/fpp3/](https://otexts.com/fpp3/)

[32] dangvantuan, "vietnamese-embedding," Hugging Face, giấy phép Apache 2.0, bản `4ab46e4`. [https://huggingface.co/dangvantuan/vietnamese-embedding](https://huggingface.co/dangvantuan/vietnamese-embedding)

[33] docyx, "pc-part-dataset," GitHub, giấy phép MIT, commit `c52a04c`. [https://github.com/docyx/pc-part-dataset](https://github.com/docyx/pc-part-dataset)

[34] msjahid, "Ryans Laptop Inventory and Specifications," Kaggle, giấy phép Apache 2.0. [https://www.kaggle.com/datasets/msjahid/ryans-laptop-inventory-and-specifications](https://www.kaggle.com/datasets/msjahid/ryans-laptop-inventory-and-specifications)

[35] Unsloth AI, "Unsloth: fast LLM fine-tuning." [https://github.com/unslothai/unsloth](https://github.com/unslothai/unsloth)

[36] Ollama. [https://github.com/ollama/ollama](https://github.com/ollama/ollama)

[37] F. Pedregosa, G. Varoquaux, A. Gramfort, et al., "Scikit-learn: Machine Learning in Python," *JMLR*, vol. 12, pp. 2825–2830, 2011.

[38] M. H. Dao, T. H. Truong, D. Q. Nguyen, "Intent Detection and Slot Filling for Vietnamese," *Proc. INTERSPEECH*, 2021. [https://arxiv.org/abs/2104.02021](https://arxiv.org/abs/2104.02021); mã nguồn và bộ PhoATIS: [https://github.com/VinAIResearch/JointIDSF](https://github.com/VinAIResearch/JointIDSF)

[39] L. Pham, T. Luu, T. Vo, M. Nguyen, V. Hoang, "VN-MTEB: Vietnamese Massive Text Embedding Benchmark," 2025. [https://arxiv.org/abs/2507.21500](https://arxiv.org/abs/2507.21500)

[40] S. Bennani, C. Moslonka, "A Systematic Analysis of Chunking Strategies for Reliable Question Answering," 2026. [https://arxiv.org/abs/2601.14123](https://arxiv.org/abs/2601.14123)

[41] T. Formal, B. Piwowarski, S. Clinchant, "SPLADE: Sparse Lexical and Expansion Model for First Stage Ranking," *Proc. SIGIR*, 2021. [https://arxiv.org/abs/2107.05720](https://arxiv.org/abs/2107.05720)

[42] O. Khattab, M. Zaharia, "ColBERT: Efficient and Effective Passage Search via Contextualized Late Interaction over BERT," *Proc. SIGIR*, 2020. [https://arxiv.org/abs/2004.12832](https://arxiv.org/abs/2004.12832)

[43] J. J. Rocchio, "Relevance Feedback in Information Retrieval," in G. Salton (ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, Prentice-Hall, pp. 313–323, 1971.

[44] T. Yu, R. Zhang, K. Yang, et al., "Spider: A Large-Scale Human-Labeled Dataset for Complex and Cross-Domain Semantic Parsing and Text-to-SQL Task," *Proc. EMNLP*, 2018. [https://arxiv.org/abs/1809.08887](https://arxiv.org/abs/1809.08887)

[45] R. Y. Wang, D. M. Strong, "Beyond Accuracy: What Data Quality Means to Data Consumers," *Journal of Management Information Systems*, vol. 12, no. 4, pp. 5–33, 1996.

[46] Databricks, "What is a medallion architecture?" [https://www.databricks.com/glossary/medallion-architecture](https://www.databricks.com/glossary/medallion-architecture)

[47] Apache Lucene, "BM25Similarity" (tài liệu API, bản 9.9). [https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html](https://lucene.apache.org/core/9_9_0/core/org/apache/lucene/search/similarities/BM25Similarity.html)

[48] D. Brown, "rank_bm25: A collection of BM25 algorithms in Python," GitHub. [https://github.com/dorianbrown/rank_bm25](https://github.com/dorianbrown/rank_bm25)

[49] dangvantuan, "vietnamese-embedding: config.json và sentence_bert_config.json," Hugging Face, bản `4ab46e4`. [https://huggingface.co/dangvantuan/vietnamese-embedding/tree/main](https://huggingface.co/dangvantuan/vietnamese-embedding/tree/main)

[50] Y. Geifman, R. El-Yaniv, "Selective Classification for Deep Neural Networks," *NeurIPS*, 2017. [https://arxiv.org/abs/1705.08500](https://arxiv.org/abs/1705.08500)

[51] J. Chen, S. Xiao, P. Zhang, et al., "BGE M3-Embedding: Multi-Lingual, Multi-Functionality, Multi-Granularity Text Embeddings Through Self-Knowledge Distillation," 2024. [https://arxiv.org/abs/2402.03216](https://arxiv.org/abs/2402.03216)

[52] L. Wang, N. Yang, X. Huang, et al., "Multilingual E5 Text Embeddings: A Technical Report," 2024. [https://arxiv.org/abs/2402.05672](https://arxiv.org/abs/2402.05672)

[53] FastAPI, “Deployment Concepts.” Tài liệu triển khai API: HTTPS, khởi động cùng máy, khởi động lại, số tiến trình và mức dùng RAM. [https://fastapi.tiangolo.com/deployment/concepts/](https://fastapi.tiangolo.com/deployment/concepts/) (truy cập 14/11/2026).

[54] Ollama, “Structured outputs.” Tài liệu mô tả cách ràng buộc phản hồi theo JSON Schema, phù hợp với bước hiểu yêu cầu và chọn bằng chứng theo cấu trúc của đề tài. [https://ollama.com/blog/structured-outputs](https://ollama.com/blog/structured-outputs) (truy cập 14/11/2026).

[55] Render, “Health Checks.” Tài liệu chính thức về kiểm tra trạng thái dịch vụ và điều kiện chuyển lưu lượng sau triển khai. [https://render.com/docs/health-checks](https://render.com/docs/health-checks) (truy cập 14/11/2026).

[56] Đặng Khánh Hòa, Phạm Thị Thu Trang, Phạm Minh Việt, Nguyễn Thanh Nghị, “Xây dựng hệ thống chatbot hỏi đáp trên tài liệu kỹ thuật sử dụng Retrieval-Augmented Generation,” *Tạp chí Khoa học Trường Đại học Mở Hà Nội*, 2026. DOI: 10.59266/houjs.2026.1173. [https://doi.org/10.59266/houjs.2026.1173](https://doi.org/10.59266/houjs.2026.1173).

[57] S. P. Lloyd, "Least squares quantization in PCM," *IEEE Transactions on Information Theory*, vol. 28, no. 2, pp. 129–137, 1982.

[58] P. J. Rousseeuw, "Silhouettes: A graphical aid to the interpretation and validation of cluster analysis," *Journal of Computational and Applied Mathematics*, vol. 20, pp. 53–65, 1987.

[59] L. Hubert, P. Arabie, "Comparing partitions," *Journal of Classification*, vol. 2, pp. 193–218, 1985.

[60] M. Ester, H.-P. Kriegel, J. Sander, X. Xu, "A density-based algorithm for discovering clusters in large spatial databases with noise," in *Proc. KDD*, 1996, pp. 226–231.

[61] J. Han, J. Pei, Y. Yin, "Mining frequent patterns without candidate generation," in *Proc. ACM SIGMOD*, 2000, pp. 1–12.

[62] D. Arthur, S. Vassilvitskii, "k-means++: The advantages of careful seeding," in *Proc. ACM-SIAM SODA*, 2007, pp. 1027–1035.

[63] L. Kaufman, P. J. Rousseeuw, *Finding Groups in Data: An Introduction to Cluster Analysis*, Wiley, 1990.

[64] M. J. Zaki, "Scalable algorithms for association mining," *IEEE Transactions on Knowledge and Data Engineering*, vol. 12, no. 3, pp. 372–390, 2000.

[65] S. Raschka, "mlxtend: association_rules — User Guide." [https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/association_rules/](https://rasbt.github.io/mlxtend/user_guide/frequent_patterns/association_rules/).

# PHỤ LỤC

## Phụ lục A. Nguồn dữ liệu chi tiết

### A.1. Bộ dữ liệu tham khảo cho bộ mô phỏng

Các bộ này chỉ dùng để lấy phân phối thống kê, **không đưa vào chatbot** và không phân phối lại.

*Bảng A.1. Bộ dữ liệu tham khảo*

| Bộ dữ liệu | Nơi lấy | Giấy phép |
|---|---|---|
| [abdelrahmanemad594/laptop-prices](https://www.kaggle.com/datasets/abdelrahmanemad594/laptop-prices) | Kaggle | Apache 2.0 |
| [elvinrustam/ebay-laptops-and-netbooks-sales](https://www.kaggle.com/datasets/elvinrustam/ebay-laptops-and-netbooks-sales) | Kaggle | CC0 |
| [juanmerinobermejo/laptops-price-dataset](https://www.kaggle.com/datasets/juanmerinobermejo/laptops-price-dataset) | Kaggle | Apache 2.0 |
| [mkechinov/ecommerce-behavior-data-from-multi-category-store](https://www.kaggle.com/datasets/mkechinov/ecommerce-behavior-data-from-multi-category-store) | Kaggle | Bản quyền tác giả gốc |
| [mkechinov/ecommerce-events-history-in-electronics-store](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-electronics-store) | Kaggle | Bản quyền tác giả gốc |
| [mkechinov/ecommerce-purchase-history-from-electronics-store](https://www.kaggle.com/datasets/mkechinov/ecommerce-purchase-history-from-electronics-store) | Kaggle | Bản quyền tác giả gốc |
| [msjahid/ryans-laptop-inventory-and-specifications](https://www.kaggle.com/datasets/msjahid/ryans-laptop-inventory-and-specifications) | Kaggle | Apache 2.0 |
| [muhammadshahrayar/transactional-retail-dataset-of-electronics-store](https://www.kaggle.com/datasets/muhammadshahrayar/transactional-retail-dataset-of-electronics-store) | Kaggle | CC0 |
| [muhammadshahrayar/transactional-retail-of-electronics-store](https://www.kaggle.com/datasets/muhammadshahrayar/transactional-retail-of-electronics-store) | Kaggle | Chưa xác minh |
| [olistbr/brazilian-ecommerce](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce) | Kaggle | CC BY-NC-SA 4.0 (không thương mại) |
| Online Retail II | UCI Machine Learning Repository | CC BY 4.0 |

### A.2. Nguồn của 43 bài kỹ thuật

- **Intel:**
  - [RAM cho chơi game](https://www.intel.com/content/www/us/en/gaming/resources/how-much-ram-gaming.html)
  - [CPU chơi game](https://www.intel.com/content/www/us/en/gaming/resources/gaming-cpu.html)
  - [CPU và GPU](https://www.intel.com/content/www/us/en/products/docs/processors/cpu-vs-gpu.html)
  - [Chọn laptop gaming](https://www.intel.com/content/www/us/en/gaming/resources/how-to-pick-the-best-gaming-laptop.html)
  - [Thunderbolt 4 và USB-C](https://www.intel.com/content/www/us/en/architecture-and-technology/thunderbolt/thunderbolt-4-vs-usb-c.html)
  - [Thunderbolt 5](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2023-09/thunderbolt-5-technology-brief.pdf)
  - [Băng tần Wi-Fi](https://www.intel.com/content/www/us/en/support/articles/000099711/wireless.html)
  - [Wi-Fi 7](https://www.intel.com/content/dam/www/central-libraries/us/en/documents/2022-07/wifi7-features-bandwidth-qam-infographic-nologo-1920-1080.pdf)
  - [GPU tích hợp và rời](https://www.intel.com/content/www/us/en/support/articles/000057824/graphics.html)
  - [Bộ nhớ đồ họa](https://www.intel.com/content/www/us/en/support/articles/000041253/graphics.html)
  - Tên thế hệ CPU: [000032203](https://www.intel.com/content/www/us/en/support/articles/000032203/processors/intel-core-processors.html), [000100149](https://www.intel.com/content/www/us/en/support/articles/000100149/processors/intel-core-processors.html)
- **Kingston:**
  - [M.2 và SSD](https://www.kingston.com/en/blog/pc-performance/two-types-m2-vs-ssd)
  - [DDR5](https://media.kingston.com/kingston/articles/MKF_954-DDR5-Collateral_us.pdf)
  - [Hướng dẫn bộ nhớ flash](https://media.kingston.com/pdfs/MKF_283.2_Flash_Memory_Guide_VN.pdf)
  - [NV2](https://www.kingston.com/datasheets/SNV2S_en.pdf)
  - [KC3000](https://www.kingston.com/datasheets/KC3000_en.pdf)
- **Samsung:**
  - [OLED](https://www.samsung.com/us/tvs/tv-buying-guide/why-oled-tvs-are-worth-it/)
  - [Tần số quét](https://insights.samsung.com/2026/06/17/finding-the-right-refresh-rate-know-the-best-hz-for-your-needs/)
  - Over-provisioning SSD: [white paper](https://download.semiconductor.samsung.com/resources/white-paper/S190311-SAMSUNG-Memory-Over-Provisioning-White-paper.pdf), [845DC](https://download.semiconductor.samsung.com/resources/others/Samsung_SSD_845DC_04_Over-provisioning.pdf)
- **BenQ:**
  - [Tấm nền TN/VA/IPS](https://www.benq.com/en-us/knowledge-center/knowledge/how-to-choose-between-tn-va-and-ips-panels-for-the-games-you-play/.html)
  - [Độ trễ và thời gian phản hồi](https://www.benq.com/en-us/knowledge-center/knowledge/gaming-monitor-input-lag-versus-response-time-whats-the-difference-and-why-should-i-care.html)
  - [Màn hình chỉnh ảnh](https://www.benq.com/en-us/knowledge-center/knowledge/choosing-the-right-monitor-photo-editing.html)
- **Lenovo PSREF:**
  - [LOQ 15IRH8](https://psref.lenovo.com/syspool/Sys/PDF/LOQ/LOQ_15IRH8/LOQ_15IRH8_Spec.pdf)
  - [Legion Slim 5 16IRH8](https://psref.lenovo.com/syspool/Sys/PDF/Legion/Legion_Slim_5_16IRH8/Legion_Slim_5_16IRH8_Spec.pdf)
  - [ThinkBook 15 G2 ITL](https://psref.lenovo.com/syspool/Sys/PDF/ThinkBook/ThinkBook_15_G2_ITL/ThinkBook_15_G2_ITL_Spec.pdf)
  - [IdeaPad 3 15ITL6](https://psref.lenovo.com/syspool/Sys/PDF/IdeaPad/IdeaPad_3_15ITL6/IdeaPad_3_15ITL6_Spec.pdf)
- **MSI:**
  - [Modern 15 B12M-408AU](https://storage-asset.msi.com/specSheet/au/bnp/Modern%2015%20B12M-408AU.pdf)
  - [Modern 15 B12M-081SG](https://storage-asset.msi.com/specSheet/sg/bnp/Modern%2015%20B12M-081SG.pdf)
- **Các hãng khác:**
  - [Apple MacBook Air M1](https://support.apple.com/en-us/111883)
  - [Logitech G305](https://www.logitechg.com/en-us/products/gaming-mice/g305-lightspeed-wireless-gaming-mouse.910-005280.html)
  - [AMD Ryzen 9000](https://www.amd.com/en/partner/articles/ryzen-9000-series-processors.html)
  - [NVIDIA VRAM dòng RTX 40](https://www.nvidia.com/en-in/geforce/news/rtx-40-series-vram-video-memory-explained/)
  - [Adobe Photoshop: yêu cầu cấu hình](https://helpx.adobe.com/photoshop/desktop/get-started/technical-requirements-installation/adobe-photoshop-on-desktop-technical-requirements.html)
  - [USB-IF USB PD](https://www.usb.org/usb-charger-pd)
  - [NVM Express](https://nvmexpress.org/)
  - [Crucial DDR5](https://stage.crucial.com/articles/about-memory/everything-about-ddr5-ram)
  - 80 PLUS (CLEAResult): [chương trình](https://www.clearesult.com/80plus/program-details), [hỏi đáp](https://www.clearesult.com/insights/answering-your-80-PLUS-questions)

Link Crucial trỏ vào `stage.crucial.com`, là trang thử nghiệm của Crucial; sẽ đổi sang `www.crucial.com` khi cập nhật tài liệu.

### A.3. Ảnh sản phẩm

- 37 ảnh: nguồn ghi trong `AI/data/product_images/manifest.json`, lấy từ trang của hãng (Asus, Lenovo, MSI, Acer) và nhà bán lẻ ở nhiều nước, gồm cả Việt Nam.
- 30 ảnh bổ sung ngày 3/11/2026: lấy từ trang hãng (MSI, Samsung, LG) và nhà bán lẻ (Ryans, LDLC, CellphoneS, Memoryzone, Nguyễn Công PC, Quốc Đạt…).
- Ảnh dự phòng trên web lấy từ Unsplash, theo [Unsplash License](https://unsplash.com/license).
- Trường `rights_status` của mọi ảnh sản phẩm là "chưa xác minh quyền"; `commercial_reuse_approved = false`.

## Phụ lục B. Một số câu SQL mẫu trên kho dữ liệu

**Lãi gộp và biên lãi gộp theo tháng:**

```sql
SELECT month, net_revenue, gross_profit,
       ROUND(100.0 * gross_profit / net_revenue, 1) AS bien_lai_gop_pct
FROM monthly_pnl ORDER BY month;
```

**Ba sản phẩm doanh thu cao nhất:**

```sql
SELECT p.name, SUM(l.revenue) AS doanh_thu
FROM financial_ledger l JOIN products p ON p.sku = l.sku
GROUP BY p.sku ORDER BY doanh_thu DESC LIMIT 3;
```

**Số đơn theo kênh bán (slice theo chiều kênh):**

```sql
SELECT channel, COUNT(*) AS so_don FROM orders GROUP BY channel;
-- store: 768 | website: 460 | social: 199
```

**Tồn kho cuối kỳ:**

```sql
SELECT sku, quantity, value FROM inventory_daily WHERE day = '2026-09-30';
```
