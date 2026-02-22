import duckdb
import os

def clean_and_unify(input_files, output_db="data/nyc_taxi.db"):
    """
    Standardizes schemas and applies the Ghost Trip Filter using DuckDB.
    """
    con = duckdb.connect(output_db)
    
    # Define uniform schema
    # [pickup_time, dropoff_time, pickup_loc, dropoff_loc, trip_distance, fare, total_amount, congestion_surcharge]
    
    # Ensure fresh schema for new columns (vendor_id)
    con.execute("DROP TABLE IF EXISTS trips")
    con.execute("DROP TABLE IF EXISTS audit_log")

    # Create main table
    con.execute("""
        CREATE TABLE IF NOT EXISTS trips (
            vendor_id INTEGER,
            taxi_type VARCHAR,
            pickup_time TIMESTAMP,
            dropoff_time TIMESTAMP,
            pickup_loc INTEGER,
            dropoff_loc INTEGER,
            trip_distance DOUBLE,
            fare DOUBLE,
            total_amount DOUBLE,
            congestion_surcharge DOUBLE,
            filename VARCHAR
        )
    """)
    
    # Create Audit Log table
    con.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            reason VARCHAR,
            vendor_id INTEGER,
            taxi_type VARCHAR,
            pickup_time TIMESTAMP,
            dropoff_time TIMESTAMP,
            trip_distance DOUBLE,
            fare DOUBLE,
            avg_speed_mph DOUBLE,
            filename VARCHAR
        )
    """)

    for file_path in input_files:
        taxi_type = 'yellow' if 'yellow' in file_path else 'green'
        filename = os.path.basename(file_path)
        print(f"Processing {filename}...")
        
        # Mapping column names (Yellow vs Green)
        # Yellow: tpep_pickup_datetime, tpep_dropoff_datetime, PULocationID, DOLocationID, trip_distance, fare_amount, total_amount, congestion_surcharge
        # Green: lpep_pickup_datetime, lpep_dropoff_datetime, PULocationID, DOLocationID, trip_distance, fare_amount, total_amount, congestion_surcharge
        
        prefix = 'tpep' if taxi_type == 'yellow' else 'lpep'
        
        # Load raw data into a temp view
        con.execute(f"CREATE OR REPLACE VIEW raw_data AS SELECT * FROM read_parquet('{file_path}')")
        
        # Check column names (handle potential variations)
        cols = con.execute("DESCRIBE raw_data").fetchall()
        col_names = [c[0] for c in cols]
        
        # Map columns dynamically
        p_time = f"{prefix}_pickup_datetime"
        d_time = f"{prefix}_dropoff_datetime"
        
        # Ghost Trip Filter Logic:
        # 1. Impossible Physics: Average speed > 65 MPH. (Speed = Distance / Time)
        # 2. The "Teleporter": Trip time < 1 minute but Fare > $20.
        # 3. The "Stationary ride": Trip distance = 0 but Fare > 0.
        
        con.execute(f"""
            INSERT INTO audit_log
            SELECT 
                CASE 
                    WHEN (trip_distance / (date_diff('second', {p_time}, {d_time}) / 3600)) > 65 THEN 'Impossible Physics'
                    WHEN (date_diff('second', {p_time}, {d_time}) < 60 AND fare_amount > 20) THEN 'Teleporter'
                    WHEN (trip_distance = 0 AND fare_amount > 0) THEN 'Stationary Ride'
                END as reason,
                VendorID,
                '{taxi_type}',
                {p_time},
                {d_time},
                trip_distance,
                fare_amount,
                (trip_distance / NULLIF(date_diff('second', {p_time}, {d_time}) / 3600, 0)) as avg_speed_mph,
                '{filename}'
            FROM raw_data
            WHERE 
                (trip_distance / NULLIF(date_diff('second', {p_time}, {d_time}) / 3600, 0)) > 65
                OR (date_diff('second', {p_time}, {d_time}) < 60 AND fare_amount > 20)
                OR (trip_distance = 0 AND fare_amount > 0)
        """)
        
        # Insert cleaned data
        con.execute(f"""
            INSERT INTO trips
            SELECT 
                VendorID,
                '{taxi_type}',
                {p_time},
                {d_time},
                PULocationID,
                DOLocationID,
                trip_distance,
                COALESCE(fare_amount, 0),
                COALESCE(total_amount, 0),
                COALESCE(congestion_surcharge, 0),
                '{filename}'
            FROM raw_data
            WHERE NOT (
                (trip_distance / NULLIF(date_diff('second', {p_time}, {d_time}) / 3600, 0)) > 65
                OR (date_diff('second', {p_time}, {d_time}) < 60 AND fare_amount > 20)
                OR (trip_distance = 0 AND fare_amount > 0)
            )
        """)
        
    con.close()
    print("Cleaning and Unification complete.")

if __name__ == "__main__":
    raw_files = [os.path.join("data/raw", f) for f in os.listdir("data/raw") if f.endswith(".parquet")]
    clean_and_unify(raw_files)
