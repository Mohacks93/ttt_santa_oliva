if game.GetMap() ~= "ttt_santa_oliva_casas" or not game.SinglePlayer() then return end

local function coords(px, py)
    return (0.1871771312326383 * px - 0.0032420223386694967 * py - 89.5069934989) / .0254,
        (-0.0032420223386694967 * px - 0.1871771312326383 * py + 66.196445696) / .0254
end

local function position(px, py, z)
    local x, y = coords(px, py)
    return Vector(x, y, z)
end

local function ground(px, py)
    return util.TraceLine({
        start = position(px, py, 1400), endpos = position(px, py, -360),
        mask = MASK_SOLID_BRUSHONLY,
    }).HitPos
end

if SERVER then
    hook.Add("Initialize", "SantaRevisionPortal", function()
        timer.Simple(3, function()
            -- Keep the physgun glow out of the plaza in this temporary test.
            for _, ply in ipairs(player.GetAll()) do ply:StripWeapons() end
            local mins, maxs = Vector(-16,-16,0), Vector(16,16,72)
            local function trace(a,b)
                return util.TraceHull({start=a,endpos=b,mins=mins,maxs=maxs,
                    mask=MASK_PLAYERSOLID,filter=player.GetAll()})
            end
            local function walk(label,x,y,xx,yy)
                local a,b = position(x,y,0),position(xx,yy,0)
                local first = trace(a+Vector(0,0,label=="porxo_down" and 430 or 395),a-Vector(0,0,20)).HitPos
                local prev = first
                local n = math.ceil(a:Distance(b)/3)
                local maxrise = 0
                for i=1,n do
                    local dest = LerpVector(i/n,a,b)
                    dest.z = prev.z+17.9
                    local horiz = trace(prev+Vector(0,0,17.9),dest)
                    local down = trace(dest,dest-Vector(0,0,36))
                    if horiz.Hit or horiz.StartSolid or down.StartSolid or not down.Hit then
                        print("SANTA_HIT",label, horiz.HitPos, horiz.HitTexture, down.HitPos, down.HitTexture, horiz.HitNormal)
                        print(string.format("SANTA_ROUTE %s BLOCKED %d/%d z=%.2f",label,i,n,prev.z*.0254))
                        return
                    end
                    maxrise = math.max(maxrise,math.abs(down.HitPos.z-prev.z))
                    prev = down.HitPos
                end
                print(string.format("SANTA_ROUTE %s OK samples=%d from=%.3f to=%.3f maxstep=%.3f",
                      label,n,first.z*.0254,prev.z*.0254,maxrise*.0254))
            end
            walk("cami_1",356,631,386,615)
            walk("cami_1_inv",386,615,356,631)
            walk("cami_2",386,615,445,577)
            walk("cami_2_inv",445,577,386,615)
            walk("cami_3",445,577,493,548)
            walk("cami_3_inv",493,548,445,577)
            walk("cami_4",493,548,516,532)
            walk("cami_4_inv",516,532,493,548)
            walk("cami_5",516,532,526,518)
            walk("cami_5_inv",526,518,516,532)
            walk("cami_6",526,518,532,508)
            walk("cami_6_inv",532,508,526,518)
            walk("baixada",541,532,517,543)
            walk("baixada_inv",517,543,541,532)
            walk("enllac",517,543,510,536)
            walk("enllac_inv",510,536,517,543)
            walk("font_porxo",570,456,599,454)
            walk("font_porxo_inv",599,454,570,456)
            for _,x in ipairs({503,506,510,514,517}) do
                local endstep = util.TraceLine({start=position(x,400.8,7.28/.0254),endpos=position(x,399.2,7.28/.0254),mask=MASK_SOLID_BRUSHONLY})
                print(string.format("SANTA_RISER x=%d hit=%s material=%s",x,tostring(endstep.Hit),endstep.HitTexture or ""))
            end
            walk("rampa_peu",576.8,153,575.25,169)
            walk("rampa_tram",575.25,169,572.25,202)
            walk("rampa_alt",572.25,202,569.25,237)
            walk("rampa_final",569.25,237,565.25,287)
            walk("rampa_sortida",565.25,287,566,303)
            walk("rampa_peu_inv",575.25,169,576.8,153)
            walk("rampa_tram_inv",572.25,202,575.25,169)
            walk("rampa_alt_inv",569.25,237,572.25,202)
            walk("rampa_final_inv",565.25,287,569.25,237)
            walk("rampa_sortida_inv",566,303,565.25,287)
            walk("font_carrer",597,101,596,144)
            walk("font_banc",596,144,591,182)
            walk("font_pas",605,107,610,118)
            walk("valles_casa",284,429,296,393)
            walk("mirador_up",508,445,510,395)
            walk("mirador_down",510,395,508,445)
            walk("sw_up",305,533,362,533)
            walk("sw_down",362,533,305,533)
            walk("placeta_up",553,495,570,519)
            walk("placeta_down",570,519,553,495)
            walk("plaza",374,445,484,445)
            walk("access",484,445,508,445)
            walk("valles",280,523,288,418)
            walk("terrace",581,264,571,323)
            walk("porxo_up",578.35,386,578.35,414)
            walk("porxo_down",578.35,414,578.35,386)
            walk("passeig_a",544.8,233,548,271)
            walk("passeig_b",548,271,550,282)
            walk("passeig_c",550,282,552,295)
            walk("passeig_d",552,295,542,307)
            walk("passeig_e",542,307,514,325)
            local actor=player.GetAll()[1]
            local startPos, startAngle=actor:GetPos(),actor:EyeAngles()
            local gates={{"nord",466,237,479,247,472.5,242},
                         {"centre",447,258,459,269,453,263.5},
                         {"est",514,316,507,298,510.5,307.5}}
            for _,g in ipairs(gates) do
                g.door=ents.FindByName("porta_jocs_"..g[1])[1]
                g.a,g.b=ground(g[2],g[3]),ground(g[4],g[5])
                g.mid=position(g[6],g[7],g.door:GetPos().z+.206/.0254)
            end
            local function measure(stage)
                for _,g in ipairs(gates) do
                    local t=trace(g.a+Vector(0,0,9),g.b+Vector(0,0,9))
                    print(string.format("SANTA_GATE %s %s yaw=%.1f hit=%s clear=%s",
                        g[1],stage,math.AngleDifference(g.door:GetAngles().y,0),
                        tostring(t.Entity==g.door),tostring(not t.Hit and not t.StartSolid)))
                    if stage=="open" then walk("jocs_"..g[1],g[2],g[3],g[4],g[5]) end
                    if stage=="return" then walk("tornar_"..g[1],g[4],g[5],g[2],g[3]) end
                end
            end
            -- Deliver one real use-button command, aimed at the upper rail, per gate.
            local function press(g,side)
                local aim=g.mid
                local dir=(side==1 and g.a or g.b)-aim
                if side==0 then
                    -- Follow the rotated rail and stand on the free side, inside the opening.
                    local yaw=math.AngleDifference(g.door:GetAngles().y,0)
                    local radius=g.mid-g.door:GetPos()
                    radius:Rotate(Angle(0,yaw,0))
                    aim=g.door:GetPos()+radius
                    dir=Vector(radius.y,-radius.x,0)*(yaw>0 and 1 or -1)
                end
                dir.z=0
                local pos=aim+dir:GetNormalized()*34
                pos.z=g.door:GetPos().z-.4/.0254+3
                actor:SetPos(pos)
                local look=(aim-actor:EyePos()):Angle()
                actor:SetEyeAngles(look)
                hook.Add("StartCommand","SantaPress",function(p,cmd)
                    if p~=actor then return end
                    cmd:SetViewAngles(look)
                    cmd:SetButtons(IN_USE)
                    hook.Remove("StartCommand","SantaPress")
                end)
                -- Stand inside the arc for longer than an unobstructed sweep.
                -- Then step clear and allow a full sweep before measuring.
                local hp=actor:Health()
                timer.Simple(1.02,function()
                    print(string.format("SANTA_ACTOR %s side=%d yaw=%.1f lost=%d",
                        g[1],side,math.AngleDifference(g.door:GetAngles().y,0),hp-actor:Health()))
                    actor:SetPos(startPos)
                    actor:SetEyeAngles(startAngle)
                end)
            end
            hook.Add("PlayerUse","SantaInput",function(p,ent)
                if p==actor and ent:GetClass()=="func_door_rotating" then
                    print("SANTA_USE "..ent:GetName())
                end
            end)
            local function testSide(side)
                for index,g in ipairs(gates) do
                    timer.Simple(1.15*(index-1),function() press(g,side) end)
                end
            end
            measure("closed")
            testSide(1)
            timer.Simple(4.65,function() measure("open") testSide(0) end)
            timer.Simple(9.3,function() measure("latched") testSide(2) end)
            timer.Simple(13.95,function() measure("return") testSide(0) end)
            timer.Simple(18.6,function() measure("shut") end)
            walk("nord_gir",600,139,600,103)
            walk("nord_acces",534,119,545,103)
            walk("nord_rampa",537,120,560,103)
            walk("nord_valles",545,103,600,103)
            walk("nord_terrassa",600,103,545,103)
            walk("nord_interior",545,107,600,107)
            walk("nord_baixada",560,103,537,120)
            walk("jocs_unit",481,279,464,296)
            walk("jocs_tornada",464,296,481,279)
            walk("garraf_asc",361,573,547,471)
            walk("garraf_desc",547,471,361,573)
            walk("sw_centre",305,540,355,532)
            walk("sw_retorn",355,532,305,540)
            walk("nord_corba",550,107,583,107)
            walk("sw_sortida",357,533,359,512)
            walk("sw_entrada",359,512,357,533)
            walk("sw_pilones",288,533,311,533)
            walk("nord_roig",600,104,604,57)
            walk("nord_creu",546,104,596,65)
            walk("nord_retorn",604,57,600,104)
            walk("nord_tornada",596,65,546,104)
            walk("nord_amplada",569,82,616,82)
            walk("nord_asfalt",550,105,583,70)
            walk("nord_lateral",612,101,617,65)
            walk("nord_mestre",611,55,574,85)
            -- Sample each side of the road as well as the centre. Any open
            -- cracks or a hidden support plane in the driving lane fail here.
            local lane = {{335,577},{367,559},{400,542},{448,515},
                          {499,486},{519,475},{532,472},{548,470}}
            local samples,bad,delta=0,0,0
            for _,off in ipairs({-6,0,6}) do
                local prev=nil
                for i=2,#lane do
                    local a,b=lane[i-1],lane[i]
                    local first=position(a[1],a[2]+off,400)
                    local last=position(b[1],b[2]+off,400)
                    local n=math.ceil(first:Distance(last)/2)
                    for k=1,n do
                        local p=LerpVector(k/n,first,last)
                        local hit=util.TraceLine({start=p,endpos=p-Vector(0,0,600),mask=MASK_SOLID_BRUSHONLY})
                        if not hit.Hit or hit.HitPos.z<0 or
                            string.lower(hit.HitTexture or "")~="santa_oliva/asfalt_garraf" then
                            bad=bad+1
                            if bad<5 then print("SANTA_LANE_HIT",hit.HitTexture,hit.HitPos) end
                        end
                        if prev then delta=math.max(delta,math.abs(prev-hit.HitPos.z)) end
                        prev=hit.HitPos.z
                        samples=samples+1
                    end
                end
            end
            print(string.format("SANTA_LANE samples=%d errors=%d max_mm=%.2f",samples,bad,delta*25.4))
            for _,data in ipairs({{"mirador",481,378,531,378,4.0},{"valles",291,447,329,447,1.8},{"limit_w",281,520,201,520,12},{"limit_nord_pas",580,60,580,25,6},{"limit_n",564,141,564,35,12},{"limit_s",372,568,372,662,12}}) do
                local test=trace(position(data[2],data[3],data[6]/.0254),position(data[4],data[5],data[6]/.0254))
                print(string.format("SANTA_BARRIER %s fraction=%.4f startsolid=%s",data[1],test.Fraction,tostring(test.StartSolid)))
            end
            for _,pt in ipairs({{488,380},{530,380},{508,419},{308,533},{323,533},{360,533},{299,464},{324,464},{385,451},{552,294},{576,294},{449,480},{449,509}}) do
                local base=position(pt[1],pt[2],0)
                local tr=util.TraceLine({start=base+Vector(0,0,339),endpos=base-Vector(0,0,360),mask=MASK_SOLID_BRUSHONLY})
                print(string.format("SANTA_LEVEL %d %d %.3f",pt[1],pt[2],120+tr.HitPos.z*.0254))
            end
            -- VMF locations and Source angles of each seat, checked in check_gallery.py.
            local bins = {
                {980.60525,1448.23003,206.38153,-2.71976,-110.97541,0},
                {586.21563,1149.14844,145.19008,0.09236,-96.18673,0},
                {201.38848,870.17256,143.24177,0.34491,110.04521,0},
                {488.72653,253.14924,144.78529,0.00000,-135.99230,0},
            }
            local seats = {
                {701.03751,-1339.28562,308.66142,0.00000,-149.75308,0},
                {637.09807,-1376.56939,308.66142,0.00000,-149.75308,0},
                {573.15863,-1413.85316,308.66142,0.00000,-149.75308,0},
                {459.22400,-1480.28965,308.66142,0.00000,-149.75308,0},
                {-661.31933,-229.80743,135.68388,-0.59116,-21.68775,0},
                {-573.39975,-260.81581,137.50482,-1.04878,-21.68775,0},
                {458.79578,-249.20851,283.23844,-2.30522,-90.99230,0},
                {457.26412,-337.63865,286.79876,-2.30522,-90.99230,0},
                {957.01789,1533.40955,202.17209,-2.80065,-98.68835,0},
                {659.42290,-156.85543,278.76008,-2.27308,-90.99230,0},
                {657.50832,-267.39311,283.14836,-2.27308,-90.99230,0},
                {-895.79675,-999.74200,128.70009,0.05558,154.56375,0},
                {-815.37398,-1037.99192,128.70348,-0.00998,154.56375,0},
                {-351.11574,-1046.03316,134.94903,0.84275,209.80915,0},
                {181.42137,1185.64529,141.94687,-0.25747,46.49725,0},
                {249.02036,1258.18832,142.25785,-0.12735,46.49725,0},
                {-424.85154,484.80725,136.35865,0.62941,222.16009,0},
                {-366.44019,537.60667,137.22074,0.62477,222.16009,0},
                {226.05100,804.50859,143.50514,0.33036,110.04521,0},
                {252.65564,731.80817,144.00204,0.38775,110.04521,0},
                {302.27256,596.05235,144.98009,0.38775,110.04521,0},
                {430.07018,203.22891,144.78589,-0.00000,-143.42371,0},
                {364.95449,154.89473,144.78910,0.00316,-138.00479,0},
                {310.90942,94.57458,144.77848,0.00000,-131.22866,0},
                {260.49789,31.24294,144.77589,0.00395,-124.01122,0},
            }
            local count, low, high = 0, math.huge, -math.huge
            for index, seat in ipairs(seats) do
                local anchor = Vector(seat[1],seat[2],seat[3])
                local angle = Angle(seat[4],seat[5],seat[6])
                for _, x in ipairs({-.682,.682}) do
                    for _, y in ipairs({-.26,.26}) do
                        local foot = anchor + angle:Forward()*(x/.0254) + angle:Right()*(y/.0254)
                        local tr = util.TraceLine({start=foot+Vector(0,0,6),endpos=foot-Vector(0,0,8),
                                                   mask=MASK_SOLID_BRUSHONLY})
                        local gap = (foot.z-tr.HitPos.z)*25.4
                        if tr.Hit and not tr.StartSolid then count=count+1 end
                        if gap > 6 or gap < -18 then
                            print(string.format("SANTA_FOOT seat=%d delta=%.2f",index,gap))
                        end
                        low, high = math.min(low,gap), math.max(high,gap)
                    end
                end
            end
            print(string.format("SANTA_FEET count=%d min_mm=%.2f max_mm=%.2f",count,low,high))
            count,low,high=0,math.huge,-math.huge
            for _,bin in ipairs(bins) do
                for _,x in ipairs({-.247,.247}) do
                    local foot=Vector(bin[1],bin[2],bin[3])+Angle(bin[4],bin[5],bin[6]):Forward()*(x/.0254)
                    local tr=util.TraceLine({start=foot+Vector(0,0,6),endpos=foot-Vector(0,0,8),
                                             mask=MASK_SOLID_BRUSHONLY})
                    local gap=(foot.z-tr.HitPos.z)*25.4
                    if tr.Hit and not tr.StartSolid then count=count+1 end
                    low,high=math.min(low,gap),math.max(high,gap)
                end
            end
            print(string.format("SANTA_BINS count=%d min_mm=%.2f max_mm=%.2f",count,low,high))
            local passage = util.TraceHull({
                start = position(568, 454, 306), endpos = position(559, 406, 306),
                mins = Vector(-16,-16,0), maxs = Vector(16,16,72),
                mask = MASK_PLAYERSOLID, filter = player.GetAll(),
            })
            print(string.format("SANTA_PORTAL fraction=%.4f startsolid=%s",
                passage.Fraction, tostring(passage.StartSolid)))
            local a, b = ground(510, 267), ground(553, 267)
            local fence = util.TraceHull({
                start = a + Vector(0,0,9), endpos = b + Vector(0,0,9),
                mins = Vector(-16,-16,0), maxs = Vector(16,16,72),
                mask = MASK_PLAYERSOLID, filter = player.GetAll(),
            })
            print(string.format("SANTA_FENCE fraction=%.4f startsolid=%s",
                fence.Fraction, tostring(fence.StartSolid)))
        end)
    end)
    return
end

local shots = {
    {"01-cami", 550, 504, 209, 54, 29, 90},
    {"02-grao", 508.6, 414.65, 84, 1, 1.58, 78},
    {"03-parc", 514, 197, 242, 46, 16, 85},
    {"04-portal", 574, 485, 96, -11, 1.65, 69},
    {"05-ombra", 385, 616, 31, -1, 1.65, 88},
    {"06-costa", 488, 552, 211, 12, 1.65, 81},
    {"07-placeta", 504, 542, 10, -5, 1.69, 85},
    {"08-escala", 508, 448, 84, -19, 1.62, 79},
    {"09-mirador", 510, 392, 262, 31, 1.65, 88},
    {"10-valles", 443, 232, 317, 2, 3.04, 83},
    {"11-gronxadors", 483, 218, 278, 10, 2.01, 87},
    {"12-molles", 411, 288, 354, 10, 1.72, 81},
    {"13-font", 584, 455.5, 85, 15, 1.46, 61},
    {"14-pas", 570, 469, 98, 1, 1.55, 75},
    {"15-cruilla", 529, 477, 20, -1, 1.68, 87},
}
local index = 0
local view
local nextCapture

local function nextView()
    index = index + 1
    local selected = shots[index]
    if not selected then
        hook.Remove("CalcView", "SantaRevisionCapture")
        hook.Remove("PostRender", "SantaRevisionCapture")
        hook.Remove("HUDShouldDraw", "SantaRevisionCapture")
        hook.Remove("PreDrawViewModel", "SantaRevisionCapture")
        print("SANTA_CAPTURE_DONE " .. #shots)
        return
    end
    local floor = ground(selected[2], selected[3])
    view = {origin = floor + Vector(0,0,selected[6] / .0254),
        angles = Angle(selected[5], selected[4], 0), fov = selected[7] or 78, drawviewer = false}
    nextCapture = RealTime() + (index == 1 and 4 or 1.45)
end

hook.Add("InitPostEntity", "SantaRevisionCapture", function()
    for _, name in ipairs({"Annoy1", "Annoy2", "OpeningMenu"}) do
        timer.Remove("HintSystem_" .. name)
    end
    file.CreateDir("santa_oliva_casas")
    timer.Simple(22.5, function()
        local missing = 0
        local materials = {"arch_brick", "arrebossat", "asfalt_garraf", "asphalt", "asphalt_red", "blanc", "blau", "brick", "brot_fosc", "brot_parc", "brot_plata", "buit", "butano", "cal", "canya", "canyes", "capcada", "carril", "cirera", "coping", "corten", "cortina", "court", "dark", "dovella", "dovella_clara", "escocell", "escorca", "espiga", "fanal_gris", "flors_porxo", "font_acer", "font_crom", "font_humida", "forja_parc", "forja_porxo", "formigo", "fosa", "fosa_cantell", "fosa_sw", "franja", "fulla_ventall_0", "fulla_ventall_1", "fulla_ventall_2", "fusta", "galeria", "gelosia", "glass", "granat", "granit_sw", "grao", "grass", "grass_dry", "groc", "gual", "herba", "heura", "hill", "historic_brick", "humitat", "jonc", "lama", "lama_fosca", "lamela_cendra", "lamela_garatge", "lamela_vi", "llamborda", "llamborda_nord", "llambordi", "llauto", "llima", "llisto", "llosa", "maons", "mapa_porxo", "marc", "masonry", "metal", "ombra", "panot", "panot_sud", "paredat", "pas_roig", "persiana_fosca", "pintura_pas", "placa_carrer", "plaster_gray", "plaster_light", "plaster_ochre", "plaster_rose", "plaster_sand", "plata", "portal_pavers", "prat_jocs", "prop_diffuser", "prop_galvanized", "prop_iron", "prop_seat", "prop_wood_dark", "puerta_ferro", "puerta_llisto", "puerta_zinc", "rajola", "ratlla", "reflex", "retol_porxo", "rock_hill", "roof", "roof_aged", "roure_fumat", "saulo", "senyal_p", "senyal_pas", "senyalitzacio", "shutter", "suro_blanc", "tapia", "taulell", "tauler", "terra_jardi", "terrace", "tree_bark", "tree_leaves", "trepig_caseta_est", "trepig_caseta_oest", "trepig_gronxadors", "trepig_molla_blava", "trepig_molla_roja", "trepig_xarxa", "vi", "vial", "vidre", "vidriera", "vorada", "vorada_plana", "vorera", "walk", "walk_brick", "wood", "xapa"}
        local models = {"models/santa_oliva/alber_escala.mdl", "models/santa_oliva/alzina.mdl", "models/santa_oliva/alzina_h491.mdl", "models/santa_oliva/aparcabicis.mdl", "models/santa_oliva/aplic_porxo.mdl", "models/santa_oliva/arbrat_placeta.mdl", "models/santa_oliva/arbre_jove.mdl", "models/santa_oliva/arbre_jove_h445.mdl", "models/santa_oliva/arbre_parc.mdl", "models/santa_oliva/arbre_parc_alt.mdl", "models/santa_oliva/arc_descarrega.mdl", "models/santa_oliva/arc_valles.mdl", "models/santa_oliva/armari_escala.mdl", "models/santa_oliva/armari_font.mdl", "models/santa_oliva/balco.mdl", "models/santa_oliva/balco_clar.mdl", "models/santa_oliva/balco_doble.mdl", "models/santa_oliva/balco_obert.mdl", "models/santa_oliva/banc_llistons.mdl", "models/santa_oliva/banc_passeig.mdl", "models/santa_oliva/barana_escala.mdl", "models/santa_oliva/canal_font.mdl", "models/santa_oliva/canyissar.mdl", "models/santa_oliva/cartell_parc.mdl", "models/santa_oliva/caseta_escalada.mdl", "models/santa_oliva/clos_central_0.mdl", "models/santa_oliva/clos_central_1.mdl", "models/santa_oliva/clos_central_2.mdl", "models/santa_oliva/clos_central_3.mdl", "models/santa_oliva/clos_norte_0.mdl", "models/santa_oliva/clos_norte_1.mdl", "models/santa_oliva/clos_norte_2.mdl", "models/santa_oliva/clos_norte_3.mdl", "models/santa_oliva/clos_norte_4.mdl", "models/santa_oliva/clos_sur_0.mdl", "models/santa_oliva/clos_sur_1.mdl", "models/santa_oliva/cornisa_porxo.mdl", "models/santa_oliva/embornal_garraf.mdl", "models/santa_oliva/escala_pati.mdl", "models/santa_oliva/fanal_nord.mdl", "models/santa_oliva/fanal_paret.mdl", "models/santa_oliva/fanal_placeta.mdl", "models/santa_oliva/fanal_valles.mdl", "models/santa_oliva/finestra.mdl", "models/santa_oliva/finestra_alta.mdl", "models/santa_oliva/finestra_clara.mdl", "models/santa_oliva/finestra_lona.mdl", "models/santa_oliva/finestra_pati.mdl", "models/santa_oliva/finestral_pati.mdl", "models/santa_oliva/finestral_porxo.mdl", "models/santa_oliva/fita_porxo.mdl", "models/santa_oliva/fita_turisme.mdl", "models/santa_oliva/font_porxo.mdl", "models/santa_oliva/font_valles.mdl", "models/santa_oliva/garatge.mdl", "models/santa_oliva/garatge_clar.mdl", "models/santa_oliva/gelosia_pergola.mdl", "models/santa_oliva/gerani_rosat.mdl", "models/santa_oliva/gerani_vermell.mdl", "models/santa_oliva/graons_valles.mdl", "models/santa_oliva/gronxadors.mdl", "models/santa_oliva/herba_baixa.mdl", "models/santa_oliva/heura_paret.mdl", "models/santa_oliva/heura_penjant.mdl", "models/santa_oliva/lledoner.mdl", "models/santa_oliva/lledoner_h723.mdl", "models/santa_oliva/lledoner_h735.mdl", "models/santa_oliva/lledoner_h793.mdl", "models/santa_oliva/lledoner_h851.mdl", "models/santa_oliva/llorer_jardi.mdl", "models/santa_oliva/llum_difusor.mdl", "models/santa_oliva/malla_finestra.mdl", "models/santa_oliva/margallo_nord.mdl", "models/santa_oliva/matoll.mdl", "models/santa_oliva/mirall_garraf.mdl", "models/santa_oliva/molla_blava.mdl", "models/santa_oliva/molla_roja.mdl", "models/santa_oliva/olivera.mdl", "models/santa_oliva/olivera_placa.mdl", "models/santa_oliva/ombra_garraf.mdl", "models/santa_oliva/ombra_garraf_h723.mdl", "models/santa_oliva/ombra_garraf_h770.mdl", "models/santa_oliva/pantalla_garraf.mdl", "models/santa_oliva/paperera.mdl", "models/santa_oliva/paperera_passeig.mdl", "models/santa_oliva/pas_blau.mdl", "models/santa_oliva/pas_vianants.mdl", "models/santa_oliva/passama_east.mdl", "models/santa_oliva/passama_west.mdl", "models/santa_oliva/persiana.mdl", "models/santa_oliva/persiana_mitja.mdl", "models/santa_oliva/peu_paret.mdl", "models/santa_oliva/pilona_valles.mdl", "models/santa_oliva/placa_creu.mdl", "models/santa_oliva/placa_parking.mdl", "models/santa_oliva/plafo_parc.mdl", "models/santa_oliva/platan.mdl", "models/santa_oliva/platan_h480.mdl", "models/santa_oliva/platan_h503.mdl", "models/santa_oliva/platan_h526.mdl", "models/santa_oliva/pollancre.mdl", "models/santa_oliva/pollancre_h1281.mdl", "models/santa_oliva/pollancre_h1292.mdl", "models/santa_oliva/pollancre_h1397.mdl", "models/santa_oliva/pont_jocs.mdl", "models/santa_oliva/porta.mdl", "models/santa_oliva/porta_blanca.mdl", "models/santa_oliva/porta_capella.mdl", "models/santa_oliva/porta_fosca.mdl", "models/santa_oliva/porta_serveis.mdl", "models/santa_oliva/portic.mdl", "models/santa_oliva/registre.mdl", "models/santa_oliva/reixa.mdl", "models/santa_oliva/reixa_font.mdl", "models/santa_oliva/senyal_doble.mdl", "models/santa_oliva/senyal_placa.mdl", "models/santa_oliva/tanca_1m.mdl", "models/santa_oliva/tanca_2m.mdl", "models/santa_oliva/tapa_valles.mdl", "models/santa_oliva/test_porxo.mdl", "models/santa_oliva/ull_de_bou.mdl", "models/santa_oliva/xarxa_jocs.mdl"}
        for _, name in ipairs(materials) do
            if Material("santa_oliva/" .. name):IsError() then missing = missing + 1 end
        end
        print("SANTA_MATERIAL checked=" .. #materials .. " errors=" .. missing)
        missing = 0
        for _, name in ipairs(models) do
            local meshes = util.GetModelMeshes(name, 0)
            local triangles = 0
            for _, mesh in ipairs(meshes or {}) do
                if string.find(mesh.material or "", "santa_oliva/", 1, true) then
                    triangles = triangles + #(mesh.triangles or {}) / 3
                end
            end
            print(string.format("SANTA_MESH %s triangles=%d",name,triangles))
            if triangles < 1 then missing = missing + 1 end
        end
        print("SANTA_MODELS checked=" .. #models .. " errors=" .. missing)
        hook.Add("CalcView", "SantaRevisionCapture", function() return view end)
        hook.Add("HUDShouldDraw", "SantaRevisionCapture", function() return false end)
        hook.Add("PreDrawViewModel", "SantaRevisionCapture", function() return true end)
        nextView()
        hook.Add("PostRender", "SantaRevisionCapture", function()
            if RealTime() < nextCapture then return end
            local bytes = render.Capture({format = "jpeg", quality = 95,
                x = 0, y = 0, w = ScrW(), h = ScrH(), alpha = false})
            if not bytes then return end
            file.Write("santa_oliva_casas/" .. shots[index][1] .. ".jpg", bytes)
            nextView()
        end)
    end)
end)
