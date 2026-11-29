#!/usr/bin/env python3
"""
ETL Pipeline for Logistics Data Warehouse
Author: Senior Data Engineer
Standard: Kimball Dimensional Modeling (Star Schema)
"""

import os
import shutil
import sqlite3
import sys
import numpy as np
import pandas as pd

if sys.stdout.encoding.lower() != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
    except Exception:
        pass


def clean_string_columns(df: pd.DataFrame, strip_upper: list = None, strip_title: list = None, strip_only: list = None) -> pd.DataFrame:
    """Helper to clean string columns."""
    df = df.copy()
    if strip_upper:
        for col in strip_upper:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.upper()
                df[col] = df[col].replace({'NAN': None, 'NONE': None, '': None})
    if strip_title:
        for col in strip_title:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip().str.title()
                df[col] = df[col].replace({'Nan': None, 'None': None, '': None})
    if strip_only:
        for col in strip_only:
            if col in df.columns:
                df[col] = df[col].astype(str).str.strip()
                df[col] = df[col].replace({'nan': None, 'None': None, '': None})
    return df


def parse_date(series: pd.Series) -> pd.Series:
    """Converts a series to YYYY-MM-DD formatted strings, preserving nulls."""
    dt = pd.to_datetime(series, errors='coerce')
    return dt.dt.strftime('%Y-%m-%d')


def run_etl():
    print("=" * 80)
    print("STARTING LOGISTICS DATA WAREHOUSE ETL PROCESS")
    print("=" * 80)

    # 1. LOAD SOURCE DATA
    print("\n[Step 1/5] Loading 6 Source CSV Files...")
    loads_raw = pd.read_csv('loads.csv')
    trips_raw = pd.read_csv('trips.csv')
    customers_raw = pd.read_csv('customers.csv')
    drivers_raw = pd.read_csv('drivers.csv')
    trucks_raw = pd.read_csv('trucks.csv')
    facilities_raw = pd.read_csv('facilities.csv')

    print(f"  - loads.csv: {len(loads_raw):,} rows")
    print(f"  - trips.csv: {len(trips_raw):,} rows")
    print(f"  - customers.csv: {len(customers_raw):,} rows")
    print(f"  - drivers.csv: {len(drivers_raw):,} rows")
    print(f"  - trucks.csv: {len(trucks_raw):,} rows")
    print(f"  - facilities.csv: {len(facilities_raw):,} rows")

    # 2. DATA CLEANSING & TYPE CASTING
    print("\n[Step 2/5] Cleaning Text, Standardizing Codes & Type Casting...")

    # 2.1 Customers
    customers_df = clean_string_columns(
        customers_raw,
        strip_upper=['customer_id'],
        strip_title=['account_status', 'customer_type', 'primary_freight_type'],
        strip_only=['customer_name']
    )
    customers_df['contract_start_date'] = parse_date(customers_df['contract_start_date'])
    customers_df['credit_terms_days'] = customers_df['credit_terms_days'].astype(int)
    customers_df['annual_revenue_potential'] = customers_df['annual_revenue_potential'].astype(float).round(2)

    # 2.2 Drivers
    drivers_df = clean_string_columns(
        drivers_raw,
        strip_upper=['driver_id', 'license_state', 'cdl_class'],
        strip_title=['employment_status', 'home_terminal'],
        strip_only=['first_name', 'last_name', 'license_number']
    )
    drivers_df['hire_date'] = parse_date(drivers_df['hire_date'])
    drivers_df['termination_date'] = parse_date(drivers_df['termination_date'])
    drivers_df['date_of_birth'] = parse_date(drivers_df['date_of_birth'])
    drivers_df['years_experience'] = drivers_df['years_experience'].astype(int)

    # 2.3 Trucks
    trucks_df = clean_string_columns(
        trucks_raw,
        strip_upper=['truck_id', 'vin', 'fuel_type'],
        strip_title=['make', 'status', 'home_terminal'],
        strip_only=['unit_number']
    )
    trucks_df['acquisition_date'] = parse_date(trucks_df['acquisition_date'])
    trucks_df['model_year'] = trucks_df['model_year'].astype(int)
    trucks_df['tank_capacity_gallons'] = trucks_df['tank_capacity_gallons'].astype(int)
    trucks_df['acquisition_mileage'] = trucks_df['acquisition_mileage'].astype(int)

    # 2.4 Facilities
    facilities_df = clean_string_columns(
        facilities_raw,
        strip_upper=['facility_id', 'state'],
        strip_title=['facility_type', 'city'],
        strip_only=['facility_name', 'operating_hours']
    )
    facilities_df['dock_doors'] = facilities_df['dock_doors'].astype(int)
    facilities_df['latitude'] = facilities_df['latitude'].astype(float).round(6)
    facilities_df['longitude'] = facilities_df['longitude'].astype(float).round(6)

    # 2.5 Loads
    loads_df = clean_string_columns(
        loads_raw,
        strip_upper=['load_id', 'customer_id', 'route_id'],
        strip_title=['load_type', 'load_status', 'booking_type']
    )
    loads_df['load_date'] = parse_date(loads_df['load_date'])
    loads_df['weight_lbs'] = loads_df['weight_lbs'].astype(int)
    loads_df['pieces'] = loads_df['pieces'].astype(int)
    loads_df['revenue'] = loads_df['revenue'].astype(float).round(2)
    loads_df['fuel_surcharge'] = loads_df['fuel_surcharge'].astype(float).round(2)
    loads_df['accessorial_charges'] = loads_df['accessorial_charges'].astype(float).round(2)

    # 2.6 Trips
    trips_df = clean_string_columns(
        trips_raw,
        strip_upper=['trip_id', 'load_id', 'driver_id', 'truck_id', 'trailer_id'],
        strip_title=['trip_status']
    )
    trips_df['dispatch_date'] = parse_date(trips_df['dispatch_date'])
    trips_df['actual_distance_miles'] = trips_df['actual_distance_miles'].astype(float).round(2)
    trips_df['actual_duration_hours'] = trips_df['actual_duration_hours'].astype(float).round(2)
    trips_df['fuel_gallons_used'] = trips_df['fuel_gallons_used'].astype(float).round(2)
    trips_df['idle_time_hours'] = trips_df['idle_time_hours'].astype(float).round(2)
    trips_df['average_mpg'] = trips_df['average_mpg'].astype(float).round(2)

    # 3. BUILD DIMENSION TABLES (KIMBALL PATTERN)
    print("\n[Step 3/5] Constructing Dimension Tables with Surrogate Keys & Unknown Members...")

    # 3.1 Dim_Time
    print("  -> Creating Dim_Time...")
    min_date = pd.to_datetime(trips_df['dispatch_date']).min()
    max_date = pd.to_datetime(trips_df['dispatch_date']).max()
    date_range = pd.date_range(start=min_date, end=max_date, freq='D')

    dim_time_records = []
    # Dummy record for unknown/missing dates
    dim_time_records.append({
        'date_key': 19000101,
        'full_date': '1900-01-01',
        'day_of_week': 1,
        'day_name': 'Monday',
        'day_of_month': 1,
        'month_number': 1,
        'month_name': 'January',
        'quarter': 1,
        'year': 1900,
        'is_weekend': 0
    })

    for d in date_range:
        dim_time_records.append({
            'date_key': int(d.strftime('%Y%m%d')),
            'full_date': d.strftime('%Y-%m-%d'),
            'day_of_week': int(d.isoweekday()),  # 1=Monday ... 7=Sunday
            'day_name': d.strftime('%A'),
            'day_of_month': int(d.day),
            'month_number': int(d.month),
            'month_name': d.strftime('%B'),
            'quarter': int(d.quarter),
            'year': int(d.year),
            'is_weekend': 1 if d.isoweekday() in [6, 7] else 0
        })
    dim_time = pd.DataFrame(dim_time_records)

    # 3.2 Dim_Customer
    print("  -> Creating Dim_Customer...")
    # Revenue tier derivation
    def get_revenue_tier(rev):
        if rev >= 3_000_000:
            return 'VIP'
        elif rev >= 1_000_000:
            return 'Standard'
        else:
            return 'Small'

    customers_df['revenue_tier'] = customers_df['annual_revenue_potential'].apply(get_revenue_tier)
    customers_df = customers_df.sort_values('customer_id').reset_index(drop=True)
    customers_df['customer_key'] = range(1, len(customers_df) + 1)

    # Dummy record for Unknown Customer
    dummy_customer = pd.DataFrame([{
        'customer_key': -1,
        'customer_id': 'UNKNOWN',
        'customer_name': 'Unknown Customer',
        'customer_type': 'Unknown',
        'credit_terms_days': 0,
        'primary_freight_type': 'Unknown',
        'account_status': 'Unknown',
        'contract_start_date': '1900-01-01',
        'annual_revenue_potential': 0.0,
        'revenue_tier': 'Unknown'
    }])

    dim_customer_cols = ['customer_key', 'customer_id', 'customer_name', 'customer_type', 'credit_terms_days',
                         'primary_freight_type', 'account_status', 'contract_start_date',
                         'annual_revenue_potential', 'revenue_tier']
    dim_customer = pd.concat([dummy_customer, customers_df[dim_customer_cols[1:] + ['customer_key']]], ignore_index=True)
    dim_customer = dim_customer[dim_customer_cols]

    # 3.3 Dim_Driver
    print("  -> Creating Dim_Driver...")
    drivers_df['driver_full_name'] = drivers_df['first_name'] + ' ' + drivers_df['last_name']

    def get_experience_group(exp):
        if exp < 5:
            return 'Junior'
        elif exp <= 15:
            return 'Mid-Level'
        else:
            return 'Senior'

    drivers_df['experience_group'] = drivers_df['years_experience'].apply(get_experience_group)
    drivers_df = drivers_df.sort_values('driver_id').reset_index(drop=True)
    drivers_df['driver_key'] = range(1, len(drivers_df) + 1)

    dummy_driver = pd.DataFrame([{
        'driver_key': -1,
        'driver_id': 'UNKNOWN',
        'driver_full_name': 'Unassigned / Third-Party',
        'first_name': 'Unassigned',
        'last_name': 'Third-Party',
        'hire_date': None,
        'termination_date': None,
        'license_number': 'UNKNOWN',
        'license_state': 'NA',
        'date_of_birth': None,
        'home_terminal': 'Unknown',
        'employment_status': 'Unknown',
        'cdl_class': 'Unknown',
        'years_experience': 0,
        'experience_group': 'Unknown'
    }])

    dim_driver_cols = ['driver_key', 'driver_id', 'driver_full_name', 'first_name', 'last_name',
                      'hire_date', 'termination_date', 'license_number', 'license_state',
                      'date_of_birth', 'home_terminal', 'employment_status', 'cdl_class',
                      'years_experience', 'experience_group']
    dim_driver = pd.concat([dummy_driver, drivers_df[dim_driver_cols[1:] + ['driver_key']]], ignore_index=True)
    dim_driver = dim_driver[dim_driver_cols]

    # 3.4 Dim_Truck
    print("  -> Creating Dim_Truck...")
    trucks_df['truck_age'] = 2026 - trucks_df['model_year']
    trucks_df = trucks_df.sort_values('truck_id').reset_index(drop=True)
    trucks_df['truck_key'] = range(1, len(trucks_df) + 1)

    dummy_truck = pd.DataFrame([{
        'truck_key': -1,
        'truck_id': 'UNKNOWN',
        'unit_number': 'UNKNOWN',
        'make': 'Third-Party Fleet',
        'model_year': 0,
        'truck_age': 0,
        'vin': 'UNKNOWN',
        'acquisition_date': None,
        'acquisition_mileage': 0,
        'fuel_type': 'Unknown',
        'tank_capacity_gallons': 0,
        'status': 'Unknown',
        'home_terminal': 'Unknown'
    }])

    dim_truck_cols = ['truck_key', 'truck_id', 'unit_number', 'make', 'model_year', 'truck_age',
                     'vin', 'acquisition_date', 'acquisition_mileage', 'fuel_type',
                     'tank_capacity_gallons', 'status', 'home_terminal']
    dim_truck = pd.concat([dummy_truck, trucks_df[dim_truck_cols[1:] + ['truck_key']]], ignore_index=True)
    dim_truck = dim_truck[dim_truck_cols]

    # 3.5 Dim_Facility
    print("  -> Creating Dim_Facility...")
    facilities_df = facilities_df.sort_values('facility_id').reset_index(drop=True)
    facilities_df['facility_key'] = range(1, len(facilities_df) + 1)

    dummy_facility = pd.DataFrame([{
        'facility_key': -1,
        'facility_id': 'UNKNOWN',
        'facility_name': 'Unknown Facility',
        'facility_type': 'Unknown',
        'city': 'Unknown',
        'state': 'NA',
        'latitude': 0.0,
        'longitude': 0.0,
        'dock_doors': 0,
        'operating_hours': 'Unknown'
    }])

    dim_facility_cols = ['facility_key', 'facility_id', 'facility_name', 'facility_type',
                        'city', 'state', 'latitude', 'longitude', 'dock_doors', 'operating_hours']
    dim_facility = pd.concat([dummy_facility, facilities_df[dim_facility_cols[1:] + ['facility_key']]], ignore_index=True)
    dim_facility = dim_facility[dim_facility_cols]

    # 4. BUILD FACT_DELIVERIES TABLE
    print("\n[Step 4/5] Merging Loads & Trips to Build Fact_Deliveries...")

    # Inner Join on load_id
    fact_merged = pd.merge(loads_df, trips_df, on='load_id', how='inner')
    if len(fact_merged) != 85410:
        raise ValueError(f"CRITICAL ERROR: Fact row count is {len(fact_merged)}, expected 85,410!")
    print(f"  - Inner Join successful: {len(fact_merged):,} rows retained.")

    # Foreign Key Lookups
    # date_key from dispatch_date
    dispatch_dt = pd.to_datetime(fact_merged['dispatch_date'])
    fact_merged['date_key'] = dispatch_dt.dt.strftime('%Y%m%d').astype(int)

    # customer_key lookup
    customer_map = dict(zip(dim_customer['customer_id'], dim_customer['customer_key']))
    fact_merged['customer_key'] = fact_merged['customer_id'].map(customer_map).fillna(-1).astype(int)

    # driver_key lookup (handling nulls with -1)
    driver_map = dict(zip(dim_driver['driver_id'], dim_driver['driver_key']))
    fact_merged['driver_key'] = fact_merged['driver_id'].map(driver_map).fillna(-1).astype(int)

    # truck_key lookup (handling nulls with -1)
    truck_map = dict(zip(dim_truck['truck_id'], dim_truck['truck_key']))
    fact_merged['truck_key'] = fact_merged['truck_id'].map(truck_map).fillna(-1).astype(int)

    # facility_key default to -1
    fact_merged['facility_key'] = -1

    # Derived Measures
    # total_revenue = revenue + fuel_surcharge + accessorial_charges
    fact_merged['total_revenue'] = (fact_merged['revenue'] + fact_merged['fuel_surcharge'] + fact_merged['accessorial_charges']).round(2)

    # revenue_per_mile = ROUND(total_revenue / NULLIF(actual_distance_miles, 0), 2)
    dist = fact_merged['actual_distance_miles']
    fact_merged['revenue_per_mile'] = np.where(dist > 0, (fact_merged['total_revenue'] / dist).round(2), 0.0)

    # estimated_fuel_cost = ROUND(fuel_gallons_used * 3.85, 2)
    fact_merged['estimated_fuel_cost'] = (fact_merged['fuel_gallons_used'] * 3.85).round(2)

    # operating_profit = ROUND(total_revenue - estimated_fuel_cost, 2)
    fact_merged['operating_profit'] = (fact_merged['total_revenue'] - fact_merged['estimated_fuel_cost']).round(2)

    # idle_time_ratio = ROUND(idle_time_hours / NULLIF(actual_duration_hours + idle_time_hours, 0), 4)
    total_time = fact_merged['actual_duration_hours'] + fact_merged['idle_time_hours']
    fact_merged['idle_time_ratio'] = np.where(total_time > 0, (fact_merged['idle_time_hours'] / total_time).round(4), 0.0)

    # revenue_per_hour = ROUND(total_revenue / NULLIF(actual_duration_hours, 0), 2)
    dur = fact_merged['actual_duration_hours']
    fact_merged['revenue_per_hour'] = np.where(dur > 0, (fact_merged['total_revenue'] / dur).round(2), 0.0)

    # estimated_delivery_datetime = dispatch_date + actual_duration_hours
    delivery_timestamp = dispatch_dt + pd.to_timedelta(dur, unit='h')
    fact_merged['estimated_delivery_datetime'] = delivery_timestamp.dt.strftime('%Y-%m-%d %H:%M:%S')

    # Fact Table Column Ordering (Surrogate Keys -> Degenerate Dims -> Base Measures -> Derived Measures)
    fact_cols = [
        # Surrogate Keys (Foreign Keys to Dimensions)
        'date_key',
        'customer_key',
        'driver_key',
        'truck_key',
        'facility_key',
        # Degenerate Dimensions
        'load_id',
        'trip_id',
        'route_id',
        'trailer_id',
        'load_type',
        'booking_type',
        'load_status',
        'trip_status',
        # Base Numeric Measures
        'weight_lbs',
        'pieces',
        'revenue',
        'fuel_surcharge',
        'accessorial_charges',
        'actual_distance_miles',
        'actual_duration_hours',
        'fuel_gallons_used',
        'idle_time_hours',
        'average_mpg',
        # Derived Measures
        'total_revenue',
        'revenue_per_mile',
        'estimated_fuel_cost',
        'operating_profit',
        'idle_time_ratio',
        'revenue_per_hour',
        'estimated_delivery_datetime'
    ]
    fact_deliveries = fact_merged[fact_cols].copy()

    # 5. EXPORT TO CSV AND SQLITE DATABASE
    print("\n[Step 5/5] Exporting Outputs to processed_dw/ and SQLite...")
    output_dir = 'processed_dw'
    os.makedirs(output_dir, exist_ok=True)

    # Export CSVs
    tables = {
        'Dim_Time': dim_time,
        'Dim_Customer': dim_customer,
        'Dim_Driver': dim_driver,
        'Dim_Truck': dim_truck,
        'Dim_Facility': dim_facility,
        'Fact_Deliveries': fact_deliveries
    }

    for name, df in tables.items():
        csv_path = os.path.join(output_dir, f"{name}.csv")
        df.to_csv(csv_path, index=False)
        print(f"  - Exported: {csv_path} ({len(df):,} rows)")

    # Save to SQLite Database: both inside processed_dw/ and root working directory for convenience
    db_paths = [
        os.path.join(output_dir, 'logistics_dw.db'),
        'logistics_dw.db'
    ]

    for db_path in db_paths:
        if os.path.exists(db_path):
            os.remove(db_path)
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # Enforce foreign key constraints
        cursor.execute("PRAGMA foreign_keys = ON;")

        # Write tables
        dim_time.to_sql('Dim_Time', conn, index=False, if_exists='replace')
        dim_customer.to_sql('Dim_Customer', conn, index=False, if_exists='replace')
        dim_driver.to_sql('Dim_Driver', conn, index=False, if_exists='replace')
        dim_truck.to_sql('Dim_Truck', conn, index=False, if_exists='replace')
        dim_facility.to_sql('Dim_Facility', conn, index=False, if_exists='replace')
        fact_deliveries.to_sql('Fact_Deliveries', conn, index=False, if_exists='replace')

        # Create indexes for optimized Star Schema queries
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_date ON Fact_Deliveries(date_key);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_customer ON Fact_Deliveries(customer_key);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_driver ON Fact_Deliveries(driver_key);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_truck ON Fact_Deliveries(truck_key);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_facility ON Fact_Deliveries(facility_key);")
        cursor.execute("CREATE INDEX IF NOT EXISTS idx_fact_load_trip ON Fact_Deliveries(load_id, trip_id);")

        conn.commit()
        conn.close()
        print(f"  - Created SQLite Database: {db_path}")

    # DATA QUALITY & VERIFICATION REPORT
    print("\n" + "=" * 80)
    print("DATA QUALITY & VERIFICATION REPORT")
    print("=" * 80)

    # 1. Row counts
    print("\n1. BẢNG THỐNG KÊ SỐ LƯỢNG BẢN GHI (ROW COUNTS):")
    for name, df in tables.items():
        print(f"   * {name:<16}: {len(df):>8,} rows")

    # 2. Check NULLs in Foreign Keys of Fact
    print("\n2. KIỂM TRA TOÀN VẸN KHÓA NGOẠI (FOREIGN KEY NULL CHECK IN FACT):")
    fk_cols = ['date_key', 'customer_key', 'driver_key', 'truck_key', 'facility_key']
    null_counts = fact_deliveries[fk_cols].isna().sum()
    all_clean = True
    for col, cnt in null_counts.items():
        status = "PASSED (0 NULLs)" if cnt == 0 else f"FAILED ({cnt} NULLs)"
        print(f"   * {col:<16}: {status}")
        if cnt > 0:
            all_clean = False
    print(f"   => Đánh giá: {'TUYỆT ĐỐI TOÀN VẸN (100% Khóa ngoại hợp lệ)' if all_clean else 'CẢNH BÁO: CÓ NULL'}")

    # 3. Fast Stats: SUM(total_revenue), Total actual_distance_miles, Unknown driver/truck rates
    total_rev = fact_deliveries['total_revenue'].sum()
    total_miles = fact_deliveries['actual_distance_miles'].sum()
    total_fuel_cost = fact_deliveries['estimated_fuel_cost'].sum()
    total_profit = fact_deliveries['operating_profit'].sum()
    total_rows = len(fact_deliveries)

    unknown_driver_count = (fact_deliveries['driver_key'] == -1).sum()
    unknown_driver_pct = (unknown_driver_count / total_rows) * 100

    unknown_truck_count = (fact_deliveries['truck_key'] == -1).sum()
    unknown_truck_pct = (unknown_truck_count / total_rows) * 100

    print("\n3. THỐNG KÊ NHANH CÁC CHỈ SỐ KINH DOANH & VẬN HÀNH (METRICS SUMMARY):")
    print(f"   * Tổng doanh thu (SUM total_revenue)       : ${total_rev:,.2f}")
    print(f"   * Ước tính chi phí nhiên liệu              : ${total_fuel_cost:,.2f}")
    print(f"   * Lợi nhuận vận hành (operating_profit)   : ${total_profit:,.2f}")
    print(f"   * Tổng số dặm thực chạy                   : {total_miles:,.2f} miles")
    print(f"   * Doanh thu trung bình / dặm              : ${(total_rev / total_miles):.2f} / mile")
    print(f"   * Chuyến xe thiếu tài xế (driver_key = -1) : {unknown_driver_count:,} chuyến ({unknown_driver_pct:.2f}%)")
    print(f"   * Chuyến xe thiếu xe tải (truck_key = -1)  : {unknown_truck_count:,} chuyến ({unknown_truck_pct:.2f}%)")
    print("=" * 80)
    print("ETL PIPELINE COMPLETED SUCCESSFULLY!")
    print("=" * 80)


if __name__ == '__main__':
    run_etl()
