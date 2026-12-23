import numpy as np
from geopy.distance import geodesic
def build_distance_matrix(df):
    coords=list(zip(df.latitude,df.longitude));n=len(coords);m=np.zeros((n,n))
    for i in range(n):
        for j in range(i+1,n): m[i,j]=m[j,i]=geodesic(coords[i],coords[j]).km
    return m
