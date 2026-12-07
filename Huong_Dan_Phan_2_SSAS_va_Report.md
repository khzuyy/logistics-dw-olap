# Hướng dẫn & Danh mục bàn giao — Phần 2: Quá trình SSAS và Report

Tài liệu này tổng hợp toàn bộ tệp nguồn, ảnh chụp màn hình và ý nghĩa từng truy vấn/báo cáo của **Phần 2 (5.0 điểm)** để các thành viên trong nhóm dễ dàng chèn vào báo cáo Word và nắm vững nội dung khi thuyết trình trước giảng viên.

---

## 1. Các file nguồn chính của Phần 2

| File / Thư mục | Mô tả |
| :--- | :--- |
| `Logistics_SSAS_DW/Logistics_SSAS_DW.sln` | Solution SSAS Multidimensional (`Logistics_Cube`, 5 bảng Dimension, đã deploy lên `localhost\SSAS2022`). |
| `Logistics_MDX_Queries.mdx` | Trọn bộ 10 truy vấn MDX (có thêm 5b xoay trục Pivot) — mở trong SSMS, bôi đen từng câu và nhấn `F5` để demo. |
| `Logistics_Reports_Excel.xlsx` | File báo cáo Excel kết nối Live tới `localhost\SSAS2022` gồm 4 sheet (`R1_Table_Top10KH`, `R2_Matrix_GroupBy`, `R3_Chart_StateProfit`, `R4_GroupBy_Driver`). |
| `Logistics_Reports_SSAS.pbix` | File báo cáo Power BI kết nối Live tới `localhost\SSAS2022` gồm 4 trang tương ứng với 4 sheet Excel. |
| `images/` | Chứa toàn bộ 50 ảnh chính thức đã phân chia theo 4 thư mục (`2a`, `2b`, `2c`, `2d`) và 2 ảnh bản cũ nằm trong `_archive_cu_bo_qua/` *(không chèn vào báo cáo)*. |

---

## 2. Danh mục ảnh theo từng mục báo cáo

### Mục 2a — Thiết kế nguồn kết nối, DSV, Dimension, Cube và Deploy (0.5 điểm)
Thư mục: `images/2a_SSAS_ThietKe_va_Deploy/` (13 ảnh)

| STT | Tên file | Nội dung chèn vào báo cáo |
| :-: | :--- | :--- |
| 1 | `01_DataSource_General.png` | Cấu hình Data Source `DS_Logistics_DW` (kết nối `LOQ\SQLEXPRESS`, DB `Logistics_DW`). |
| 2 | `02_DataSource_Impersonation.png` | Cấu hình Impersonation (`Use the service account`). |
| 3 | `03_DataSourceView_StarSchema.png` | Lược đồ Star Schema trong `DSV_Logistics_DW` (`Fact_Deliveries` nối 5 bảng `Dim`). |
| 4 | `04_Dim_Time_Hierarchy.png` | Dimension `Dim_Time` và `Calendar Hierarchy` (`Year → Quarter → Month Name → Full Date`). |
| 5 | `05_Dim_Customer_Hierarchy.png` | Dimension `Dim_Customer` và `Customer Hierarchy` (`Customer Type → Revenue Tier → Customer Name`). |
| 6 | `06_Dim_Driver_Hierarchy.png` | Dimension `Dim_Driver` và `Driver Hierarchy` (`Home Terminal → Experience Group → Driver Full Name`). |
| 7 | `07_Dim_Truck_Hierarchy.png` | Dimension `Dim_Truck` và `Truck Hierarchy` (`Home Terminal → Fuel Type → Make → Model Year → Unit Number`). |
| 8 | `08_Dim_Facility_Hierarchy.png` | Dimension `Dim_Facility` và `Facility Geography` (`State → City → Facility Type → Facility Name`). |
| 9 | `09_Cube_Structure.png` | Cấu trúc `Logistics_Cube` (Measure Group `Fact Deliveries` + 5 Dimensions). |
| 10 | `10_Cube_DimensionUsage.png` | Liên kết khóa ngoại (`Dimension Usage`) giữa `Fact Deliveries` và 5 bảng Dimension. |
| 11 | `11_Deploy_Success_SSAS2022.png` | Thông báo `Deployment Completed Successfully` lên `localhost\SSAS2022`. |
| 12 | `12_SSMS_Deployed_Cube.png` | Kiểm tra database `Logistics_SSAS_DW` và `Logistics_Cube` đã xuất hiện trên SSMS. |
| 13 | `13_SSMS_Cube_Browse_Overview.png` | Giao diện `Logistics_Cube [Browse]` sẵn sàng thực hiện truy vấn OLAP. |

---

### Mục 2b — 10 truy vấn OLAP thao tác bằng tay (1.5 điểm)
Thư mục: `images/2b_TruyVan_OLAP_Manual/` (18 ảnh)

| Câu | Loại OLAP | Ảnh tương ứng | Nội dung & ý nghĩa thuyết trình |
| :-: | :--- | :--- | :--- |
| **Q1** | **Roll-up** | `Q01_01_RollUp_Before_Quarter.png`<br>`Q01_02_RollUp_After_Year.png` | Cuộn doanh thu, lợi nhuận, số chuyến từ mức **Quý** lên mức **Năm** (2022–2024, mỗi năm ~99 triệu USD doanh thu). |
| **Q2** | **Drill-down** | `Q02_01_DrillDown_Before_Year2024.png`<br>`Q02_02_DrillDown_After_Quarter2024.png` | Từ tổng năm **2024** (99.79 triệu USD), mở rộng xuống chi tiết **4 Quý** (Q2 cao nhất: 25.22 triệu USD). |
| **Q3** | **Slice** | `Q03_Slice_Year2024_CustomerType.png` | Cố định chiều `Year = 2024`, so sánh `Customer Type` (`Contract` dẫn đầu với 37.60 triệu USD doanh thu, 28.42 triệu USD lợi nhuận). |
| **Q4** | **Dice** | `Q04_Dice_Year2023_2024_ContractDedicated_VIP.png` | Lọc đồng thời 3 chiều (`Year ∈ {2023, 2024}`, `Customer Type ∈ {Contract, Dedicated}`, `Revenue Tier = VIP`) cho ra 4 tổ hợp. |
| **Q5** | **Pivot** | `Q05_01_Pivot_Before_FreightByYear.png`<br>`Q05_02_Pivot_After_YearByFreight.png` | Xoay trục Dòng ↔ Cột giữa `Primary Freight Type` và `Year` (tổng 298.62 triệu USD, `Automotive` dẫn đầu 62.21 triệu USD). |
| **Q6** | **Lọc dòng (Value Filter)** | `Q06_01_Filter_StateProfit_Before_20States.png`<br>`Q06_02_Filter_StateProfit_Dialog_Over10M.png`<br>`Q06_03_Filter_StateProfit_After_8States.png` | Lọc từ 20 bang chỉ giữ các bang có `Operating Profit > 10,000,000` → còn **8 bang** (`TN, TX, IN, GA, MI, NC, NV, FL`). |
| **Q7** | **Lọc dòng (Top N)** | `Q07_01_Top10_Customer_Dialog.png`<br>`Q07_02_Top10_Customer_Result.png` | Lọc **Top 10 khách hàng** có doanh thu cao nhất (tổng 59.24 triệu USD / 17,030 chuyến; dẫn đầu là `First Group` 10.39 triệu USD). |
| **Q8** | **Lọc thuộc tính & Sort** | `Q08_01_Filter_TruckMake_Dialog.png`<br>`Q08_02_Filter_TruckMake_SortedResult.png` | Lọc bỏ `Third-Party Fleet` và `Unknown`, sắp xếp giảm dần theo `Total Revenue` → 6 hãng xe (`Volvo` dẫn đầu 60.45 triệu USD). |
| **Q9** | **Roll-up / Drill-down + Lọc** | `Q09_01_Driver_Active_Terminal_ExpGroup.png`<br>`Q09_02_Driver_Active_ExpGroup.png` | Lọc tài xế `Employment Status = Active`, xem doanh thu & lợi nhuận theo `Home Terminal` và `Experience Group`. |
| **Q10** | **Dice + Lọc đa chiều** | `Q10_Dice_Year2024_Top10State_FacilityType.png` | Năm `2024`, lọc Top 10 Bang theo `Facility Type` (`TN - Cross-Dock` dẫn đầu với 6.03 triệu USD / 1,712 chuyến). |

---

### Mục 2c — 13 truy vấn MDX trên SSMS (1.0 điểm)
Thư mục: `images/2c_TruyVan_MDX/` (14 ảnh — đồng bộ với file `Logistics_MDX_Queries.mdx`, phủ trọn 100% các dạng trong `Introduction to MDX_KP.pdf`)

| STT | Tên file | Kỹ thuật MDX sử dụng |
| :-: | :--- | :--- |
| 1 | `MDX_01_RollUp_Year.png` | `NON EMPTY`, `.Members` trên `Calendar Hierarchy` |
| 2 | `MDX_02_DrillDown_Year2024_Quarter.png` | `DrilldownLevel([Dim_Time].[Calendar Hierarchy].[Year].&[2024])` |
| 3 | `MDX_03_Slice_Year2024_CustomerType.png` | `WHERE ([Dim_Time].[Year].&[2024])` (Slice) |
| 4 | `MDX_04_Dice_Year_CustomerType_VIP.png` | `CrossJoin` kết hợp `WHERE` (Dice) |
| 5a | `MDX_05a_Pivot_FreightByYear.png` | Bảng chéo `Year` trên `COLUMNS`, `Primary Freight Type` trên `ROWS` |
| 5b | `MDX_05b_Pivot_YearByFreight.png` | Xoay trục Pivot: đảo `Primary Freight Type` lên `COLUMNS`, `Year` xuống `ROWS` |
| 6 | `MDX_06_Filter_StateProfit_Over10M.png` | `Filter(..., [Measures].[Operating Profit] > 10000000)` → 8 bang |
| 7 | `MDX_07_TopCount_Top10Customers.png` | `TopCount(..., 10, [Measures].[Total Revenue])` → 10 khách hàng |
| 8 | `MDX_08_Order_TruckMake.png` | `Order(..., [Measures].[Total Revenue], BDESC)` → 7 hãng xe giảm dần |
| 9 | `MDX_09_CalculatedMember_ProfitMargin.png` | `WITH MEMBER [Measures].[Profit Margin %]` + `IIF` + `FORMAT_STRING = 'Percent'` (~75.5%) |
| 10 | `MDX_10_CrossJoin_Top10_StateFacility_2024.png` | `TopCount(CrossJoin(...), 10, ...)` + `WHERE ([Dim_Time].[Year].&[2024])` |
| 11 | `MDX_11_Children_MultiWhereSet.png` | `ON 0 / ON 1`, `.CHILDREN` + `WHERE` tập hợp nhiều thành viên cùng/khác Hierarchy (`TN, TX` × `2023, 2024` × `VIP`) |
| 12 | `MDX_12_Having_StateProfit_Over10M.png` | Mệnh đề `HAVING [Measures].[Operating Profit] > 10000000 ON ROWS` (song song với `FILTER`) |
| 13 | `MDX_13_Generate_CurrentMember_Top3PerYear.png` | `Generate(...)` + `.CurrentMember * ...` + `TopCount(..., 3, ...)` — Top 3 khách hàng của từng năm |

---

### Mục 2d — Report trên Excel và Power BI (2.0 điểm)
Thư mục: `images/2d_Report_Excel_va_PowerBI/` (8 ảnh — 4 cặp đối chiếu trực tiếp Excel ↔ Power BI)

| Report | Dạng & Yêu cầu đáp ứng | Ảnh Excel | Ảnh Power BI | Câu SSAS tương ứng |
| :--- | :--- | :--- | :--- | :--- |
| **Report 1** | **Table** | `R1_Table_Top10KH_Excel.png` | `R1_Table_Top10KH_PowerBI.png` | **Q7** — Khớp 100% (10 dòng, tổng 59,244,809.20 / 17,030 chuyến) |
| **Report 2** | **Matrix + Group By #1** | `R2_Matrix_GroupBy_Excel.png` | `R2_Matrix_GroupBy_PowerBI.png` | **Q5 + Q2** — Khớp 100% (`Grand Total = 298,621,429`, Group By `Customer Type → Primary Freight Type`) |
| **Report 3** | **Chart** (Clustered Column) | `R3_Chart_StateProfit_Excel.png` | `R3_Chart_StateProfit_PowerBI.png` | **Q6** — Khớp 100% 2 cột kép (`Total Revenue` + `Operating Profit`) cho 8 bang (`TN, TX, IN, GA, MI, NC, NV, FL`) |
| **Report 4** | **Group By #2 + Chart + Slicer** | `R4_GroupBy_Driver_Excel.png` | `R4_GroupBy_Driver_PowerBI.png` | **Q9** — Khớp 100% năm `2024`, tài xế `Active`: bảng Group By `Home Terminal → Experience Group` (`Atlanta = 3,810,438.43`) + biểu đồ 3 nhóm kinh nghiệm (`Mid-Level 44.52M`, `Senior 40.04M`, `Junior 13.23M`) |

---

## 3. Trạng thái kiểm duyệt tổng thể (Đạt 100% tiêu chí Phần 2)

- [x] **Mục 2a (0.5đ):** Đủ 13 ảnh thiết kế Data Source, Star Schema (DSV), 5 Dimension kèm Hierarchy, Cube Structure, Dimension Usage, Deploy thành công lên `localhost\SSAS2022` và giao diện SSMS.
- [x] **Mục 2b (1.5đ):** Đủ 10 truy vấn (18 ảnh) phủ đủ **4 phép toán OLAP** (`Roll-up`, `Drill-down`, `Slice`, `Dice`, `Pivot`), thao tác bằng tay trên SSMS Browse/Excel và các thao tác lọc dòng/cột thỏa điều kiện (`> 10,000,000`, `Top 10`, lọc thuộc tính).
- [x] **Mục 2c (1.0đ):** Đủ 13 truy vấn MDX (14 ảnh, phủ trọn 100% các dạng trong `Introduction to MDX_KP.pdf` kể cả `.CHILDREN`, `WHERE` tập hợp, `HAVING`, `GENERATE + CURRENTMEMBER`) lưu gọn trong `Logistics_MDX_Queries.mdx`.
- [x] **Mục 2d (2.0đ):** Đủ 4 cặp Report song song trên **Excel** và **Power BI** (kết nối Live tới `localhost\SSAS2022`), thỏa đủ **Table, Matrix, Chart**, **2 Report có Group By**, và **số liệu đối chiếu trùng khớp 100% từng xu** với SSAS/MDX.
- *(Lưu ý: Thư mục `images/_archive_cu_bo_qua/` chứa các ảnh bản nháp cũ để lưu dự phòng — không cần chèn vào báo cáo Word.)*
