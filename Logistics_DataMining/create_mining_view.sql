-- ============================================================================
-- PHẦN 3: DATA MINING TRÊN WAREHOUSE DATABASE (Logistics_DW)
-- Tạo View tổng hợp dữ liệu từ Star Schema (Fact_Deliveries + 4 bảng Dim)
-- Loại bỏ các bản ghi dummy (surrogate key = -1) để phục vụ huấn luyện mô hình
-- ============================================================================
USE Logistics_DW;
GO

CREATE OR ALTER VIEW dbo.vw_Logistics_Mining AS
SELECT
    f.trip_id,
    f.load_id,
    -- Đặc trưng vận hành chuyến hàng
    f.weight_lbs,
    f.pieces,
    f.actual_distance_miles,
    f.actual_duration_hours,
    f.idle_time_hours,
    f.idle_time_ratio,
    f.average_mpg,
    f.load_type,
    f.booking_type,
    -- Đặc trưng Khách hàng (Dim_Customer)
    c.customer_type,
    c.revenue_tier,
    c.credit_terms_days,
    -- Đặc trưng Tài xế (Dim_Driver)
    d.years_experience,
    d.experience_group,
    -- Đặc trưng Xe tải (Dim_Truck)
    t.truck_age,
    t.make AS truck_make,
    -- Đặc trưng Thời gian (Dim_Time)
    tm.[year],
    tm.[quarter],
    tm.month_number,
    tm.is_weekend,
    -- Chỉ số mục tiêu & KPIs (Targets)
    f.fuel_gallons_used,
    f.total_revenue,
    f.revenue_per_mile,
    f.revenue_per_hour,
    f.operating_profit
FROM dbo.Fact_Deliveries f
INNER JOIN dbo.Dim_Customer c ON f.customer_key = c.customer_key
INNER JOIN dbo.Dim_Driver   d ON f.driver_key   = d.driver_key
INNER JOIN dbo.Dim_Truck    t ON f.truck_key    = t.truck_key
INNER JOIN dbo.Dim_Time    tm ON f.date_key     = tm.date_key
WHERE f.customer_key <> -1
  AND f.driver_key   <> -1
  AND f.truck_key    <> -1
  AND f.date_key     <> 19000101;
GO

-- Kiểm tra kết quả View
SELECT COUNT(*) AS Total_Mining_Rows FROM dbo.vw_Logistics_Mining;
SELECT TOP 10 * FROM dbo.vw_Logistics_Mining;
GO
