from sustainability.emissions import fuel,co2
def test_formulas(): assert fuel(100,20)==5 and round(co2(5,2.31),2)==11.55
