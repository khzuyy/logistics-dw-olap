# KỊCH BẢN BẢO VỆ & GIẢI THÍCH TOÀN BỘ ĐỒ ÁN (PHẦN 1 + 2 + 3)
**Môn: Kho Dữ Liệu và OLAP (IS217) — Đề tài: Logistics Data Warehouse**

> **Tài liệu nội bộ dành riêng cho 2 thành viên trong nhóm đọc trước khi báo cáo.**  
> *(Không chiếu trực tiếp file này lên màn hình lúc bảo vệ — khi bảo vệ chỉ nộp/mở file Word `Bao_Cao_Do_An_Kho_Du_Lieu_va_OLAP_IS217.docx` và demo trực tiếp trên Visual Studio, SSMS, Excel, Power BI, Jupyter Notebook.)*

---

## 1. Bản đồ kiến trúc xuyên suốt cả đồ án (Đọc 1 phút nhớ hết luồng)

```text
[14 file CSV nguồn: DatasetIS217/] (>550.000 dòng, 2022–2024)
        │
        ▼  (1) Python Tiền xử lý: etl_pipeline.py
[logistics_master.csv] (85.410 dòng × 83 cột, đã chuẩn hóa + Surrogate Keys + 9 KPI)
        │
        ▼  (2) PHẦN 1 — SSIS: Logistics_SSIS_DW/Package.dtsx
           Control Flow: Execute SQL Task (TRUNCATE 6 bảng) → Data Flow Task
           Data Flow: Flat File Source → Multicast (6 nhánh) → 5 Sort (Remove duplicates) → 6 OLE DB Destination
        │
        ▼
[SQL Server Warehouse: LOQ\SQLEXPRESS → Logistics_DW]
  • Fact_Deliveries : 85.410 dòng
  • Dim_Time        :  1.096 dòng (2022–2024)
  • Dim_Customer    :    200 dòng
  • Dim_Driver      :    125 dòng (124 tài xế có chuyến + 1 Unknown -1)
  • Dim_Truck       :     93 dòng (92 xe có chuyến + 1 Unknown -1)
  • Dim_Facility    :     50 dòng
        │
        ├──────────────────────────────────────────────────────────┐
        ▼  (3) PHẦN 2 — SSAS Multidimensional (localhost\SSAS2022) ▼  (4) PHẦN 3 — Data Mining (Python)
[Logistics_SSAS_DW → Logistics_Cube]                       [SQL View: dbo.vw_Logistics_Mining]
  • 17 Measures, 5 Dimensions, 5 Hierarchies                 (82.061 dòng sạch, 27 cột, 0 Null)
  • 10 truy vấn OLAP thủ công (Roll-up, Drill-down,          • Feature Selection (3 họ: ANOVA/MI + RFE + RF)
    Slice, Dice, Pivot, Filter >10M, Top 10)                   → Chọn 5/19 đặc trưng cốt lõi, bỏ 14 biến nhiễu
  • 13 truy vấn MDX (Logistics_MDX_Queries.mdx)              • Clustering: K-Means (k=3)
  • 4 cặp Report Connect Live khớp 100% từng xu:             • Classification (100% Eager Learners):
    Excel (Logistics_Reports_Excel.xlsx)                       Decision Tree (83,01%), Random Forest (84,45%),
    Power BI (Logistics_Reports_SSAS.pbix)                     Gaussian Naive Bayes (80,70%)
```

---

## 2. Gợi ý chia vai thuyết trình (2 thành viên — Tổng ~12–15 phút)

| Thành viên | Phần phụ trách | Thời lượng | Điểm "ăn tiền" cần nhấn mạnh |
| :--- | :--- | :---: | :--- |
| **Thành viên A** | **Phần 1 (SSIS)** + **Phần 2a, 2b, 2c (SSAS & MDX)** | ~7 phút | • Nêu rõ nguồn 14 bảng CSV, Star Schema chuẩn Kimball (Surrogate Key + Unknown `-1`).<br>• Mở SSIS chạy `Package.dtsx` (hoặc giải thích `TRUNCATE` + `Multicast` + `Sort Remove duplicates`).<br>• Demo trực tiếp trên **SSMS**: `Logistics_Cube [Browse]` và bôi đen chạy 2–3 câu MDX tiêu biểu trong `Logistics_MDX_Queries.mdx`. |
| **Thành viên B** | **Phần 2d (Excel & Power BI)** + **Phần 3 (Data Mining)** | ~7 phút | • Mở **Excel** & **Power BI** (Connect Live `localhost\SSAS2022`), bấm Slicer `Year` trên Report 4 chứng minh 2 công cụ khớp nhau từng xu.<br>• Mở **Jupyter Notebook** (`Logistics_Data_Mining.ipynb`) show dữ liệu thật lấy từ SQL Server + bảng kết quả Feature Selection (loại 14/19 biến nhiễu giúp Random Forest tăng lên **84,45%**).<br>• Chỉ trực tiếp vào **biểu đồ `05` và `06`** giải thích **quy luật & TẠI SAO** (Cụm 0 nghẽn chờ 54%, Cụm 2 chiếm 63,1% lợi nhuận, đội xe MPG phân bổ ngẫu nhiên). |

---

## 3. Kịch bản Live Demo nhanh trước giảng viên (5 phút không vấp)

1. **Mở sẵn 4 cửa sổ trước khi vào phòng bảo vệ:**
   - **Cửa sổ 1 (Visual Studio):** Mở sẵn `Logistics_SSIS_DW.sln` (tab Data Flow) hoặc `Logistics_SSAS_DW.sln` (tab DSV Star Schema).
   - **Cửa sổ 2 (SSMS):** Kết nối sẵn **cả 2 server**: `LOQ\SQLEXPRESS` (Database Engine) và `localhost\SSAS2022` (Analysis Services); mở sẵn tab `Logistics_MDX_Queries.mdx` và 1 tab SQL `SELECT TOP 20 * FROM dbo.vw_Logistics_Mining;`.
   - **Cửa sổ 3 (Excel + Power BI):** Mở sẵn `Logistics_Reports_Excel.xlsx` (sheet `R4_GroupBy_Driver`) và `Logistics_Reports_SSAS.pbix` (page `R4_GroupBy_Driver`).
   - **Cửa sổ 4 (VS Code / Jupyter):** Mở sẵn `Logistics_DataMining/Logistics_Data_Mining.ipynb` đã bấm **Run All** từ trước (có sẵn output bảng data & biểu đồ).
2. **Thao tác demo ăn điểm:**
   - **Demo MDX (30s):** Bôi đen Câu 6 (`Filter > 10M`), Câu 9 (`WITH MEMBER Profit Margin %`), Câu 12 (`HAVING`) và Câu 13 (`GENERATE + CURRENTMEMBER` Top 3 mỗi năm) → bấm `F5`.
   - **Demo Report Live (45s):** Trên Power BI và Excel Report 4, cùng đổi Slicer từ `2024` sang `2023` → chỉ giảng viên thấy số `Atlanta` ở cả hai phần mềm nhảy giống hệt nhau.
   - **Demo Data Mining (2 phút):** Kéo xuống Mục 1 (data lấy trực tiếp SQL Server), Mục 3 (bảng 19 đặc trưng → chọn 5), Mục 4.1 (bảng 10 chuyến hàng Test đối chiếu Thực tế vs Dự đoán), Mục 5 (bảng 9 chuyến đại diện 3 cụm K-Means) và mở 3 biểu đồ đắt giá nhất (`02_feature_selection_scores.png`, `03_feature_selection_before_after.png`, `06_business_patterns_why.png`).

---

## 4. Tóm tắt con số & quy luật cốt lõi cần thuộc lòng

### Phần 1 — SSIS & Star Schema
- **Nguồn gốc:** 14 bảng CSV (>550.000 dòng), giai đoạn 2022–2024.
- **Star Schema `Logistics_DW`:** 1 Fact (`Fact_Deliveries`: **85.410** dòng) + 5 Dim (`Dim_Time`: **1.096**, `Dim_Customer`: **200**, `Dim_Driver`: **125**, `Dim_Truck`: **93**, `Dim_Facility`: **50**).
- **Lý do `Dim_Driver` = 125 (dù `drivers.csv` có 150) & `Dim_Truck` = 93 (dù `trucks.csv` có 120):** Vì SSIS tách bảng chiều trực tiếp từ `logistics_master.csv` qua `Sort (Remove duplicates)` nên chỉ nạp các tài xế/xe thực sự có phát sinh chuyến + 1 bản ghi Unknown `-1`.

### Phần 2 — SSAS, MDX & Report
- **Tổng doanh thu 3 năm:** **298,62 triệu USD** (~99M/năm: 2022 = 99,92M; 2023 = 98,91M; 2024 = 99,79M).
- **Top khách hàng (Q7 / R1):** Top 10 chiếm **59,24 triệu USD / 17.030 chuyến** (số 1 là `First Group` 10,39M).
- **Loại hàng hóa (Q5 / R2):** `Automotive` dẫn đầu (**62,21M**), `Food/Beverage` (55,27M), `Retail` (52,45M); loại hợp đồng `Contract` dẫn đầu (**112,40M**).
- **8 Bang lợi nhuận > 10 triệu USD (Q6 / R3):** `TN` (22,54M), `TX` (22,27M), `IN` (18,08M), `GA` (18,03M), `MI` (17,99M), `NC` (13,57M), `NV` (13,30M), `FL` (13,21M).
- **Hãng xe (Q8):** `Volvo` dẫn đầu (60,45M), tiếp theo `International` (54,08M) và `Peterbilt` (51,15M).
- **Tài xế Active (Q9 / R4):** `Mid-Level` đóng góp lớn nhất (cả 3 năm 132,16M; năm 2024: 44,52M), tiếp theo `Senior` (120,91M; năm 2024: 40,04M), `Junior` (39,57M; năm 2024: 13,23M). Tỷ suất lợi nhuận (`Profit Margin %`) ổn định quanh **75,5%**.

### Phần 3 — Data Mining (Feature Selection + K-Means + Classification)
- **Dữ liệu khai phá:** View `dbo.vw_Logistics_Mining` trên SQL Server: **82.061 dòng sạch**, 0 Null (đã lọc 3.349 dòng khóa `-1`).
- **Feature Selection (Filter ANOVA/MI + Wrapper RFE + Embedded RF):**
  - Đánh giá **19 đặc trưng ứng viên** (không dùng biến tài chính để chống Data Leakage).
  - Cả 3 họ thuật toán **đồng thuận 100%** giữ đúng **5 biến (`RFE#1`)**: `actual_distance_miles`, `actual_duration_hours`, `idle_time_ratio`, `idle_time_hours`, `average_mpg`; loại bỏ **14 biến nhiễu** (`weight_lbs`, `pieces`, `truck_age`, `years_experience`, `is_weekend`, `quarter`, `customer_type`...).
- **Hiệu quả Trước vs Sau Feature Selection (100% Eager Learners — không dùng KNN):**
  - **Random Forest:** `83,38%` (`depth=18`) → **`84,45%` (`depth=14`, +1,07% Acc, +1,38% F1, nhanh hơn 31%)**.
  - **Decision Tree:** giữ nguyên **`83,01%`**, cắt 74% số chiều, **nhanh hơn 44%**.
  - **Gaussian Naive Bayes:** `80,10%` → **`80,70%` (+0,60% Acc, nhanh hơn 31%)**.
- **Quy luật & Giải thích TẠI SAO từ biểu đồ K-Means (`k=3`):**
  - **Cụm 2 (Đường dài, ~2.297 miles):** 38,7% số chuyến nhưng tạo **63,1% tổng lợi nhuận** (\$136,85M), tỷ lệ chờ chỉ **15%**.
  - **Cụm 0 (Chuyến ngắn, ~479 miles):** 20,4% số chuyến nhưng chỉ tạo **6,7% tổng lợi nhuận** (\$14,61M), tỷ lệ chờ lên tới **54%**.
  - **TẠI SAO Cụm 0 chờ tới 54%?** Vì thời gian chờ bốc dỡ tại kho (`idle_time_hours`) là chi phí cố định ~6–8,5 giờ bất kể chuyến ngắn hay dài (`r = 0,01`). Chuyến ngắn chạy 8,3 giờ mà chờ 8,5 giờ nên chờ chiếm >50%!
  - **Phát hiện bất cập MPG:** Trên biểu đồ Z-score, `MPG` gần bằng 0 ở cả 3 cụm → công ty đang phân bổ xe tiết kiệm dầu ngẫu nhiên, chưa ưu tiên xe `MPG >= 6,9` cho Cụm 2 đường dài.

---

## 5. Bộ 14 câu hỏi phản biện giảng viên hay hỏi & Cách trả lời chuẩn

### Nhóm Phần 1 (SSIS & Data Warehouse)
1. **Tại sao trong SSIS lại đặt `Execute SQL Task` chạy `TRUNCATE TABLE` trước `Data Flow Task`?**
   - *Trả lời:* Để đảm bảo gói SSIS có tính **idempotent** (chạy lại nhiều lần cho kết quả sạch như nhau, không bị nhân đôi 85.410 dòng thành 170.820 dòng hay lỗi trùng khóa chính).
2. **Tại sao trong SQL Server `Logistics_DW` không có FK constraint vật lý (`sys.foreign_keys = 0`), và làm sao `TRUNCATE` + `Multicast` nạp song song Fact với 5 bảng Dim cùng lúc được?**
   - *Trả lời:* Nhóm chủ động không đặt FK vật lý ở tầng SQL Server để tận dụng tốc độ **Fast Load** và nạp song song qua `Multicast` trong SSIS; toàn vẹn khóa ngoại đã được kiểm soát chặt từ bước làm sạch ETL (**0 giá trị NULL** trên cả 5 FK, thiếu tài xế/xe được gán Unknown `-1`) và thiết lập quan hệ Star Schema rõ ràng ở tầng **DSV / Dimension Usage trong SSAS**. Nếu triển khai trên Production có FK vật lý, quy trình chuẩn sẽ tách thành 2 Data Flow tuần tự: xóa Fact → nạp 5 bảng Dim trước → nạp Fact sau.
3. **Tại sao phải dùng Surrogate Key (`customer_key`, `driver_key`...) và bản ghi Unknown `-1` thay vì dùng thẳng mã gốc (`driver_id`)?**
   - *Trả lời:* Surrogate Key kiểu số nguyên (`INT`) giúp JOIN bảng Fact và xử lý Cube SSAS nhanh hơn nhiều so với chuỗi (`VARCHAR`), tách biệt khỏi hệ thống OLTP gốc. Bản ghi Unknown `-1` xử lý các chuyến thuê xe ngoài/thiếu tài xế (`NULL` FK) để không làm mất dòng doanh thu khi INNER JOIN trong OLAP.
4. **Tại sao dùng `Sort` bật `Remove rows with duplicate sort values` trên 5 nhánh Dimension?**
   - *Trả lời:* Vì đầu vào là file phẳng `logistics_master.csv` gồm 85.410 dòng (mỗi khách hàng/xe/ngày lặp lại hàng trăm lần). Thành phần `Sort` bật khử trùng giúp tự động rút trích đúng danh sách khóa duy nhất nạp vào 5 bảng Dimension trong 1 luồng Data Flow duy nhất.

### Nhóm Phần 2 (SSAS, MDX & Report)
5. **Tại sao trong ảnh thiết kế SSAS (Phần 2a), 4 Hierarchy (`Customer`, `Driver`, `Truck`, `Facility`) có dấu tam giác chấm than màu vàng còn `Calendar Hierarchy` thì không?**
   - *Trả lời:* Đó là cảnh báo tối ưu hiệu năng (*Attribute relationships do not exist between one or more levels*), không phải lỗi sai số liệu. `Dim_Time` đã khai báo chuỗi quan hệ 1–n `Full Date → Month Name → Quarter → Year` trong tab *Attribute Relationships* nên không có cảnh báo; 4 chiều kia hiện nối trực tiếp về Surrogate Key — nếu khai báo thêm dây chuyền Attribute Relationships sẽ giúp SSAS tạo Aggregation và truy vấn Drill-down nhanh hơn.
6. **Phân biệt nhanh Slice, Dice, Roll-up, Drill-down và Pivot trong bài của em?**
   - *Trả lời:* **Roll-up** cuộn từ cấp chi tiết lên tổng quát (`Quarter → Year` ở Q1); **Drill-down** khoan sâu ngược lại (`Year 2024 → 4 Quý` ở Q2); **Slice** cố định 1 chiều (`Year = 2024` ở Q3); **Dice** lọc đồng thời nhiều chiều (`Year IN {2023,2024}` × `Contract/Dedicated` × `VIP` ở Q4); **Pivot** xoay trục Dòng ↔ Cột (`Freight Type ↔ Year` ở Q5).
7. **Làm sao chứng minh báo cáo Excel và Power BI kết nối thật tới SSAS chứ không phải import file CSV?**
   - *Trả lời:* Chỉ thẳng góc dưới phải Power BI có chữ **`Live connection: Connected`** (và bên trái không có tab Data View/Model View để chỉnh bảng như Import mode); bấm đổi Slicer năm trên cả 2 công cụ cho thấy số liệu khớp 100% từng đồng lẻ với kết quả chạy MDX trên SSMS.
8. **Tại sao ở Report 1 (Top 10 khách hàng) lúc đầu nếu thêm `Customer Type` lại lệch giữa Excel và Power BI?**
   - *Trả lời:* Vì cùng một tên khách hàng (như `First Group`) có thể ký nhiều loại hợp đồng (`Contract`, `Dedicated`, `Spot`). Excel hiểu Top 10 theo **từng nhóm `Customer Type`** (ra 30 dòng), còn Power BI lấy **Top 10 toàn cục rồi tách theo Type** (ra 20 dòng). Do đó nhóm chỉ giữ `Customer Name` ở Report 1 để khớp tuyệt đối 100% với câu MDX 7 (đúng 10 dòng, tổng 59,24M).

### Nhóm Phần 3 (Data Mining & Feature Selection)
9. **Tại sao phải chạy Feature Selection? Nó giúp ích cụ thể gì trong bài của em?**
   - *Trả lời:* Bảng khai phá có 19 đặc trưng đầu vào, trong đó 14 biến là nhiễu. Cả 3 họ thuật toán (Filter ANOVA/MI + Wrapper RFE + Embedded RF) đồng thuận giữ đúng 5 biến cốt lõi. Sau khi loại 14 biến nhiễu, **Random Forest tăng từ 83,38% lên 84,45% (+1,07%), giảm độ sâu từ 18 xuống 14 và nhanh hơn 31%**; **Naive Bayes tăng +0,60%, nhanh hơn 31%**; **Decision Tree giữ nguyên 83,01% nhưng giảm 74% số chiều và nhanh hơn 44%**.
10. **Tại sao Random Forest lại tăng độ chính xác sau Feature Selection còn Decision Tree thì giữ nguyên?**
    - *Trả lời:* Vì ở mỗi nút chia, Random Forest chỉ chọn ngẫu nhiên $\sqrt{p}$ đặc trưng. Khi 14/19 biến là nhiễu (~74%), nhiều cây con bị bốc trúng toàn biến vô nghĩa nên yếu đi; bỏ 14 biến nhiễu giúp mọi cây con đều chia trên 5 biến chất lượng cao. Còn Decision Tree luôn xét hết cả 19 biến ở mỗi nút nên tự bỏ qua biến nhiễu từ đầu.
11. **Phát hiện đa cộng tuyến `r = 0,99` giữa `actual_distance_miles` và `actual_duration_hours`, sao sau Feature Selection vẫn giữ cả hai? Và sao `idle_time_hours` có F-score chỉ `5,7` vẫn lọt Top 5?**
    - *Trả lời:* Nhóm giữ nguyên kết quả đồng thuận tự động Top 5 (`RFE#1`) để đảm bảo tính khách quan: với mô hình cây (**Decision Tree / Random Forest**), đa cộng tuyến không làm giảm độ chính xác (84,45%), còn với **Naive Bayes** chính đa cộng tuyến này giải thích vì sao Naive Bayes chỉ đạt 80,70%. Riêng `idle_time_hours`, ANOVA F-test chỉ đo tuyến tính đơn biến nên thấp (`5,7`), nhưng trong Random Forest/RFE nó tương tác phi tuyến với `idle_time_ratio` để tái tạo thông tin thời gian chạy nên đạt `RF Importance = 0,0109 > average_mpg = 0,0055`.
12. **Tại sao Classification cấm đưa `operating_profit` vì sợ Data Leakage, mà K-Means lại đưa vào? Và sao không chọn `k = 2` khi Silhouette cao hơn (`0,377` vs `0,284`)?**
    - *Trả lời:* K-Means là **phân tích mô tả / phân khúc lịch sử (*Descriptive Analytics*)** chia các chuyến đã thực hiện theo hiệu quả kinh doanh (tương tự mô hình RFM đưa Monetary vào phân cụm), khác hoàn toàn với **dự đoán (*Predictive Classification*)** nơi phải giấu biến tài chính để chống Data Leakage. Về $k = 3$: chọn $k = 2$ chỉ tách thô Ngắn/Dài làm mất nhóm trung gian chiếm 40,9% chuyến hàng; kết hợp điểm gãy Elbow (181.656 → 143.717) và tính ứng dụng quản trị, $k = 3$ tách rõ 3 phân khúc hành động riêng biệt.
13. **Tại sao không đưa `total_revenue` hay `fuel_gallons_used` vào làm đầu vào dự đoán `profit_level`?**
    - *Trả lời:* Vì `operating_profit = total_revenue - estimated_fuel_cost`. Đưa vào sẽ gây **Data Leakage (rò rỉ dữ liệu)**, cho Accuracy ~99–100% ảo nhưng vô dụng ngoài thực tế vì trước khi xe chạy ta chưa có hóa đơn cuối cùng.
14. **Tại sao Naive Bayes (80,70%) thấp hơn Random Forest (84,45%) và tại sao lớp `Medium` có F1 thấp nhất (~73–76%)?**
    - *Trả lời:* Naive Bayes giả định các đặc trưng độc lập nhau nhưng dữ liệu có đa cộng tuyến cực mạnh `r = 0,99` giữa `distance` và `duration` + quan hệ phi tuyến của `idle_time_ratio`. Còn lớp `Medium` nằm kẹp giữa 2 ranh giới cắt (`902 miles` và `1.681 miles`, thấy rõ trên Boxplot `06`) nên chịu chồng lấn ở cả 2 phía do đơn giá cước (`revenue_per_mile`) dao động từ \$1,37 đến \$5,55/mile, trong khi hai lớp cực trị `Low` và `High` gần như không bao giờ nhầm chéo (chỉ 1/16.413 chuyến).
