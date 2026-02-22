import requests
import pandas as pd
import duckdb

def fetch_weather_data():
    """
    Fetches 2025 Central Park precipitation data from Open-Meteo.
    """
    url = "https://archive-api.open-meteo.com/v1/archive"
    params = {
        "latitude": 40.7812,
        "longitude": -73.9665,
        "start_date": "2025-01-01",
        "end_date": "2025-12-31",
        "daily": "precipitation_sum",
        "timezone": "America/New_York"
    }
    
    response = requests.get(url, params=params)
    data = response.json()
    
    df = pd.DataFrame({
        "date": pd.to_datetime(data["daily"]["time"]),
        "prcp_mm": data["daily"]["precipitation_sum"]
    })
    return df

def analyze_weather_elasticity(db_path="data/nyc_taxi.db"):
    weather_df = fetch_weather_data()
    
    con = duckdb.connect(db_path)
    # Aggregate trips by day
    daily_trips = con.execute("""
        SELECT 
            CAST(pickup_time AS DATE) as date,
            COUNT(*) as trip_count
        FROM trips
        WHERE year(pickup_time) = 2025
        GROUP BY 1
    """).df()
    
    # Join with weather
    merged = pd.merge(daily_trips, weather_df, on='date')
    
    # Calculate Correlation (Elasticity)
    correlation = merged['trip_count'].corr(merged['prcp_mm'])
    
    con.execute("CREATE TABLE IF NOT EXISTS weather_impact (date DATE, trip_count INTEGER, prcp_mm DOUBLE)")
    con.execute("DELETE FROM weather_impact")
    con.append("weather_impact", merged)
    
    con.close()
    return correlation

if __name__ == "__main__":
    pass
