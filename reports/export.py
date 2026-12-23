import io,pandas as pd
def dataframe(m):
    labels={"baseline_distance":"Baseline distance (km)","optimized_distance":"Optimized distance (km)","distance_saved":"Distance saved (km)","distance_pct":"Distance saving (%)","baseline_fuel":"Baseline fuel (L)","optimized_fuel":"Optimized fuel (L)","fuel_saved":"Fuel saved (L)","fuel_pct":"Fuel saving (%)","baseline_co2":"Baseline CO₂ (kg)","optimized_co2":"Optimized CO₂ (kg)","co2_saved":"CO₂ saved (kg)","co2_pct":"CO₂ saving (%)"}
    return pd.DataFrame([{"Metric":labels[k],"Value":v} for k,v in m.items() if k in labels])
def xlsx(m):
    b=io.BytesIO(); dataframe(m).to_excel(b,index=False,engine="openpyxl",sheet_name="Route Metrics");return b.getvalue()
