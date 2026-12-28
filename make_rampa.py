"""Furniture at the north end of the upper promenade. Local dimensions in metres."""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from make_porxo import IRON, ZINC, quad
from make_streets import save, block
from make_scans import asset, material
from make_trees import compile_models


def panel():
    # A small orientation diagram of the park. The original photograph does
    # not resolve the text or the map on the information board.
    image=Image.new("RGB",(256,256),(232,222,175))
    d=ImageDraw.Draw(image)
    def label(pt,txt,sz,color):
        d.text(pt,txt,font=ImageFont.load_default(size=sz),fill=color)
    d.rectangle((0,0,255,42),fill="#536b37")
    label((9,4),"PARC DEL PORXO",19,"white")
    label((10,25),"SANTA OLIVA",12,"#e6efb8")
    d.polygon([(143,58),(168,55),(212,139),(231,155),(32,187),(41,132)],fill="#c9bc8d",outline="#726947",width=3)
    d.polygon([(113,89),(140,71),(173,120),(91,138),(78,120)],fill="#809a52")
    d.line([(137,74),(122,109),(171,120)],fill="#f3efd5",width=5)
    d.ellipse((64,134,119,166),fill="#efe7cc",outline="#917957",width=3)
    for x,y in [(51,131),(62,120),(76,109),(89,98),(98,92),(114,82),(124,75),(131,149),(156,146),(184,140)]:
        d.ellipse((x-5,y-4,x+5,y+4),fill="#506433")
    d.line([(12,185),(37,125),(138,50)],fill="#9a6441",width=3)
    d.ellipse((148,49,164,63),fill="#9f4333",outline="white",width=2)
    for i,txt in enumerate(("Vallès","Jocs","Porxo")):
        x=9+83*i
        d.rectangle((x,202,x+72,224),fill=("#67847b","#768346","#99735a")[i])
        label((x+4,205),txt,14,"white")
    label((10,233),"OLESA DE MONTSERRAT",13,"#394b24")
    asset("mapa_porxo",np.asarray(image)[::-1])
    material("mapa_porxo","mapa_porxo","metal",prop=True)
    m=[]
    block(m,"roure_fumat",0,0,.852,.91,.085,1.805)
    block(m,IRON,0,.047,1.17,.838,.021,1.115)
    quad(m,"mapa_porxo",[(-.4,.059,.632),(.4,.059,.632),(.4,.059,1.71),(-.4,.059,1.71)])
    for x in (-.41,.41):
        block(m,ZINC,x,.047,.31,.015,.013,.59)
    save("plafo_parc",m,"metal")


def fixtures():
    m=[]
    block(m,IRON,0,0,0,1.13,.052,.654)
    for side in (-1,1):
        block(m,"forja_parc",.27*side,.032,0,.527,.032,.604)
        block(m,ZINC,.050*side,.054,.03,.021,.017,.041)
        for z in (-.212,.212):
            block(m,IRON,.522*side,.049,z,.044,.024,.094)
    save("armari_font",m,"metal")
    m=[]
    block(m,IRON,0,0,-.015,.843,.113,.03)
    for y in (-.048,.048):
        block(m,"forja_parc",0,y,.001,.842,.014,.006)
    for i in range(15):
        block(m,"font_acer",-.393+.05615*i,0,.001,.017,.085,.006)
    save("canal_font",m,"metal")


if __name__=="__main__":
    panel()
    fixtures()
    compile_models(names=("plafo_parc","armari_font","canal_font"))
