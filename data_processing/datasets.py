from database.db import execute,query
from data_processing.validation import normalize
def create_dataset(name,source,user,description=""):
    execute("INSERT INTO datasets(name,source_type,created_by,description) VALUES(%s,%s,%s,%s)",(name,source,user,description)); return query("SELECT MAX(id) id FROM datasets")[0]["id"]
def save_locations(df,dataset_id):
    for _,r in normalize(df).iterrows(): execute("INSERT INTO delivery_locations(dataset_id,delivery_id,location_name,address,city,state,pincode,latitude,longitude,package_weight,priority,status) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)",(dataset_id,r.delivery_id,r.location_name,r.address,r.city,r.state,r.pincode,float(r.latitude),float(r.longitude),float(r.package_weight),r.priority,r.status))
def list_datasets(): return query("SELECT d.id,d.name,d.source_type,d.description,d.created_at,COUNT(l.id) location_count FROM datasets d LEFT JOIN delivery_locations l ON l.dataset_id=d.id GROUP BY d.id ORDER BY d.created_at DESC")
def load_dataset(dataset_id):
    import pandas as pd
    return pd.DataFrame(query("SELECT delivery_id,location_name,address,city,state,pincode,latitude,longitude,package_weight,priority,status FROM delivery_locations WHERE dataset_id=%s ORDER BY id",(dataset_id,)))
