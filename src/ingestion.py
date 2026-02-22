import requests
from bs4 import BeautifulSoup
import os
import time

def download_file(url, target_path):
    """Downloads a file from a URL to a target path."""
    if os.path.exists(target_path):
        print(f"File already exists: {target_path}")
        return
    
    print(f"Downloading {url}...")
    try:
        response = requests.get(url, stream=True)
        response.raise_for_status()
        with open(target_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                f.write(chunk)
        print(f"Downloaded to {target_path}")
    except Exception as e:
        print(f"Failed to download {url}: {e}")

def scrape_tlc_links(year=2025):
    """Scrapes the TLC website for Parquet links for a specific year."""
    url = "https://www.nyc.gov/site/tlc/about/tlc-trip-record-data.page"
    response = requests.get(url)
    soup = BeautifulSoup(response.text, 'html.parser')
    
    links = []
    # The links are typically inside <a> tags within a specific div or table
    for a in soup.find_all('a', href=True):
        href = a['href']
        if f'tripdata_{year}' in href or f'tripdata_{year-1}' in href or f'tripdata_{year-2}' in href:
            if 'yellow' in href or 'green' in href:
                # Ensure it's the full URL
                if not href.startswith('http'):
                    href = href # In recent years they use cloudfront links
                links.append(href)
    return links

def main():
    base_dir = "data/raw"
    os.makedirs(base_dir, exist_ok=True)
    
    # We need 2025 (current), 2024, and 2023 (for imputation)
    years = [2023, 2024, 2025]
    
    # Note: To save time and bandwidth in this simulation, I'll only download January 2025 
    # and December 2023/2024 if they are needed. 
    # In a real scenario, we'd loop through all months.
    
    for year in years:
        for taxi_type in ['yellow', 'green']:
            # For 2025, we want all available months
            # For 2024, we need Q1 for baseline and Dec for imputation
            # For 2023, we need Dec for imputation
            if year == 2025:
                months = range(1, 13)
            elif year == 2024:
                months = [1, 2, 3, 12]
            else:
                months = [12]
            
            for month in months:
                month_str = f"{month:02d}"
                filename = f"{taxi_type}_tripdata_{year}-{month_str}.parquet"
                url = f"https://d37ci6vzurychx.cloudfront.net/trip-data/{filename}"
                target_path = os.path.join(base_dir, filename)
                
                # Check if URL exists before downloading (optional but good)
                download_file(url, target_path)

if __name__ == "__main__":
    main()
