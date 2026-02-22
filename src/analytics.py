import duckdb
import pandas as pd
import os

# Manhattan South of 60th St LocationIDs
# Based on common NYC TLC maps, these are the core zones in Manhattan below 60th St.
CONGESTION_ZONE_IDS = [
    4, 12, 13, 24, 43, 45, 48, 50, 68, 79, 87, 88, 90, 100, 107, 113, 114, 125, 137, 
    140, 141, 142, 143, 144, 148, 151, 158, 161, 162, 163, 164, 170, 186, 209, 211, 
    224, 229, 230, 231, 232, 233, 234, 236, 237, 238, 239, 243, 244, 246, 249, 261, 262, 263
]

def analyze_congestion_impact(db_path="data/nyc_taxi.db"):
    con = duckdb.connect(db_path)
    
    zone_ids_str = ",".join(map(str, CONGESTION_ZONE_IDS))
    
    # 1. Surcharge Compliance Rate
    # Trips starting outside and ending inside the zone after Jan 5, 2025
    # Should have a congestion surcharge > 0
    compliance = con.execute(f"""
        SELECT 
            COUNT(*) as total_trips,
            SUM(CASE WHEN congestion_surcharge > 0 THEN 1 ELSE 0 END) as compliant_trips,
            (SUM(CASE WHEN congestion_surcharge > 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)) as compliance_rate
        FROM trips
        WHERE pickup_loc NOT IN ({zone_ids_str})
          AND dropoff_loc IN ({zone_ids_str})
          AND pickup_time >= '2025-01-05'
    """).df()
    
    # 2. Top 3 pickup locations with highest rate of "missing surcharges"
    leakage = con.execute(f"""
        SELECT 
            pickup_loc,
            COUNT(*) as total_trips,
            SUM(CASE WHEN congestion_surcharge = 0 THEN 1 ELSE 0 END) as missing_count,
            (SUM(CASE WHEN congestion_surcharge = 0 THEN 1 ELSE 0 END) * 100.0 / COUNT(*)) as leakage_rate
        FROM trips
        WHERE pickup_loc NOT IN ({zone_ids_str})
          AND dropoff_loc IN ({zone_ids_str})
          AND pickup_time >= '2025-01-05'
        GROUP BY 1
        HAVING total_trips > 50
        ORDER BY leakage_rate DESC
        LIMIT 3
    """).df()
    
    # 3. Yellow vs Green Decline (Q1 2024 vs Q1 2025)
    volume_compare = con.execute(f"""
        SELECT 
            taxi_type,
            year(pickup_time) as yr,
            COUNT(*) as volume
        FROM trips
        WHERE dropoff_loc IN ({zone_ids_str})
          AND month(pickup_time) IN (1, 2, 3)
          AND year(pickup_time) IN (2024, 2025)
        GROUP BY 1, 2
    """).df()
    
    con.close()
    return compliance, leakage, volume_compare

if __name__ == "__main__":
    # Test (requires data)
    pass
