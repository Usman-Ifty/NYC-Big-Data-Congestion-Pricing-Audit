import streamlit as st
import pandas as pd
import duckdb
import plotly.express as px
import plotly.graph_objects as go
import os

st.set_page_config(page_title="NYC Congestion Pricing Audit 2025", layout="wide")

st.title("NYC Congestion Pricing Audit Report")
st.markdown("### Executive Dashboard - Transportation Consultancy Analysis")

db_path = "data/nyc_taxi.db"

if not os.path.exists(db_path):
    st.error("Data source not found. Please run the data pipeline first.")
else:
    tab1, tab2, tab3, tab4 = st.tabs(["The Map", "The Flow", "The Economics", "The Weather"])

    con = duckdb.connect(db_path)

    with tab1:
        st.header("The Border Effect & Compliance Audit")
        
        col_c1, col_c2 = st.columns(2)
        with col_c1:
            st.subheader("Surcharge Compliance Rate")
            if os.path.exists("data/processed/compliance.csv"):
                comp_df = pd.read_csv("data/processed/compliance.csv")
                st.metric("Overall Compliance Rate", f"{comp_df['compliance_rate'].iloc[0]:.2f}%")
                st.dataframe(comp_df)
        
        with col_c2:
            st.subheader("Top 3 Leakage Locations")
            if os.path.exists("data/processed/leakage.csv"):
                leak_df = pd.read_csv("data/processed/leakage.csv")
                st.dataframe(leak_df)

        st.markdown("---")
        st.markdown("#### Hypothesis: Passengers ending trips JUST outside the zone to avoid tolls.")
        
        # Load processed border effect data
        if os.path.exists("data/processed/border_effect.csv"):
            df = pd.read_csv("data/processed/border_effect.csv")
            pivot_df = df.pivot(index='dropoff_loc', columns='yr', values='drops')
            if 2024 in pivot_df.columns and 2025 in pivot_df.columns:
                pivot_df['pct_change'] = ((pivot_df[2025] - pivot_df[2024]) / pivot_df[2024]) * 100
            pivot_df.columns = [str(c) for c in pivot_df.columns]
            
            import pydeck as pdk
            
            # Map Zone IDs to Names for a more professional look
            zone_names = {
                '140': 'Lenox Hill East', '141': 'Lenox Hill West', 
                '236': 'Upper East Side North', '237': 'Upper East Side South',
                '262': 'Yorkville East', '263': 'Yorkville West'
            }
            
            # Centroids for Border Zones (Approximate for visualization)
            # LocationID: [Lat, Lon]
            coords = {
                140: [40.7634, -73.9595],
                141: [40.7681, -73.9644],
                236: [40.7744, -73.9566],
                237: [40.7709, -73.9631],
                262: [40.7759, -73.9458],
                263: [40.7785, -73.9542]
            }
            
            map_df = pivot_df.reset_index()
            map_df['lat'] = map_df['dropoff_loc'].map(lambda x: coords.get(x, [40.7, -73.9])[0])
            map_df['lon'] = map_df['dropoff_loc'].map(lambda x: coords.get(x, [40.7, -73.9])[1])
            map_df['Name'] = map_df['dropoff_loc'].astype(str).map(zone_names)
            
            # Color scaling based on pct_change
            map_df['color_r'] = map_df['pct_change'].apply(lambda x: 255 if x > 0 else 50)
            map_df['color_g'] = map_df['pct_change'].apply(lambda x: 50 if x > 0 else 200)
            
            st.subheader("Geospatial Audit: Border Effect Map")
            st.pydeck_chart(pdk.Deck(
                map_style='mapbox://styles/mapbox/light-v9',
                initial_view_state=pdk.ViewState(latitude=40.77, longitude=-73.96, zoom=13, pitch=45),
                layers=[
                    pdk.Layer(
                        'ColumnLayer',
                        data=map_df,
                        get_position='[lon, lat]',
                        get_elevation='pct_change',
                        elevation_scale=50,
                        radius=200,
                        get_fill_color='[color_r, color_g, 100, 200]',
                        pickable=True,
                        auto_highlight=True,
                    ),
                ],
                tooltip={"text": "{Name}\nChange: {pct_change}%"}
            ))
            
            st.write("Numerical Breakdown:")
            st.dataframe(map_df[['Name', '2024', '2025', 'pct_change']])

    with tab2:
        st.header("Traffic Flow & Volume Audit")
        
        st.subheader("Yellow vs Green Volume Comparison (Q1 2024 vs Q1 2025)")
        if os.path.exists("data/processed/volume_compare.csv"):
            vol_df = pd.read_csv("data/processed/volume_compare.csv")
            fig_vol = px.bar(vol_df, x='yr', y='volume', color='taxi_type', barmode='group',
                             title="Trip Volume entering Congestion Zone (Q1)")
            st.plotly_chart(fig_vol, use_container_width=True)

        st.markdown("---")
        st.subheader("Congestion Velocity Heatmaps")
        st.markdown("Did the toll actually speed up traffic?")
        
        # SIDE BY SIDE HEATMAPS
        def get_velocity_data(year):
            return con.execute(f"""
                SELECT 
                    dayofweek(pickup_time) as day,
                    hour(pickup_time) as hr,
                    AVG(trip_distance / NULLIF(date_diff('second', pickup_time, dropoff_time) / 3600, 0)) as avg_speed
                FROM trips
                WHERE year(pickup_time) = {year}
                  AND month(pickup_time) IN (1, 2, 3)
                GROUP BY 1, 2
            """).df()

        v2024 = get_velocity_data(2024)
        v2025 = get_velocity_data(2025)

        col1, col2 = st.columns(2)
        with col1:
            st.subheader("Q1 2024 (Before)")
            if not v2024.empty:
                fig1 = px.density_heatmap(v2024, x="hr", y="day", z="avg_speed", labels={'hr':'Hour of Day', 'day':'Day of Week', 'avg_speed':'Speed (MPH)'})
                st.plotly_chart(fig1, use_container_width=True)
            else:
                st.info("No Q1 2024 data found.")
        with col2:
            st.subheader("Q1 2025 (After)")
            if not v2025.empty:
                fig2 = px.density_heatmap(v2025, x="hr", y="day", z="avg_speed", labels={'hr':'Hour of Day', 'day':'Day of Week', 'avg_speed':'Speed (MPH)'})
                st.plotly_chart(fig2, use_container_width=True)
            else:
                st.info("No Q1 2025 data found.")

    with tab3:
        st.header("Tip 'Crowding Out' Analysis")
        st.markdown("Do higher tolls reduce driver tips?")
        
        try:
            # Check if imputed table exists
            tables = con.execute("SHOW TABLES").df()
            has_imputed = 'imputed_december_2025' in tables['name'].values

            # Corrected query structure: Exclude existing Month 12 to prevent duplication
            query = """
                WITH combined AS (
                    SELECT 
                        month(pickup_time) as mon,
                        congestion_surcharge,
                        total_amount,
                        fare
                    FROM trips
                    WHERE year(pickup_time) = 2025
                      AND month(pickup_time) < 12
                )
                SELECT 
                    mon,
                    AVG(COALESCE(congestion_surcharge, 0)) as avg_surcharge,
                    AVG(CASE WHEN COALESCE(fare, 0) > 0 THEN (COALESCE(total_amount, 0) - COALESCE(fare, 0) - COALESCE(congestion_surcharge, 0)) / NULLIF(fare, 0) ELSE 0 END) * 100 as avg_tip_pct
                FROM combined
                GROUP BY 1
            """
            
            if has_imputed:
                query += """
                UNION ALL
                SELECT 
                    12 as mon,
                    AVG(avg_surcharge) as avg_surcharge,
                    (AVG(avg_total) - AVG(avg_surcharge) - AVG(avg_fare)) / NULLIF(AVG(avg_fare), 0) * 100 as avg_tip_pct
                FROM imputed_december_2025
                GROUP BY 1
                """
            
            query += " ORDER BY 1"
            economics = con.execute(query).df()

            if not economics.empty:
                # Ensure float types for Plotly
                economics['avg_tip_pct'] = economics['avg_tip_pct'].astype(float)
                economics['avg_surcharge'] = economics['avg_surcharge'].astype(float)
                
                fig = go.Figure()
                fig.add_trace(go.Bar(x=economics['mon'], y=economics['avg_surcharge'], name="Avg Surcharge ($)", yaxis='y1'))
                fig.add_trace(go.Scatter(x=economics['mon'], y=economics['avg_tip_pct'], name="Avg Tip %", yaxis='y2', mode='lines+markers'))
                
                fig.update_layout(
                    title="Monthly Surcharge vs Tip Percentage (Includes Dec Imputation)",
                    xaxis=dict(title="Month (1-12)"),
                    yaxis=dict(title="Surcharge ($)"),
                    yaxis2=dict(title="Tip %", overlaying='y', side='right')
                )
                st.plotly_chart(fig, use_container_width=True)
                st.dataframe(economics)
            else:
                st.warning("No economic data found for 2025.")
        except Exception as e:
            st.error(f"Error loading Economics data: {e}")

    with tab4:
        st.header("Rain Elasticity")
        try:
            import numpy as np
            tables = con.execute("SHOW TABLES").df()
            if 'weather_impact' in tables['name'].values:
                weather = con.execute("SELECT * FROM weather_impact").df()
                # Clean data for visualization: drop NaNs and Infs
                weather = weather.replace([np.inf, -np.inf], np.nan).dropna()
                
                if not weather.empty:
                    # Convert to numeric explicitly
                    weather['prcp_mm'] = pd.to_numeric(weather['prcp_mm'])
                    weather['trip_count'] = pd.to_numeric(weather['trip_count'])
                    
                    # Use Plotly instead of st.scatter_chart to avoid Vega warnings
                    fig_weather = px.scatter(weather, x="prcp_mm", y="trip_count", 
                                             title="Taxi Demand vs Precipitation (Full Year 2025)",
                                             labels={'prcp_mm': 'Rain (mm)', 'trip_count': 'Total Trips'},
                                             trendline="ols")
                    st.plotly_chart(fig_weather, use_container_width=True)
                    
                    # Requirement: Plot for the wettest month
                    weather['month'] = pd.to_datetime(weather['date']).dt.month
                    wettest_month = weather.groupby('month')['prcp_mm'].sum().idxmax()
                    wettest_month_name = pd.to_datetime(f"2025-{wettest_month}-01").strftime('%B')
                    
                    st.subheader(f"Detailed Analysis: Wettest Month ({wettest_month_name})")
                    wet_df = weather[weather['month'] == wettest_month]
                    fig_wet = px.scatter(wet_df, x="prcp_mm", y="trip_count", 
                                         title=f"Demand Elasticity during {wettest_month_name} (Wettest Month)",
                                         labels={'prcp_mm': 'Rain (mm)', 'trip_count': 'Total Trips'},
                                         trendline="ols")
                    st.plotly_chart(fig_wet, use_container_width=True)

                    corr = weather['trip_count'].corr(weather['prcp_mm'])
                    st.metric("Rain Elasticity Score (2025)", f"{corr:.4f}")
                    st.info("The trend lines indicate the relationship between rain and ridership.")
                else:
                    st.info("No weather data found in table.")
            else:
                st.warning("Weather data table 'weather_impact' not found. Please run the pipeline.")
        except Exception as e:
            st.error(f"Error loading Weather data: {e}")

    # Hidden audit data for the report
    try:
        if 'audit_log' in tables['name'].values:
            with st.expander("System Audit Logs (Internal Use)"):
                audit_summary = con.execute("""
                    SELECT vendor_id, COUNT(*) as ghost_trips 
                    FROM audit_log 
                    GROUP BY 1 
                    ORDER BY 2 DESC 
                    LIMIT 5
                """).df()
                st.write("Top 5 Suspicious Vendors (Ghost Trip Frequency):")
                st.dataframe(audit_summary)
    except:
        pass

    con.close()
