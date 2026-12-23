import pandas as pd
REQUIRED=["delivery_id","location_name","address","latitude","longitude"]
def validate_delivery_csv(df):
    errors=[]
    missing=[c for c in REQUIRED if c not in df.columns]
    if missing: return ["Missing required columns: "+", ".join(missing)]
    if df.empty: errors.append("The uploaded CSV is empty.")
    if df.delivery_id.duplicated().any(): errors.append("Duplicate delivery_id values were found.")
    lat=pd.to_numeric(df.latitude,errors="coerce");lon=pd.to_numeric(df.longitude,errors="coerce")
    if lat.isna().any(): errors.append("Latitude contains missing/non-numeric values.")
    if lon.isna().any(): errors.append("Longitude contains missing/non-numeric values.")
    if ((lat<-90)|(lat>90)).any(): errors.append("Latitude must be between -90 and 90.")
    if ((lon<-180)|(lon>180)).any(): errors.append("Longitude must be between -180 and 180.")
    return errors
def normalize(df):
    x = df.copy()

    # Add optional columns if they are not present
    defaults = {
        "city": "",
        "state": "",
        "pincode": "",
        "package_weight": 1.0,
        "priority": "Normal",
        "status": "Pending"
    }

    for column, default_value in defaults.items():
        if column not in x.columns:
            x[column] = default_value

    # Convert numeric fields
    x["latitude"] = pd.to_numeric(x["latitude"], errors="coerce")
    x["longitude"] = pd.to_numeric(x["longitude"], errors="coerce")
    x["package_weight"] = (
        pd.to_numeric(x["package_weight"], errors="coerce")
        .fillna(1.0)
    )

    # Convert Pandas NaN values to Python None.
    # MySQL connector stores Python None as SQL NULL.
    x = x.astype(object).where(pd.notna(x), None)

    return x
