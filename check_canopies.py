"""Sample registered crown centres and nearby LiDAR peaks for the model selection."""
import sys

import tifffile

from generate_map import ORIGIN, ROOT, Survey, UNITS, load, crown_name

sys.path.insert(0, str(ROOT / "geodatos"))
from export_roof_heights import calibrate, X0, Y1

SAMPLES = {
    "Vallès": [(292,485), (394,287), (437,241)],
    "Garraf": [(448,550), (482,532), (414,576), (398,592), (506,517)],
    "Pista": [(342,431), (346,452), (426,461)],
    "Paseo": [(575,156), (560,236), (555,259)],
}


def main():
    survey = Survey(ROOT / "geodatos")
    heights,_ = calibrate(tifffile.imread(ROOT / "geodatos/wms-building-heights.tif")[:,:,0])
    samples = {tuple(ref):(model,height) for pos,ref,model,height in load(ROOT / "vegetation.json")["crowns"]}
    assert set(samples) == {point for row in SAMPLES.values() for point in row}
    print("Zona      px   py   centro (m)   máx. 5×5 (m)")
    for zone, positions in SAMPLES.items():
        for px,py in positions:
            x,y = survey.pixel((px,py))
            col = int(x+ORIGIN[0]-X0)
            row = int(Y1-ORIGIN[1]-y)
            window = heights[row-2:row+3, col-2:col+3]
            assert window.shape == (5,5)
            name,expected = samples[px,py]
            assert abs(heights[row,col]-expected)<.006
            mesh = ROOT/"model_source"/(crown_name(name,expected)+".smd")
            vertices = mesh.read_text().split("triangles")[-1].splitlines()
            high = max(float(v.split()[3])/UNITS for v in vertices if v.startswith("0 "))
            assert abs(high-expected)<.001, name
            print(f"{zone:8} {px:3}  {py:3}   {heights[row,col]:8.2f}    {window.max():8.2f}")


if __name__ == "__main__":
    main()
