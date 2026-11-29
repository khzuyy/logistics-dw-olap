# Đồ án Kho Dữ Liệu & OLAP (IS217) — Logistics Data Warehouse

Dự án xây dựng hệ thống **Kho dữ liệu (Data Warehouse)**, quy trình **ETL (Python & SSIS)**, khối đa chiều **OLAP Cube (SSAS Multidimensional)** và báo cáo trực quan **Power BI** cho bài toán phân tích vận tải Logistics.

---

## 1. Cấu trúc thư mục

```text
.
├── DatasetIS217/                 # Dữ liệu nguồn, script ETL Python & dữ liệu Star Schema
│   ├── *.csv                     # 14 bảng dữ liệu nguồn (customers, loads, trips, delivery_events, ...)
│   ├── DATABASE_SCHEMA.txt       # Mô tả lược đồ CSDL nguồn & các use case phân tích
│   ├── etl_pipeline.py           # Pipeline Python làm sạch & chuẩn hóa Star Schema
│   ├── verify_dw.py              # Script kiểm tra chất lượng dữ liệu sau ETL
│   └── processed_dw/             # Dữ liệu đầu ra Star Schema (5 Dim, 1 Fact, master CSV, SQLite DB)
├── Logistics_SSIS_DW/            # Project SSIS nạp dữ liệu vào SQL Server (Logistics_DW)
├── Logistics_SSAS_DW/            # Project SSAS Multidimensional (Logistics_Cube) & script deploy
└── Logistics_Report.pbix         # Báo cáo Dashboard Power BI
```

---

## 2. Lược đồ Kho Dữ Liệu (Star Schema)

* **Fact Table:** `Fact_Deliveries`
* **Dimension Tables:**
  * `Dim_Time`
  * `Dim_Customer`
  * `Dim_Driver`
  * `Dim_Truck`
  * `Dim_Facility`
* **Các Measures chính trên SSAS Cube (`Logistics_Cube`):**
  * `Weight Lbs`, `Pieces`, `Revenue`, `Fuel Surcharge`, `Accessorial Charges`
  * `Actual Distance Miles`, `Actual Duration Hours`, `Fuel Gallons Used`, `Idle Time Hours`, `Average Mpg`
  * `Total Revenue`, `Revenue Per Mile`, `Estimated Fuel Cost`, `Operating Profit`

---

## 3. Hướng dẫn cài đặt & chạy trên máy mới

### Yêu cầu môi trường
* **SQL Server** + **SSIS** + **SSAS (Multidimensional Mode)**
* **Visual Studio** (có cài SSIS & SSAS extensions / SSDT)
* **Power BI Desktop**
* **Python 3.x** với `pandas`, `numpy` (nếu cần chạy lại `etl_pipeline.py`)

### Bước 1: Tạo Database trống trên SQL Server
Tạo database tên **`Logistics_DW`** trên SQL Server instance của máy bạn.

### Bước 2: Cập nhật Connection String theo máy của bạn
Các file sau đang lưu đường dẫn/tên server của máy gốc (`LOQ\SQLEXPRESS`), cần đổi lại cho khớp máy bạn:
1. **SSIS (`Logistics_SSIS_DW/Logistics_SSIS_DW/Package.dtsx`):**
   * Đổi `Data Source=LOQ\SQLEXPRESS` thành tên SQL Server instance của máy bạn (`Initial Catalog=Logistics_DW`).
   * Đổi đường dẫn Flat File Connection trỏ tới file `DatasetIS217\processed_dw\logistics_master.csv` trên máy bạn.
2. **SSAS (`Logistics_SSAS_DW/Logistics_SSAS_DW/DS_Logistics_DW.ds`):**
   * Đổi `Data Source=LOQ\SQLEXPRESS` thành tên SQL Server instance của máy bạn.
3. **Power BI (`Logistics_Report.pbix`):**
   * Vào *Transform data → Data source settings* để trỏ lại nguồn dữ liệu sang SQL Server / SSAS trên máy bạn.

### Bước 3: Thứ tự chạy Pipeline
1. *(Tùy chọn - dữ liệu sạch đã có sẵn trong `DatasetIS217/processed_dw/`)* Chạy lại ETL Python:
   ```bash
   cd DatasetIS217
   python etl_pipeline.py
   python verify_dw.py
   ```
2. Mở `Logistics_SSIS_DW/Logistics_SSIS_DW.sln` bằng Visual Studio → chạy `Package.dtsx` để nạp dữ liệu vào database `Logistics_DW`.
3. Mở `Logistics_SSAS_DW/Logistics_SSAS_DW.sln` → **Build** → **Deploy & Process** Cube `Logistics_Cube`.
   * Hoặc dùng script `Logistics_SSAS_DW/deploy_ssas.ps1` (lưu ý chỉnh lại phiên bản thư mục `Microsoft SQL Server\<version>\DTS\Binn` nếu máy không dùng SQL Server 2025 / version `170`).
4. Mở `Logistics_Report.pbix` bằng Power BI Desktop và **Refresh**.

---

## 4. Quy ước làm việc nhóm (2 người)

1. **Thống nhất Schema & KPI:**
   * Không tự ý đổi tên bảng, tên cột hoặc khóa ngoại của Star Schema (`Fact_Deliveries` và 5 bảng `Dim_*`) khi chưa báo trước, tránh gãy dây chuyền từ ETL → SSAS → Power BI.
   * Mọi công thức KPI (On-time rate, Operating Profit, Revenue Per Mile, MPG...) cần thống nhất để số liệu giữa SSAS (MDX) và Power BI (DAX) khớp nhau.
2. **Tránh xung đột file nhị phân / XML lớn:**
   * Các file `Logistics_Report.pbix`, `Package.dtsx`, `Logistics_Cube.cube` rất khó merge khi 2 người sửa cùng lúc.
   * **Luôn `git pull` trước khi làm** và **nhắn báo nhau trước khi mở sửa** các file chính ở trên.
3. **Không commit file rác / cấu hình cá nhân:**
   * `.gitignore` đã loại trừ `bin/`, `obj/`, `.vs/`, `.idea/`, `*.user`. Nếu đổi Connection String theo máy cá nhân, cẩn thận đừng commit đè cấu hình máy lên nhánh chính (hoặc báo nhau nếu cần giữ chung).
