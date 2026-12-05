# Báo cáo môn Kho dữ liệu và Khai phá dữ liệu — cập nhật nội dung đến 25/11/2026

Đề tài sau rà soát: **Trợ lý hỏi đáp và phân tích dữ liệu bán hàng TechStore với SQL có kiểm soát và khai phá giao dịch.**

| File | Nội dung |
|---|---|
| `BaoCao.md` | Bản gốc của báo cáo (Markdown), đọc được ngay trên GitHub; công thức viết bằng LaTeX trong khối `math` |
| `BaoCao.docx` | Bản Word: có trang bìa, mục lục tự động, đánh số trang; công thức là Equation của Word |
| `BaoCao.pdf` | Bản PDF cũ; chưa được tái xuất từ bản Word cập nhật ngày 14/11/2026 |
| `hinh/` | 19 sơ đồ và biểu đồ dùng trong báo cáo |
| `cong_cu/ve_hinh.py` | Script vẽ lại các hình (matplotlib) |
| `cong_cu/md_sang_docx.py` | Script dựng lại file Word từ `BaoCao.md` (python-docx) |
| `cong_cu/moc_tfidf_logistic.py` | Script tính lại Bảng 2.12, 2.13 và 3.11 (mốc TF-IDF + hồi quy logistic) từ kết quả Kaggle bản 22 |

Trang bìa để trống thông tin giảng viên, sinh viên và lớp theo yêu cầu; người nộp tự điền trước khi nộp. Mục lục trong BaoCao.docx đã được cập nhật ngày 14/11/2026; nếu sửa nội dung hoặc tiêu đề, mở Word và nhấn F9 để cập nhật lại.

Dựng lại từ thư mục `AI` (cần `matplotlib`, `python-docx`, `Pillow`, `lxml`, `latex2mathml` trong môi trường ảo của dự án, và Microsoft Word vì công thức được chuyển bằng file `MML2OMML.XSL` của Office):

```powershell
.\.venv\Scripts\python.exe ..\Bao_Cao\cong_cu\ve_hinh.py
.\.venv\Scripts\python.exe ..\Bao_Cao\cong_cu\md_sang_docx.py
.\.venv\Scripts\python.exe ..\Bao_Cao\cong_cu\moc_tfidf_logistic.py <thư mục kết quả Kaggle bản 22>
```

Nguồn dữ liệu, ảnh và mô hình ghi ở mục 3.2 và Phụ lục A của báo cáo. Dữ liệu kinh doanh trong đề tài là dữ liệu mô phỏng.


## Rà soát ngày 25 tháng 11 năm 2026

`BaoCao.md` và `BaoCao_20261125.docx` bổ sung mục tiêu theo 5 nhận xét, các mục 2.10–2.12, thực nghiệm 3.12 và Phụ lục C. Bản `BaoCao.docx`/PDF cũ được giữ nguyên để đối chiếu, không phải bản nộp mới.

Nguyên mẫu khai phá chỉ chạy offline: 787 khách đủ điều kiện, K=6 trong dải thử2–6 (silhouette0,387), 7 luật nhóm hàng và0 luậtSKU đạt ngưỡng. Chưa có FP-Growth, dashboard hoặc công cụ chatbot gọi kết quả khai phá; chưa benchmark admin đầu cuối. Kết quả/lệnh/đối soát ở `../outputs/teacher-review-20261125/`. Không ghép 45 unit test và4 đối soát SQL thành độ chính xác chatbot.

## Cập nhật ngày 3 tháng 12 năm 2026

`BaoCao.md` thêm mục 3.13: trợ lý phân tích admin bằng LangGraph, kiểm định khai phá theo quý/nửa năm, FP-Growth đối chiếu, phân cụm sản phẩm, nhập CSV vào staging và benchmark đầu cuối. Đoạn ghi chú ngày 25/11 ở trên ("chưa có FP-Growth… chưa benchmark admin đầu cuối") là trạng thái cũ. Số benchmark trong 3.13 là của bộ phát triển; bộ kiểm định khóa chưa chạy. `BaoCao.docx` chưa được dựng lại từ bản Markdown này. Kết quả gốc ở `../outputs/mining-validation-20261203/` và `../outputs/admin-e2e-20261203/`.
