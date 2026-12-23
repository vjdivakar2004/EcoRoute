import pandas as pd
from routing.geospatial import build_distance_matrix
from routing.baseline import baseline_route,route_distance
def test_matrix():
 d=pd.DataFrame({"latitude":[12.9716,12.9352,12.9784],"longitude":[77.5946,77.6245,77.6408]});m=build_distance_matrix(d);assert m.shape==(3,3);assert (m.diagonal()==0).all()
def test_baseline():
 d=pd.DataFrame({"latitude":[12.9716,12.9352],"longitude":[77.5946,77.6245]});m=build_distance_matrix(d);r=baseline_route(2);assert r[0]==r[-1]==0;assert route_distance(r,m)>0
