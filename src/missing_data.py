import duckdb
import pandas as pd
import os

def impute_missing_december(db_path="data/nyc_taxi.db"):
    """
    Check if December 2025 data exists in data/raw. If not, impute it using:
    30% of Dec 2023 + 70% of Dec 2024 trends.
    """
    # Robust check: Look for the actual raw files instead of noisy DB rows
    raw_dir = "data/raw"
    files = os.listdir(raw_dir) if os.path.exists(raw_dir) else []
    has_dec_2025 = any("2025-12" in f for f in files)
    
    if has_dec_2025:
        print("December 2025 raw data found. Skipping imputation.")
        return

    print("December 2025 data missing (Not yet published). Starting imputation...")
    con = duckdb.connect(db_path)
    
    # We need to perform "Aggregation First"
    # We'll calculate daily aggregations for Dec 2023 and Dec 2024
    
    # Get Dec 2023 trends (30% weight)
    dec_2023 = con.execute("""
        SELECT 
            dayofmonth(pickup_time) as day,
            COUNT(*) * 0.3 as trip_count,
            AVG(total_amount) * 0.3 as avg_total,
            AVG(fare) * 0.3 as avg_fare,
            AVG(congestion_surcharge) * 0.3 as avg_surcharge
        FROM trips 
        WHERE pickup_time >= '2023-12-01' AND pickup_time < '2024-01-01'
        GROUP BY 1
    """).df()
    
    # Get Dec 2024 trends (70% weight)
    dec_2024 = con.execute("""
        SELECT 
            dayofmonth(pickup_time) as day,
            COUNT(*) * 0.7 as trip_count,
            AVG(total_amount) * 0.7 as avg_total,
            AVG(fare) * 0.7 as avg_fare,
            AVG(congestion_surcharge) * 0.7 as avg_surcharge
        FROM trips 
        WHERE pickup_time >= '2024-12-01' AND pickup_time < '2025-01-01'
        GROUP BY 1
    """).df()
    
    if dec_2023.empty or dec_2024.empty:
        print("Warning: Missing baseline data for 2023 or 2024. Imputation might be inaccurate.")
    
    # Combine trends
    imputed_stats = pd.merge(dec_2023, dec_2024, on='day', suffixes=('_23', '_24'))
    imputed_stats['trip_count'] = imputed_stats['trip_count_23'] + imputed_stats['trip_count_24']
    imputed_stats['avg_total'] = imputed_stats['avg_total_23'] + imputed_stats['avg_total_24']
    imputed_stats['avg_fare'] = imputed_stats['avg_fare_23'] + imputed_stats['avg_fare_24']
    imputed_stats['avg_surcharge'] = imputed_stats['avg_surcharge_23'] + imputed_stats['avg_surcharge_24']
    
    con.execute("DROP TABLE IF EXISTS imputed_december_2025")
    con.execute("CREATE TABLE IF NOT EXISTS imputed_december_2025 (day INTEGER, trip_count DOUBLE, avg_total DOUBLE, avg_fare DOUBLE, avg_surcharge DOUBLE)")
    con.execute("DELETE FROM imputed_december_2025") # Refresh
    
    # Insert from pandas df
    con.append("imputed_december_2025", imputed_stats[['day', 'trip_count', 'avg_total', 'avg_fare', 'avg_surcharge']])
    
    con.close()
    print("Imputation complete. Results stored in 'imputed_december_2025' table.")

if __name__ == "__main__":
    impute_missing_december()
