import os
import duckdb
import pandas as pd
from src.ingestion import main as run_ingestion
from src.cleaning import clean_and_unify
from src.missing_data import impute_missing_december
from src.analytics import analyze_congestion_impact, CONGESTION_ZONE_IDS
from src.weather import analyze_weather_elasticity

def main():
    print("=== NYC Congestion Pricing Audit Pipeline ===")
    
    # 1. Ingestion
    print("\n[1/5] Running Ingestion...")
    run_ingestion() 
    
    # 2. Cleaning & Unification
    print("\n[2/5] Running Cleaning & Unification...")
    raw_files = [os.path.join("data/raw", f) for f in os.listdir("data/raw") if f.endswith(".parquet")]
    if raw_files:
        clean_and_unify(raw_files)
    else:
        print("No raw files found. Skipping cleaning (or use existing DB).")
    # Step 3: Impute missing December 2025 data
    # Based on Dec 2023 (30%) and Dec 2024 (70%) trends as per project brief
    print("\n[3/5] Handling Missing Data (Dec 2025)...")
    impute_missing_december()
    
    # 4. Analytics & Aggregations
    print("\n[4/5] Running Analytics...")
    db_path = "data/nyc_taxi.db"
    if os.path.exists(db_path):
        compliance, leakage, volume_compare = analyze_congestion_impact(db_path)
        print("Compliance Rate Analyzed.")
        
        # Calculate Revenue
        con = duckdb.connect(db_path)
        total_revenue = con.execute("SELECT SUM(congestion_surcharge) FROM trips WHERE year(pickup_time) = 2025").fetchone()[0]
        print(f"Total 2025 Surcharge Revenue: ${total_revenue:,.2f}" if total_revenue else "Revenue: N/A")
        
        # Border Effect Data
        # Zones bordering the 60th St cutoff (approximate)
        border_zones = [140, 141, 236, 237, 262, 263] 
        border_effect = con.execute(f"""
            SELECT 
                dropoff_loc,
                year(pickup_time) as yr,
                COUNT(*) as drops
            FROM trips
            WHERE dropoff_loc IN ({",".join(map(str, border_zones))})
              AND month(pickup_time) IN (1, 2, 3)
              AND year(pickup_time) IN (2024, 2025)
            GROUP BY 1, 2
        """).df()
        
        # Save results for Streamlit
        os.makedirs("data/processed", exist_ok=True)
        compliance.to_csv("data/processed/compliance.csv", index=False)
        leakage.to_csv("data/processed/leakage.csv", index=False)
        volume_compare.to_csv("data/processed/volume_compare.csv", index=False)
        border_effect.to_csv("data/processed/border_effect.csv", index=False)
        
        con.close()
    
    # 5. Weather Elasticity
    print("\n[5/5] Analyzing Weather Elasticity...")
    if os.path.exists(db_path):
        correlation = analyze_weather_elasticity(db_path)
        print(f"Rain Elasticity Score: {correlation:.4f}" if correlation is not None else "Weather Data N/A")
    
    print("\nPipeline execution finished successfully.")

if __name__ == "__main__":
    main()
