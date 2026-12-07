# PHẦN 3: QUÁ TRÌNH DATA MINING VÀ PHÂN TÍCH KẾT QUẢ (3.0 ĐIỂM)

## 3.1. Kết nối Warehouse Database (`Logistics_DW`) & Khám phá dữ liệu (EDA)

Toàn bộ quá trình khai phá dữ liệu được thực hiện **trực tiếp trên Kho dữ liệu `Logistics_DW` (SQL Server `.\SQLEXPRESS`)** đã xây dựng ở Phần 1–2, không dùng dữ liệu CSV thô:

1. **Tạo View khai phá dữ liệu (`dbo.vw_Logistics_Mining`):** Kết hợp bảng sự kiện `Fact_Deliveries` với 4 bảng chiều (`Dim_Customer`, `Dim_Driver`, `Dim_Truck`, `Dim_Time`), lọc bỏ 3.349 bản ghi thiếu khóa (khóa dummy `-1` hoặc `19000101`).
2. **Kết nối trực tiếp từ Python (`pyodbc` + `ODBC Driver 18 for SQL Server`):** Truy vấn `SELECT * FROM dbo.vw_Logistics_Mining` thu được **82.061 bản ghi sạch**, **27 cột**, **0 giá trị Null**.

![Ma trận tương quan Pearson](charts/01_correlation_heatmap.png)

### Cách đọc biểu đồ `01_correlation_heatmap.png` & Quy luật rút ra
- **Nhìn màu đỏ đậm (tương quan dương mạnh):**
  - `actual_distance_miles` ($r = 0{,}89$), `actual_duration_hours` ($r = 0{,}88$) và `fuel_gallons_used` ($r = 0{,}87$) tương quan rất mạnh với `operating_profit`.
  - `actual_distance_miles` và `actual_duration_hours` có tương quan gần tuyệt đối ($r = 0{,}99$) — thể hiện hiện tượng **đa cộng tuyến** (vận tốc xe tải ổn định ~57 dặm/giờ).
- **Nhìn màu xanh đậm (tương quan âm mạnh):**
  - `idle_time_ratio` tương quan âm mạnh với `actual_distance_miles` ($r = -0{,}75$) và `operating_profit` ($r = -0{,}68$).
- **Nhìn vùng xám nhạt ($r \approx 0{,}00$):**
  - `weight_lbs`, `pieces`, `truck_age`, `years_experience` gần như **không có tương quan tuyến tính** với lợi nhuận hay quãng đường.
- **Giải thích TẠI SAO `idle_time_hours` có $r = 0{,}01$ với quãng đường nhưng `idle_time_ratio` lại có $r = -0{,}75$?**
  - Vì thời gian chờ bốc dỡ tại kho (`idle_time_hours`) dao động quanh **7,0 giờ** gần như **độc lập với quãng đường** (xe đi 200 miles hay 2.500 miles đều chờ xếp dỡ ở kho tương tự nhau). Khi chia cho tổng thời gian chuyến ($\text{idle\_time\_ratio} = \frac{T_{\text{idle}}}{T_{\text{drive}} + T_{\text{idle}}}$), chuyến càng ngắn thì tỷ trọng thời gian chờ càng phình to.

---

## 3.2. Áp dụng Thuật toán Feature Selection (Chọn lọc đặc trưng)

### 3.2.1. Thiết lập tập ứng viên & Chống rò rỉ dữ liệu (Data Leakage)

- **Biến mục tiêu (`profit_level`):** Chia `operating_profit` thành 3 lớp cân bằng theo phân vị 33% – 66%:
  - **Low:** $\le \$1.555{,}89$ (27.354 chuyến)
  - **Medium:** $(\$1.555{,}89;\; \$3.198{,}07]$ (27.353 chuyến)
  - **High:** $> \$3.198{,}07$ (27.354 chuyến)
- **Chống Data Leakage:** Chủ động loại bỏ các cột tài chính trực tiếp tính ra `operating_profit` (`total_revenue`, `revenue_per_mile`, `revenue_per_hour`, `fuel_gallons_used`), giữ lại toàn bộ **19 đặc trưng vận hành & thuộc tính Dimension** (13 biến số + 6 biến phân loại mã hóa bằng `LabelEncoder`).
- **Chia Train/Test (80/20, `stratify=y`):** Train = **65.648** dòng, Test = **16.413** dòng. Toàn bộ bước Feature Selection chỉ `fit` trên tập **Train** để không rò rỉ thông tin từ tập Test.

### 3.2.2. Kết hợp 3 họ thuật toán Feature Selection (Filter + Wrapper + Embedded)

Nhóm cài đặt đồng thời **4 thước đo thuộc cả 3 họ thuật toán Feature Selection**:
1. **Filter 1 — ANOVA F-test (`SelectKBest(f_classif)`):** Đo mức độ khác biệt phương sai giữa 3 lớp `Low / Medium / High`.
2. **Filter 2 — Mutual Information (`mutual_info_classif`):** Đo lượng thông tin chia sẻ giữa đặc trưng và nhãn mục tiêu (bắt được cả quan hệ **phi tuyến**).
3. **Wrapper — RFE (`Recursive Feature Elimination` với `RandomForestClassifier`):** Loại bỏ đệ quy các đặc trưng yếu nhất cho đến khi giữ lại 5 đặc trưng tốt nhất (`RFE_Rank = 1`).
4. **Embedded — Random Forest Feature Importance:** Đánh giá đóng góp giảm độ bất thuần Gini của từng đặc trưng trong rừng 100 cây.

| Hạng | Đặc trưng (`Feature`) | ANOVA F-Score | Mutual Info | RF Importance | RFE Rank | Điểm đồng thuận | Quyết định |
| :-: | :--- | ---: | ---: | ---: | :-: | ---: | :---: |
| 1 | `actual_distance_miles` | **93.764,0** | **0,7383** | **0,5336** | **1** | **1,0000** | **Chọn** |
| 2 | `actual_duration_hours` | **85.849,9** | **0,6592** | **0,3334** | **1** | **0,8111** | **Chọn** |
| 3 | `idle_time_ratio` | **29.381,0** | **0,3624** | **0,1047** | **1** | **0,3335** | **Chọn** |
| 4 | `idle_time_hours` | **5,7** | **0,0043** | **0,0109** | **1** | **0,0088** | **Chọn** |
| 5 | `average_mpg` | **55,2** | **0,0019** | **0,0055** | **1** | **0,0045** | **Chọn** |
| 6–19 | 14 biến còn lại (`credit_terms_days`, `weight_lbs`, `pieces`, `years_experience`, `month_number`, `truck_make`, `revenue_tier`, `customer_type`, `truck_age`, `quarter`, `booking_type`, `load_type`, `experience_group`, `is_weekend`) | 0,0 – 3,3 | 0,0000 – 0,0063 | 0,0003 – 0,0027 | 2 – 8 | $\le 0{,}0033$ | **Loại bỏ** |

![Kết quả Feature Selection](charts/02_feature_selection_scores.png)

### Cách đọc biểu đồ `02_feature_selection_scores.png` & Giải thích TẠI SAO
- **Sự đồng thuận tuyệt đối giữa 3 cột biểu đồ:** Cả 3 phương pháp (ANOVA F, Mutual Info, RF + RFE) đều tách bạch rõ giữa **5 thanh màu xanh lá** (đều đạt `RFE#1`) và **14 thanh màu xám** gần như bằng 0.
- **Giải thích TẠI SAO 5 biến được chọn lại quyết định lợi nhuận?**
  - Trong vận tải đường bộ nguyên xe (FTL), doanh thu tính theo **quãng đường (`actual_distance_miles`)**, chi phí nhiên liệu phụ thuộc trực tiếp vào **quãng đường** và **hiệu suất tiêu hao (`average_mpg`)**, còn hiệu quả sử dụng xe phụ thuộc vào **thời gian chạy (`actual_duration_hours`)** và **tỷ lệ thời gian chờ (`idle_time_ratio`, `idle_time_hours`)**.
- **Giải thích TẠI SAO 14 biến kia bị loại bỏ?**
  - `weight_lbs`, `pieces` không quyết định mức lợi nhuận chuyến vì cước nguyên xe ký theo chặng/dặm chứ không tính theo hàng lẻ.
  - `truck_age`, `truck_make`, `years_experience`, `is_weekend`, `quarter` phân bố đồng đều trên mọi cự ly chuyến nên không phân tách được giữa `Low` và `High`.
  - `customer_type` và `revenue_tier` chỉ khác nhau về *số lượng chuyến theo năm*, còn trên từng chuyến đơn lẻ đơn giá cước/dặm tương đương nhau.

---

### 3.2.3. Chứng minh thực nghiệm: Hiệu quả Trước vs Sau Feature Selection (100% Eager Learners)

Nhóm sử dụng **3 thuật toán học tích cực (*eager learners*)** thuộc 3 họ khác nhau (**Cây đơn – Decision Tree**, **Tổ hợp rừng cây – Random Forest**, và **Xác suất Bayes – Gaussian Naive Bayes**) để đánh giá tác động của Feature Selection:

| Kịch bản | Thuật toán | Số đặc trưng | Accuracy | Macro Precision | Macro Recall | Macro F1 | Thời gian (s) |
| :--- | :--- | :-: | ---: | ---: | ---: | ---: | ---: |
| Trước FS | Decision Tree (`max_depth=5`) | 19 | 83,01% | 83,49% | 83,01% | 82,94% | 0,21s |
| **Sau FS** | **Decision Tree (`max_depth=5`)** | **5** | **83,01%** | **83,49%** | **83,01%** | **82,94%** | **0,12s (-44%)** |
| Trước FS | Random Forest (`depth=18`) | 19 | 83,38% | 83,23% | 83,38% | 82,98% | 1,29s |
| **Sau FS** | **Random Forest (`depth=14`)** | **5** | **84,45% (+1,07%)** | **84,37%** | **84,45%** | **84,36% (+1,38%)** | **0,89s (-31%)** |
| Trước FS | Gaussian Naive Bayes | 19 | 80,10% | 79,57% | 80,10% | 79,66% | 0,059s |
| **Sau FS** | **Gaussian Naive Bayes** | **5** | **80,70% (+0,60%)** | **80,25%** | **80,70%** | **80,31% (+0,65%)** | **0,041s (-31%)** |

![Hiệu quả Feature Selection Trước vs Sau](charts/03_feature_selection_before_after.png)

### Cách đọc biểu đồ `03_feature_selection_before_after.png` & Giải thích TẠI SAO
- **Nhìn biểu đồ trái (Cột xám Trước FS vs Cột xanh Sau FS):**
  - **Random Forest** đạt hiệu năng cao nhất toàn hệ thống với **84,45% Accuracy (+1,07%)**, **84,36% Macro F1 (+1,38%)** và **giảm 31% thời gian huấn luyện**.
  - **Gaussian Naive Bayes** tăng **+0,60% Accuracy** (80,10% → 80,70%) và **giảm 31% thời gian chạy**.
  - **Decision Tree** giữ vững **83,01%** dù đã cắt **74% số đặc trưng** (19 → 5) và chạy nhanh hơn **44%**.
- **Nhìn biểu đồ phải (Đường cong Random Forest theo `max_depth`):**
  - Đường xanh đậm (**Sau FS**) nằm **cao hơn hoàn toàn** đường xám đứt nét (**Trước FS**) ở mọi độ sâu. Đặc biệt tại `max_depth = 10`, độ chính xác tăng vọt **+1,48%** (`84,45%` vs `82,97%`) và đạt bão hòa sớm (không cần cây quá sâu `depth = 18` như trước FS → giảm hẳn nguy cơ Overfitting!).
- **Giải thích TẠI SAO Random Forest và Naive Bayes lại cải thiện rõ rệt sau Feature Selection?**
  - **Với Random Forest:** Ở mỗi nút chia, Random Forest chỉ chọn ngẫu nhiên một tập con đặc trưng ($\sqrt{p}$). Khi giữ 14 biến nhiễu trong tổng số 19 biến (~74% là nhiễu!), rất nhiều nút chia bị bốc phải toàn biến vô nghĩa (`truck_age`, `is_weekend`, `pieces`...), làm yếu các cây con. Sau khi loại 14 biến nhiễu, mọi cây con đều được chia trên 5 đặc trưng cốt lõi nên chất lượng rừng cây tăng mạnh và hội tụ sớm ở độ sâu thấp hơn.
  - **Với Gaussian Naive Bayes:** Mô hình nhân tích xác suất có điều kiện của từng đặc trưng; khi loại bỏ 14 biến nhiễu, xác suất hậu nghiệm không còn bị loãng bởi các biến không có thông tin phân lớp.
  - **Với Decision Tree:** Cây đơn luôn duyệt toàn bộ đặc trưng ở mỗi nút nên tự bỏ qua biến nhiễu; Feature Selection giúp giảm 44% thời gian huấn luyện và đơn giản hóa pipeline đầu vào.

---

## 3.3. Thuật toán 1: K-Means Clustering (Phân cụm chuyến vận tải)

### 3.3.1. Chọn đặc trưng sau Feature Selection & Xác định số cụm $k$

- **Đặc trưng phân cụm (4 biến cốt lõi, đã loại bỏ `weight_lbs` do Feature Selection xác nhận là biến nhiễu):** `actual_distance_miles`, `operating_profit`, `idle_time_ratio`, `average_mpg` (chuẩn hóa bằng `StandardScaler`).
- **Chọn số cụm $k = 3$:** Trên biểu đồ Elbow (`04_kmeans_elbow_silhouette.png`), Inertia giảm mạnh từ $k=2$ (181.656) xuống $k=3$ (143.717), sau đó độ dốc giảm chậm dần. Tuy $k=2$ có Silhouette cao nhất (0,377) nhưng chỉ chia thô thành 2 nhóm (Ngắn / Dài); chọn **$k = 3$** (Silhouette = 0,284) tách rõ **3 phân khúc vận hành có ý nghĩa quản trị** (Ngắn/kém hiệu quả – Tầm trung/ổn định – Đường dài/sinh lời cao), đồng nhất với 3 phân khúc `Low / Medium / High`.

![Elbow và Silhouette của K-Means](charts/04_kmeans_elbow_silhouette.png)

### 3.3.2. Hồ sơ các cụm & Phân tích quy luật nghiệp vụ

| Cụm | Phân khúc nghiệp vụ | Số chuyến | % Chuyến | Quãng đường TB (miles) | Thời gian chạy (giờ) | Thời gian chờ (giờ) | Tỷ lệ chờ (`idle_ratio`) | Lợi nhuận TB (USD) | Tổng lợi nhuận ($M) | % Tổng lợi nhuận |
| :--- | :--- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **Cụm 0** | Chuyến ngắn – Chờ lâu – Lợi nhuận thấp | 16.763 | 20,43% | 479,10 | 8,30 | **8,52** | **54%** | \$871,41 | \$14,61M | **6,74%** |
| **Cụm 1** | Chuyến tầm trung – Vận hành ổn định | 33.574 | 40,91% | 1.085,27 | 19,01 | 6,35 | 25% | \$1.946,28 | \$65,34M | 30,14% |
| **Cụm 2** | Chuyến đường dài – Lợi nhuận cao | 31.724 | 38,66% | 2.296,61 | 40,18 | 6,91 | **15%** | **\$4.313,82** | **\$136,85M** | **63,12%** |

![Kết quả Phân cụm K-Means](charts/05_kmeans_clusters.png)

### Cách đọc biểu đồ `05_kmeans_clusters.png` & Quy luật tìm được
- **Biểu đồ 1 (Scatter Quãng đường vs Lợi nhuận):** 3 cụm tách thành 3 vùng màu liên tục đi lên từ góc dưới trái (đỏ – Cụm 0) → giữa (cam – Cụm 1) → góc trên phải (xanh lá – Cụm 2). Độ phân tán theo chiều dọc tăng dần theo quãng đường do chênh lệch đơn giá cước (`revenue_per_mile`) được khuếch đại trên tuyến dài.
- **Biểu đồ 2 (Z-score trung bình):** Cột **Tỷ lệ chờ** của Cụm 0 dựng vọt lên **+1,58 độ lệch chuẩn**, trong khi **Quãng đường** và **Lợi nhuận** đều âm dưới -1,0. Ngược lại, Cụm 2 có **Quãng đường (+1,08)** và **Lợi nhuận (+1,02)** cao vượt trội, còn **Tỷ lệ chờ (-0,72)** thấp nhất. Đặc biệt, cột **MPG** xấp xỉ 0 ở cả 3 cụm cho thấy đội xe tiết kiệm nhiên liệu đang bị phân bổ **ngẫu nhiên**, chưa ưu tiên cho tuyến đường dài!
- **Biểu đồ 3 (Hiệu ứng tập trung lợi nhuận):**
  - **Cụm 2** chiếm **38,7%** số chuyến nhưng tạo ra **63,1% tổng lợi nhuận** (\$136,85 triệu).
  - **Cụm 0** tốn **20,4%** số chuyến nhưng chỉ mang về **6,7% tổng lợi nhuận** (\$14,61 triệu).

![Phân tích quy luật dữ liệu và giải thích nguyên nhân](charts/06_business_patterns_why.png)

### Cách đọc biểu đồ `06_business_patterns_why.png` — Giải thích "TẠI SAO?"
- **Biểu đồ trái (Đường cong hyperbol phi tuyến: Quãng đường vs Tỷ lệ chờ):**
  - *Quy luật:* Các điểm đỏ (Cụm 0) tụ tập ở quãng đường < 800 miles với tỷ lệ chờ vọt lên **50%–89%** (vượt ngưỡng cảnh báo 50%). Qua 1.500 miles (Cụm 2), tỷ lệ chờ giảm cong xuống còn **10%–20%**.
  - *Giải thích TẠI SAO:* Thời gian chờ xếp dỡ tại kho (`idle_time_hours`) là **chi phí thời gian cố định** (~6–8 giờ/chuyến), không đổi theo quãng đường. Ở Cụm 0, xe chạy chỉ **8,30 giờ** nhưng nằm chờ tới **8,52 giờ** → hơn một nửa thời gian vận hành bị lãng phí tại bãi! Ở Cụm 2, 6,91 giờ chờ được trải đều trên 40,18 giờ chạy nên tỷ lệ chờ giảm xuống chỉ còn 15%.
- **Biểu đồ phải (Boxplot Quãng đường theo 3 lớp `Low / Medium / High`):**
  - *Quy luật:* 3 hộp phân phối nằm ở 3 tầng độ cao rõ rệt, với 2 đường nét đứt chính là **2 ngưỡng cắt gốc của Cây quyết định (`902,5 miles` và `1.681,5 miles`)**.
  - *Giải thích TẠI SAO mô hình phân lớp đạt ~83–84,5% chứ không phải 100%:* Hộp `Low` và `High` hoàn toàn **tách biệt** (hầu như không bao giờ nhầm chéo), nhưng râu của `Medium` giao nhẹ với `Low` (600–1.000 miles) và `High` (1.200–2.400 miles) vì đơn giá cước thực tế (`revenue_per_mile`) dao động từ \$1,37 đến \$5,55/mile tùy hợp đồng.

---

## 3.4. Thuật toán 2, 3 & 4: Phân lớp mức lợi nhuận (Decision Tree, Random Forest & Gaussian Naive Bayes)

![Sơ đồ Cây quyết định sau Feature Selection](charts/07_decision_tree_rules.png)
![So sánh Confusion Matrix sau Feature Selection](charts/08_confusion_matrices_3models.png)

### Cách đọc biểu đồ `07_decision_tree_rules.png` & `08_confusion_matrices_3models.png`
1. **Đọc luật IF-THEN trực tiếp từ Cây quyết định (`07_decision_tree_rules.png`):**
   - **Nút gốc:** `actual_distance_miles <= 902.5` (Gini = 0,667).
   - **Nhánh trái ($\le 902{,}5$):** Nếu $\le 598{,}5$ miles → gần như 100% thuộc lớp **Low** (15.238/15.318 mẫu, Gini = 0,01). Ở vùng cận biên `706.5 – 730.5 miles`, cây xét thêm `average_mpg <= 6.915` vì hiệu suất nhiên liệu quyết định biên lợi nhuận.
   - **Nhánh giữa (`902.5 – 1681.5 miles`):** Phần lớn thuộc lớp **Medium**.
   - **Nhánh phải (`> 1681.5 miles`):** Phần lớn thuộc lớp **High** (trên 2.177,5 miles đạt 88,5% tinh khiết lớp `High`).
2. **Đọc Ma trận nhầm lẫn 3 mô hình (`08_confusion_matrices_3models.png`):**
   - **Random Forest (`84,45%` Accuracy, `84,36%` Macro F1) xuất sắc nhất:** Đoán đúng **5.055 Low**, **4.027 Medium**, **4.779 High**; đặc biệt cải thiện rõ lớp khó nhất là **`Medium`** (F1 đạt **75,95%**, vượt +2,64% so với Decision Tree và +6,81% so với Naive Bayes) nhờ cơ chế kết hợp 100 cây con nắm bắt tốt tương tác giữa `distance`, `duration`, `idle_time_ratio` và `average_mpg`.
   - **Decision Tree (`83,01%` Accuracy, `82,94%` Macro F1):** Trực quan nhất, dễ rút luật kinh doanh rõ ràng cho bộ phận điều phối, Precision lớp `Low` cao nhất (**95,56%**) và Recall lớp `High` cao nhất (**91,77%**).
   - **Gaussian Naive Bayes (`80,70%` Accuracy, `80,31%` Macro F1):** Huấn luyện siêu nhanh (`0,04s`) và có Recall lớp `Low` cao nhất (**95,03%** — ít bỏ sót đơn sinh lời thấp), nhưng thấp hơn 2 mô hình cây vì giả định độc lập tuyến tính giữa `distance` và `duration` (thực tế $r = 0{,}99$) bị vi phạm.
   - **Điểm chung cực ấn tượng:** Cả 3 mô hình gần như **không bao giờ nhầm chéo giữa `Low` và `High`** (Decision Tree và Random Forest chỉ sai đúng **1/16.413** mẫu ở 2 góc chéo cực trị!).

---

## 3.5. Đề xuất giải pháp quản trị & Bộ câu hỏi phản biện khi bảo vệ

### Đề xuất giải pháp cho doanh nghiệp Logistics
1. **Tối ưu lịch bốc dỡ (*Dock Scheduling*) cho Cụm 0:** Kéo giảm `idle_time_hours` tại kho từ 8,52 giờ xuống dưới 4 giờ cho các tuyến ngắn (< 800 miles) để hạ `idle_time_ratio` từ 54% xuống ~30%, giải phóng công suất đội xe.
2. **Tái phân bổ đội xe tiết kiệm nhiên liệu (`average_mpg >= 6.9`) cho Cụm 2:** Biểu đồ Z-score (`05_kmeans_clusters.png`) chỉ ra MPG hiện đang phân bổ ngẫu nhiên (`Z ≈ 0` ở cả 3 cụm). Ưu tiên xe tiết kiệm nhiên liệu cho tuyến > 1.680 miles (đóng góp 63,1% lợi nhuận) sẽ khuếch đại biên lợi nhuận toàn đội xe.
3. **Ứng dụng cặp mô hình Decision Tree + Random Forest trong điều phối & báo giá:** Dùng **Random Forest (84,45%)** để chấm điểm dự đoán tự động mức lợi nhuận khi tiếp nhận đơn hàng mới, kết hợp bộ luật **Decision Tree (83,01%)** để áp phụ phí chặng ngắn (*short-haul surcharge*) hoặc ghép tuyến cho các đơn dưới 902 miles.

### Bộ câu hỏi giảng viên hay hỏi & Gợi ý trả lời ngắn gọn (dành cho 2 thành viên nhóm)
1. **Hỏi: *Tại sao phải chạy Feature Selection? Nó cải thiện mô hình của em cụ thể ra sao?***
   - *Trả lời:* Dữ liệu Star Schema có 19 biến đầu vào, trong đó 14 biến là nhiễu (`truck_age`, `pieces`, `is_weekend`...). Cả 3 họ thuật toán Feature Selection (Filter ANOVA/MI + Wrapper RFE + Embedded RF) đều đồng thuận giữ lại đúng 5 biến cốt lõi. Sau khi loại 14 biến nhiễu: **Random Forest tăng từ 83,38% lên 84,45% (+1,07%), giảm 31% thời gian chạy và giảm độ sâu cây từ 18 xuống 10–14** (tránh Overfit); **Naive Bayes tăng +0,60% và nhanh hơn 31%**; **Decision Tree giữ nguyên 83,01% nhưng nhanh hơn 44%**.
2. **Hỏi: *Tại sao Random Forest lại tăng độ chính xác sau khi bỏ bớt đặc trưng, trong khi Decision Tree thì giữ nguyên?***
   - *Trả lời:* Vì ở mỗi nút chia, Random Forest chỉ bốc ngẫu nhiên $\sqrt{p}$ đặc trưng. Khi 14/19 biến là nhiễu, nhiều cây con bị ép chia bằng biến nhiễu nên yếu đi; bỏ 14 biến nhiễu đi giúp mọi cây con đều chia trên 5 đặc trưng chất lượng cao. Còn Decision Tree luôn duyệt toàn bộ 19 biến ở mọi nút nên tự bỏ qua biến nhiễu ngay từ đầu.
3. **Hỏi: *Tại sao Naive Bayes (80,70%) thấp hơn Decision Tree (83,01%) và Random Forest (84,45%)?***
   - *Trả lời:* Vì Naive Bayes giả định các đặc trưng độc lập có điều kiện với nhau, nhưng từ Ma trận tương quan (`01_correlation_heatmap.png`) ta thấy `actual_distance_miles` và `actual_duration_hours` có đa cộng tuyến cực mạnh ($r = 0{,}99$), và `idle_time_ratio` phụ thuộc phi tuyến vào quãng đường (`06_business_patterns_why.png`), làm vi phạm giả định của Naive Bayes; trong khi các mô hình cây xử lý rất tốt quan hệ phi tuyến và đa cộng tuyến.
4. **Hỏi: *Tại sao không đưa `total_revenue` hay `fuel_gallons_used` vào làm biến đầu vào phân lớp?***
   - *Trả lời:* Vì `operating_profit = total_revenue - estimated_fuel_cost`. Đưa vào sẽ gây **Data Leakage (rò rỉ dữ liệu)**, vô nghĩa trong thực tế vì trước khi chạy chuyến ta chưa có hóa đơn cuối cùng; mô hình cần dự đoán chỉ từ các biến vận hành.
