# PHẦN 1: MÔ TẢ CHỦ ĐỀ, NGUỒN DỮ LIỆU GỐC VÀ QUÁ TRÌNH SSIS (2.0 ĐIỂM)

> Tài liệu này trình bày **Phần 1** theo đúng cấu trúc **bảng liệt kê chuẩn Seminar** (tương đương mẫu báo cáo chủ đề & nguồn dữ liệu của môn IS217 – Kho dữ liệu & OLAP), kèm hướng dẫn chi tiết quá trình SSIS và danh sách 8 ảnh cần chụp.

---

## 1.1. Mô tả chủ đề và nguồn dữ liệu gốc (Dạng bảng liệt kê chuẩn Seminar)

### Bảng 1.1: Tổng quan đề tài và nguồn dữ liệu gốc

| Tiêu chí | Nội dung chi tiết |
| :--- | :--- |
| **Tên đề tài** | Xây dựng Kho dữ liệu, phân tích đa chiều OLAP và khai phá dữ liệu cho hệ thống **Vận tải Logistics đường bộ (*Logistics Data Warehouse*)** |
| **Lĩnh vực nghiệp vụ** | Quản trị vận tải đường bộ nguyên xe (*Full Truckload – FTL*), điều phối đội xe, tài xế, kho bãi và tối ưu hóa lợi nhuận vận hành |
| **Nguồn dữ liệu gốc** | Bộ dữ liệu **Logistics Operations Database** (`DatasetIS217/`, định dạng phẳng `.csv` xuất từ hệ thống OLTP vận tải) |
| **Giai đoạn thời gian** | 03 năm liên tục: **01/01/2022 – 31/12/2024** (1.096 ngày vận hành) |
| **Quy mô dữ liệu nguồn** | **14 bảng dữ liệu** (tổng cộng hơn **550.000 bản ghi** giao dịch, sự kiện giao nhận, nhiên liệu và bảo trì) |
| **Phạm vi đưa vào DW** | Tích hợp các bảng nghiệp vụ cốt lõi xoay quanh chuyến giao hàng (`loads`, `trips`, `customers`, `drivers`, `trucks`, `facilities`, `delivery_events`) tạo thành **Star Schema gồm 1 bảng Fact (85.410 chuyến) và 5 bảng Dimension** |
| **Hệ quản trị & Công cụ** | Python (tiền xử lý ETL) → **SQL Server Integration Services (SSIS)** → **SQL Server (`Logistics_DW`)** → **SSAS Multidimensional (`Logistics_Cube`)** → **Excel, Power BI & Python Data Mining** |

---

### Bảng 1.2: Danh mục chi tiết 14 bảng dữ liệu nguồn (`DatasetIS217/*.csv`)

| STT | Tên file nguồn | Khóa chính (PK) | Khóa ngoại (FK) | Số dòng | Số cột | Mô tả nghiệp vụ | Vai trò trong DW |
| :-: | :--- | :--- | :--- | ---: | :-: | :--- | :--- |
| 1 | `loads.csv` | `load_id` | `customer_id`, `route_id` | 85.410 | 12 | Thông tin đơn hàng vận chuyển (khối lượng, số kiện, doanh thu cước, phụ phí nhiên liệu, phí phát sinh, loại đặt hàng) | **Nguồn tạo `Fact_Deliveries`** |
| 2 | `trips.csv` | `trip_id` | `load_id`, `driver_id`, `truck_id`, `trailer_id` | 85.410 | 12 | Nhật ký thực hiện chuyến đi thực tế (ngày xuất phát, quãng đường, thời gian chạy, thời gian chờ, nhiên liệu tiêu thụ, MPG) | **Nguồn tạo `Fact_Deliveries` & `Dim_Time`** |
| 3 | `customers.csv` | `customer_id` | — | 200 | 8 | Hồ sơ khách hàng doanh nghiệp (tên, loại hợp đồng Contract/Dedicated/Spot, nhóm hàng chính, hạn mức công nợ, tiềm năng doanh thu) | **Nguồn tạo `Dim_Customer`** |
| 4 | `drivers.csv` | `driver_id` | — | 150 | 12 | Hồ sơ tài xế (họ tên, bang cấp bằng, hạng bằng CDL, trạm quản lý, trạng thái làm việc, số năm kinh nghiệm) | **Nguồn tạo `Dim_Driver`** |
| 5 | `trucks.csv` | `truck_id` | — | 120 | 11 | Danh mục xe đầu kéo (mã xe, hãng sản xuất, năm sản xuất, dung tích bình nhiên liệu, trạng thái, trạm quản lý) | **Nguồn tạo `Dim_Truck`** |
| 6 | `facilities.csv` | `facility_id` | — | 50 | 9 | Hệ thống kho bãi, trạm trung chuyển (tên, loại kho Cross-Dock/Warehouse/Terminal, thành phố, bang, số cửa bốc dỡ) | **Nguồn tạo `Dim_Facility`** |
| 7 | `delivery_events.csv` | `event_id` | `load_id`, `trip_id`, `facility_id` | 170.820 | 11 | Sự kiện lấy hàng (Pickup) và giao hàng (Delivery) gắn chuyến hàng với cơ sở kho bãi (`facility_id`), thời gian lưu kho | **Ánh xạ `facility_key` cho Fact** |
| 8 | `routes.csv` | `route_id` | — | 58 | 9 | Tuyến vận tải chuẩn (điểm đi – điểm đến, cự ly chuẩn, khung giá cước) | Tham khảo nghiệp vụ tuyến |
| 9 | `trailers.csv` | `trailer_id` | — | 180 | 9 | Danh mục rơ-moóc kéo theo (loại rơ-moóc, tình trạng) | Lưu vết mã `trailer_id` trong Fact |
| 10 | `fuel_purchases.csv` | `fuel_purchase_id` | `trip_id`, `truck_id`, `driver_id` | 196.442 | 11 | Giao dịch đổ nhiên liệu dọc đường (số gallon, đơn giá, vị trí trạm) | Tham khảo đơn giá nhiên liệu TB ($3,85/gal) |
| 11 | `maintenance_records.csv` | `maintenance_id` | `truck_id` | 2.920 | 12 | Lịch sử bảo dưỡng, sửa chữa xe và thời gian ngừng hoạt động | Mở rộng phân tích bảo trì |
| 12 | `safety_incidents.csv` | `incident_id` | `trip_id`, `truck_id`, `driver_id` | 170 | 15 | Sự cố an toàn giao thông, vi phạm và thiệt hại | Mở rộng phân tích an toàn |
| 13 | `driver_monthly_metrics.csv` | `(driver_id, month)` | `driver_id` | 4.464 | 9 | Bảng tổng hợp hiệu suất tài xế theo tháng (đã aggregate sẵn) | Không nạp trùng (DW tự tổng hợp từ Fact) |
| 14 | `truck_utilization_metrics.csv` | `(truck_id, month)` | `truck_id` | 3.312 | 10 | Bảng tổng hợp hiệu suất sử dụng xe theo tháng (đã aggregate sẵn) | Không nạp trùng (DW tự tổng hợp từ Fact) |

---

### Bảng 1.3: Mục tiêu & Bài toán phân tích nghiệp vụ cần giải quyết

| STT | Nhóm bài toán phân tích | Câu hỏi quản trị trọng tâm |
| :-: | :--- | :--- |
| 1 | **Phân tích doanh thu & lợi nhuận theo thời gian** | Doanh thu, lợi nhuận và sản lượng giao hàng biến động ra sao theo Năm, Quý, Tháng (2022–2024)? |
| 2 | **Phân tích khách hàng & mặt hàng** | Nhóm khách hàng nào (`Contract`, `Dedicated`, `Spot`, hạng `VIP`) và nhóm hàng hóa nào (`Automotive`, `Food/Beverage`, `Retail`...) đóng góp doanh thu lớn nhất? |
| 3 | **Phân tích hiệu suất đội xe & tài xế** | Hãng xe tải nào (`Volvo`, `International`, `Peterbilt`...) và nhóm kinh nghiệm tài xế nào (`Junior`, `Mid-Level`, `Senior`) mang lại hiệu quả cao nhất? |
| 4 | **Phân tích mạng lưới kho bãi địa lý** | Những bang (`State`) và loại kho bãi (`Cross-Dock`, `Distribution Center`, `Terminal`, `Warehouse`) nào tạo lợi nhuận > 10 triệu USD? |
| 5 | **Khai phá dữ liệu (Data Mining)** | Các yếu tố vận hành nào thực sự quyết định lợi nhuận chuyến hàng? Có thể phân cụm chuyến hàng để tìm điểm nghẽn chi phí/thời gian chờ và xây mô hình dự đoán mức lợi nhuận (`Low / Medium / High`) không? |

---

## 1.2. Thiết kế Kho dữ liệu Star Schema (`Logistics_DW`)

Áp dụng mô hình hóa đa chiều theo chuẩn **Kimball (Star Schema)** với độ chi tiết (**Grain**) là **1 dòng = 1 chuyến giao hàng hoàn chỉnh (`trip_id` / `load_id`)**.

### Bảng 1.4: Cấu trúc 6 bảng trong Kho dữ liệu `Logistics_DW`

| STT | Tên bảng | Loại bảng | Khóa chính (Surrogate Key) | Số dòng nạp vào SQL | Bản ghi Unknown (xử lý Null FK) | Thuộc tính / Phân cấp chính |
| :-: | :--- | :---: | :--- | ---: | :--- | :--- |
| 1 | `Fact_Deliveries` | **Fact** | `(date_key, customer_key, driver_key, truck_key, facility_key, trip_id)` | **85.410** | Gán FK về `-1` hoặc `19000101` khi thiếu thông tin | 5 khóa ngoại + 8 Degenerate Dims + 10 Base Measures + 6 Derived KPI Measures |
| 2 | `Dim_Time` | Dimension | `date_key` (INT `YYYYMMDD`) | **1.096** | `date_key = 19000101` *(khi thiếu ngày)* | `Calendar Hierarchy`: `Year → Quarter → Month Name → Full Date`; `Day Name`, `Is Weekend` |
| 3 | `Dim_Customer` | Dimension | `customer_key` | **200** | `customer_key = -1` *(khi thiếu KH)* | `Customer Hierarchy`: `Customer Type → Revenue Tier → Customer Name`; `Primary Freight Type` |
| 4 | `Dim_Driver` | Dimension | `driver_key` | **125** | `driver_key = -1` (*Unassigned / Third-Party*) | `Driver Hierarchy`: `Home Terminal → Experience Group → Driver Full Name`; `Employment Status` |
| 5 | `Dim_Truck` | Dimension | `truck_key` | **93** | `truck_key = -1` (*Third-Party Fleet*) | `Truck Hierarchy`: `Home Terminal → Fuel Type → Make → Model Year → Unit Number`; `Truck Age` |
| 6 | `Dim_Facility` | Dimension | `facility_key` | **50** | `facility_key = -1` *(khi thiếu kho)* | `Facility Geography`: `State → City → Facility Type → Facility Name`; `Dock Doors` |

*(Ghi chú: Do SSIS tách các bảng chiều trực tiếp từ `logistics_master.csv` qua thành phần `Sort (Remove duplicates)`, chỉ các đối tượng thực sự phát sinh chuyến giao hàng mới được nạp vào Kho dữ liệu — ví dụ 125 bản ghi `Dim_Driver` gồm 124 tài xế có chuyến + 1 bản ghi Unknown `-1`; 93 bản ghi `Dim_Truck` gồm 92 xe có chuyến + 1 bản ghi Unknown `-1`.)*

### Bảng 1.5: Các thuộc tính dẫn xuất & KPI tính toán thêm trong quá trình ETL

| Bảng đích | Cột mới tạo | Công thức / Quy tắc biến đổi | Ý nghĩa phân tích |
| :--- | :--- | :--- | :--- |
| `Fact_Deliveries` | `total_revenue` | `revenue + fuel_surcharge + accessorial_charges` | Tổng doanh thu thực thu của chuyến hàng (USD) |
| `Fact_Deliveries` | `estimated_fuel_cost` | `fuel_gallons_used * 3.85` | Chi phí nhiên liệu ước tính theo giá diesel TB ($3,85/gallon) |
| `Fact_Deliveries` | `operating_profit` | `total_revenue - estimated_fuel_cost` | Lợi nhuận vận hành ròng của chuyến hàng (USD) |
| `Fact_Deliveries` | `revenue_per_mile` | `total_revenue / actual_distance_miles` | Doanh thu trên mỗi dặm chạy (USD/mile) |
| `Fact_Deliveries` | `revenue_per_hour` | `total_revenue / actual_duration_hours` | Doanh thu trên mỗi giờ lăn bánh (USD/giờ) |
| `Fact_Deliveries` | `idle_time_ratio` | `idle_time_hours / (actual_duration_hours + idle_time_hours)` | Tỷ lệ thời gian chờ không tải trên tổng thời gian chuyến |
| `Dim_Customer` | `revenue_tier` | `>= 3M` → `VIP`; `1M–3M` → `Standard`; `< 1M` → `Small` | Phân hạng tiềm năng doanh thu khách hàng |
| `Dim_Driver` | `experience_group` | `< 5 năm` → `Junior`; `5–15 năm` → `Mid-Level`; `> 15 năm` → `Senior` | Phân nhóm thâm niên tài xế |
| `Dim_Truck` | `truck_age` | `2026 - model_year` | Tuổi đời phương tiện vận tải |

---

## 1.3. Mô tả chi tiết quá trình ETL và SSIS (`Logistics_SSIS_DW`)

Quy trình ETL được tổ chức theo kiến trúc **2 tầng rõ ràng**:
- **Tầng 1 — Tiền xử lý, làm sạch & tích hợp nguồn (`DatasetIS217/etl_pipeline.py`):** Đọc các bảng CSV gốc, làm sạch chuỗi (trim, chuẩn hóa chữ hoa/chữ thường, chuẩn hóa ngày `YYYY-MM-DD`), xử lý bản ghi thiếu khóa bằng **Unknown Member (`-1`)**, tính các chỉ số KPI dẫn xuất và hợp nhất thành bảng phẳng chuẩn hóa `DatasetIS217/processed_dw/logistics_master.csv` (**85.410 dòng × 83 cột**).
- **Tầng 2 — Điều phối & Nạp Kho dữ liệu bằng SSIS (`Logistics_SSIS_DW/Package.dtsx`):** Tự động làm sạch bảng đích, tách bảng chiều (khử trùng lặp) và nạp đồng thời vào 6 bảng của SQL Server Database `Logistics_DW`.

### Bảng 1.6: Chi tiết cấu trúc luồng xử lý trong SSIS (`Package.dtsx`)

| Tầng trong SSIS | Thành phần (Component) | Loại thành phần | Nhiệm vụ & Cấu hình chi tiết | Luồng dữ liệu / Đầu ra |
| :--- | :--- | :--- | :--- | :--- |
| **Connection Managers** | `FF_Master` | Flat File Connection | Trỏ tới file nguồn `DatasetIS217\processed_dw\logistics_master.csv` (UTF-8, dấu phẩy `,`, dòng đầu là Header) | 85.410 dòng, 83 cột |
| **Connection Managers** | `DW_Connections` | OLE DB Connection | Kết nối SQL Server `LOQ\SQLEXPRESS`, Database `Logistics_DW`, Windows Authentication (`SSPI`) | Đích nạp Star Schema |
| **Control Flow (Bước 1)** | `Execute SQL Task` | Execute SQL Task | Chạy lệnh `TRUNCATE TABLE` cho cả 6 bảng (`Fact_Deliveries`, `Dim_Customer`, `Dim_Driver`, `Dim_Truck`, `Dim_Facility`, `Dim_Time`) giúp package chạy lại nhiều lần không trùng dữ liệu | Làm sạch 6 bảng đích trước khi nạp |
| **Control Flow (Bước 2)** | `Data Flow Task` | Data Flow Task | Nối sau `Execute SQL Task` qua đường mũi tên xanh (*On Success*) để bắt đầu tách và nạp dữ liệu | Điều phối toàn bộ luồng nạp |
| **Data Flow — Extract** | `Flat File Source` | Flat File Source | Đọc toàn bộ 85.410 dòng từ `FF_Master` vào bộ nhớ đệm (pipeline buffer) | 85.410 dòng |
| **Data Flow — Split** | `Multicast` | Multicast | Nhân bản luồng dữ liệu đồng thời thành **6 nhánh song song** (5 nhánh Dimension + 1 nhánh Fact) | 6 × 85.410 dòng |
| **Data Flow — Transform** | `Sort_Customer`, `Sort_Driver`, `Sort_Facility`, `Sort_Time`, `Sort_Truck` | Sort *(Remove duplicates)* | Sắp xếp theo Surrogate Key của từng chiều và **tick `Remove rows with duplicate sort values`** để khử trùng lặp, chỉ giữ bản ghi duy nhất cho từng bảng Dimension | Customer: **200**<br>Driver: **125**<br>Facility: **50**<br>Time: **1.096**<br>Truck: **93** |
| **Data Flow — Load** | `Dim_Customer`, `Dim_Driver`, `Dim_Facility`, `Dim_Time`, `Dim_Truck`, `Fact_Deliveries` | OLE DB Destination | Ánh xạ cột (Column Mapping) và nạp vào 6 bảng tương ứng trong `Logistics_DW` (chế độ *Table or view – fast load*) | Đủ 6 bảng Star Schema trong SQL Server |

---

## 1.4. Hướng dẫn chụp 8 ảnh minh chứng cho Phần 1 (lưu vào `images/1_SSIS_ETL/`)

Để Phần 1 đầy đủ minh chứng đẹp ngang Phần 2 & Phần 3, bạn mở **`Logistics_SSIS_DW/Logistics_SSIS_DW.sln`** trong **Visual Studio** và **SSMS** để chụp lần lượt **8 ảnh** sau:

| STT | Tên file nên lưu trong `images/1_SSIS_ETL/` | Màn hình cần chụp |
| :-: | :--- | :--- |
| 1 | `01_Source_CSV_Files.png` | Thư mục `DatasetIS217/` trong File Explorer thấy đủ 14 file CSV nguồn và dung lượng. |
| 2 | `02_ControlFlow_Design.png` | Tab **Control Flow** của `Package.dtsx` (thấy `Execute SQL Task` nối mũi tên xanh xuống `Data Flow Task` + 2 Connection Managers ở khung dưới). |
| 3 | `03_ExecuteSQLTask_Truncate.png` | Mở đúp `Execute SQL Task` → chụp hộp thoại hiện câu lệnh `TRUNCATE TABLE` 6 bảng. |
| 4 | `04_DataFlow_Design.png` | Tab **Data Flow** của `Package.dtsx` (zoom vừa màn hình thấy rõ `Flat File Source` → `Multicast` → 5 nhánh `Sort` + 1 nhánh thẳng → 6 `OLE DB Destination`). |
| 5 | `05_Sort_RemoveDuplicates.png` | Mở đúp `Sort_Customer` (hoặc 1 thành phần `Sort` bất kỳ) → chụp rõ đã tick ô **`Remove rows with duplicate sort values`**. |
| 6 | `06_SSIS_Run_Success_ControlFlow.png` | Bấm **Start (`F5`)** chạy Package → chụp tab **Control Flow** khi cả 2 Task đều hiện **dấu tick xanh lá**. |
| 7 | `07_SSIS_Run_Success_DataFlow.png` | *(Lúc vừa chạy xong, chưa bấm Stop)* Chuyển sang tab **Data Flow** chụp thấy đủ **dấu tick xanh + số dòng chảy qua từng nhánh** (`85,410 rows` → `200`, `125`, `93`, `50`, `1,096`, `85,410`). |
| 8 | `08_SSMS_Verify_Logistics_DW.png` | Mở **SSMS** (kết nối `LOQ\SQLEXPRESS`), chạy câu SQL kiểm chứng bên dưới để thấy rõ 6 bảng và đúng số dòng trong `Logistics_DW`. |

### Câu SQL kiểm chứng chạy trong SSMS (để chụp ảnh `08_SSMS_Verify_Logistics_DW.png`)
```sql
USE Logistics_DW;
GO
SELECT 'Fact_Deliveries' AS TableName, COUNT(*) AS RowCount_Loaded FROM dbo.Fact_Deliveries
UNION ALL SELECT 'Dim_Time',     COUNT(*) FROM dbo.Dim_Time
UNION ALL SELECT 'Dim_Customer', COUNT(*) FROM dbo.Dim_Customer
UNION ALL SELECT 'Dim_Driver',   COUNT(*) FROM dbo.Dim_Driver
UNION ALL SELECT 'Dim_Truck',    COUNT(*) FROM dbo.Dim_Truck
UNION ALL SELECT 'Dim_Facility', COUNT(*) FROM dbo.Dim_Facility;
```
