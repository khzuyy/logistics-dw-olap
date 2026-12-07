# Đồ án Kho Dữ Liệu & OLAP (IS217) — Logistics Data Warehouse

Dự án xây dựng hoàn chỉnh 03 phần: **Kho dữ liệu & ETL/SSIS (Phần 1)**, **Khối đa chiều SSAS Multidimensional, MDX & Report trên Excel/Power BI (Phần 2)**, và **Khai phá dữ liệu trực tiếp trên Data Warehouse với Feature Selection (Phần 3)** cho hệ thống vận tải Logistics đường bộ (2022–2024).

---

## Đọc nhanh trước khi báo cáo (Dành cho thành viên nhóm)

1. **[Kich_Ban_Bao_Ve_va_Giai_Thich_Do_An.md](Kich_Ban_Bao_Ve_va_Giai_Thich_Do_An.md)** — **Đọc file này trước!** Tóm tắt luồng toàn bộ 3 phần, gợi ý chia vai thuyết trình 2 người, kịch bản Live Demo 5 phút và **10 câu hỏi phản biện giảng viên hay hỏi**.
2. **[Bao_Cao_Do_An_Kho_Du_Lieu_va_OLAP_IS217.docx](Bao_Cao_Do_An_Kho_Du_Lieu_va_OLAP_IS217.docx)** — **File Word báo cáo hoàn chỉnh cả 3 phần** (đã chèn đủ 10 bảng chuẩn & 66 hình ảnh sắc nét, chỉ cần điền tên Giảng viên & thành viên nhóm ở trang bìa là nộp được ngay).
3. Tài liệu chi tiết từng phần:
   - Phần 1 (SSIS & Nguồn dữ liệu): [Bao_Cao_Phan_1_SSIS.md](Bao_Cao_Phan_1_SSIS.md)
   - Phần 2 (SSAS, MDX & Report): [Huong_Dan_Phan_2_SSAS_va_Report.md](Huong_Dan_Phan_2_SSAS_va_Report.md)
   - Phần 3 (Data Mining & Feature Selection): [Logistics_DataMining/Bao_Cao_Phan_3_Data_Mining.md](Logistics_DataMining/Bao_Cao_Phan_3_Data_Mining.md)

---

## Cấu trúc thư mục dự án

```text
.
├── Bao_Cao_Do_An_Kho_Du_Lieu_va_OLAP_IS217.docx   # Báo cáo Word hoàn chỉnh cả 3 phần (nộp GV)
├── Kich_Ban_Bao_Ve_va_Giai_Thich_Do_An.md         # Kịch bản bảo vệ & 10 câu hỏi phản biện (nội bộ nhóm)
├── Bao_Cao_Phan_1_SSIS.md                         # Tài liệu chi tiết Phần 1 (bảng chuẩn Seminar)
├── Huong_Dan_Phan_2_SSAS_va_Report.md             # Tài liệu chi tiết Phần 2 (danh mục 50 ảnh)
├── Logistics_MDX_Queries.mdx                      # 10 câu truy vấn MDX chuẩn (chạy trực tiếp trên SSMS)
├── Logistics_Reports_Excel.xlsx                   # 4 Report Excel kết nối Live tới localhost\SSAS2022
├── Logistics_Reports_SSAS.pbix                    # 4 Report Power BI kết nối Live tới localhost\SSAS2022
├── DatasetIS217/                                  # 14 file CSV nguồn, etl_pipeline.py & processed_dw/
├── Logistics_SSIS_DW/                             # Project SSIS (Package.dtsx) nạp Logistics_DW
├── Logistics_SSAS_DW/                             # Project SSAS Multidimensional (Logistics_Cube)
├── Logistics_DataMining/                          # Phần 3 Data Mining (SQL View, .py, .ipynb, 8 charts)
│   ├── create_mining_view.sql                     # Tạo dbo.vw_Logistics_Mining (82.061 dòng sạch)
│   ├── logistics_data_mining.py                   # Pipeline Feature Selection + K-Means + DT/RF/NB
│   ├── Logistics_Data_Mining.ipynb                # Notebook demo code, show data thật & 8 biểu đồ
│   ├── Bao_Cao_Phan_3_Data_Mining.md              # Phân tích chi tiết Phần 3 & cách đọc từng biểu đồ
│   └── charts/                                    # 8 biểu đồ phân tích chất lượng cao
└── images/                                        # Toàn bộ 58 ảnh chụp minh chứng Phần 1 & Phần 2
    ├── 1_SSIS_ETL/                                # 8 ảnh Phần 1 (nguồn CSV, SSIS, SSMS)
    ├── 2a_SSAS_ThietKe_va_Deploy/                 # 13 ảnh Phần 2a (DS, DSV, 5 Dim, Cube, Deploy)
    ├── 2b_TruyVan_OLAP_Manual/                    # 18 ảnh Phần 2b (10 truy vấn OLAP thủ công)
    ├── 2c_TruyVan_MDX/                            # 11 ảnh Phần 2c (10 câu MDX trong SSMS)
    └── 2d_Report_Excel_va_PowerBI/                # 8 ảnh Phần 2d (4 cặp Report Excel ↔ Power BI)
```

---

## Tóm tắt kết quả nổi bật

- **Phần 1 — Kho dữ liệu & SSIS (`Logistics_DW`):** Nạp thành công **85.410** dòng `Fact_Deliveries` và 5 bảng Dimension (`Dim_Time`: 1.096, `Dim_Customer`: 200, `Dim_Driver`: 125, `Dim_Truck`: 93, `Dim_Facility`: 50) qua `Execute SQL Task` (TRUNCATE) → `Multicast` → `Sort (Remove duplicates)` → `OLE DB Destination`.
- **Phần 2 — SSAS 2022 (`localhost\SSAS2022`), MDX & Report:** Đủ 4 phép toán OLAP (Roll-up, Drill-down, Slice, Dice, Pivot), 10 câu MDX (có Calculated Member `Profit Margin % ≈ 75,5%`), 4 cặp Report (Table, Matrix, Chart, 2 Group By) kết nối Live khớp 100% từng xu giữa Excel và Power BI.
- **Phần 3 — Data Mining trên `dbo.vw_Logistics_Mining` (82.061 dòng sạch, 0 Null):**
  - **Feature Selection (Filter ANOVA/MI + Wrapper RFE + Embedded RF):** Đồng thuận giữ **5/19 đặc trưng cốt lõi** (`actual_distance_miles`, `actual_duration_hours`, `idle_time_ratio`, `idle_time_hours`, `average_mpg`), loại 14 biến nhiễu.
  - **100% Eager Learners (sau FS):** **Random Forest đạt 84,45%** (+1,07%, nhanh hơn 31%), **Decision Tree đạt 83,01%** (nhanh hơn 44%), **Gaussian Naive Bayes đạt 80,70%** (+0,60%, nhanh hơn 31%).
  - **K-Means (`k=3`):** Cụm 2 (đường dài, 38,7% chuyến) tạo **63,1% tổng lợi nhuận** (\$136,85M); Cụm 0 (chuyến ngắn, 20,4% chuyến) chỉ tạo **6,7% lợi nhuận** do thời gian chờ cố định (~8,52 giờ) đẩy `idle_time_ratio` lên **54%**.
