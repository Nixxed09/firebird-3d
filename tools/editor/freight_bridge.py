"""Odo's Quay. Author both leaves seated. The hall rotates each around its tagged axle."""
import unreal as u
import town_kit as t
import street_kit


def build(west, east, y, floor):
    folder = "Canal/Freight"
    z = floor + 16
    half = (east - west) / 2

    def moving(actor, name):
        actor.static_mesh_component.set_mobility(u.ComponentMobility.MOVABLE)
        actor.set_editor_property("tags", [t.TAG, u.Name(name)])
        return actor

    def tube(x, cy, h, radius, length, mat, **kw):
        return t.put(t.shape["Cylinder"], x, cy, h, 0, folder,
                     (radius / 50, radius / 50, length / 100), mat=t.M[mat], **kw)

    for x, toward, leaf in ((west, 1, "QuayWest"), (east, -1, "QuayEast")):
        # The ramp crests at -2000. The gap in canal() opens onto this turn.
        bank = x - toward * 750
        lip = bank + toward * 412
        t.box(bank - toward * 18, lip, -2020, -1590, -42, 0, "ven_istrian", folder)
        t.box(bank, lip, -1630, -1590, -80, -42, "ven_mossbrick", folder, solid=False)
        t.rail(t.Face(lip, 0, 90), -2000, -1590, 0, 0)
        t.rail(t.Face(min(bank, lip), -1590, 0), 0, 412, 0, 0)
        tip = x + toward * (half - 1)
        moving(t.box(x, tip, y - 158, y + 158, z - 22, z, "iron", folder), leaf)
        for i in range(20):
            moving(t.put(t.plank(), x + toward * (i + .5) * half / 20, y, z + 2,
                         90, folder, (1.06, 1.63, 1.15), solid=False), leaf)
        for side in (-1, 1):
            edge = y + side * 150
            moving(t.box(x, tip, edge - 7, edge + 7, z, z + 14, "brass", folder, solid=False), leaf)
            moving(t.box(x, tip, edge - 10, edge + 10, z - 39, z - 20, "iron", folder, solid=False), leaf)
            # Cast-iron rack with a brass cap and a pair of flanged axle bearings.
            cy = y + side * 208
            t.box(x-39, x+39, cy-42, cy+42, floor-48, floor+68, "ven_mossbrick", folder)
            t.box(x-45, x+45, cy-48, cy+48, floor+68, floor+79, "ven_istrian", folder, solid=False)
            tube(x, cy, floor+176, 16, 198, "iron", solid=False)
            for height in (85, 262):
                tube(x, cy, floor+height, 24, 14, "brass", solid=False)
            tube(x, edge, z, 21, 39, "copper_coil", roll=90, solid=False)
            if side == -1:
                # The red pawl faces the approaching shooter. The brass outer rim stays put.
                tube(x, cy, floor+167, 64, 27, "iron", pitch=90)
                tube(x-toward*16, cy, floor+167, 58, 10, "brass", pitch=90, solid=False)
                moving(tube(x-toward*24, cy, floor+167, 47, 12, "red", pitch=90), "QuayPin")
                moving(tube(x-toward*32, cy, floor+167, 25, 5, "glow", pitch=90, solid=False), "QuayEye")
            else:
                moving(t.put(t.shape["Sphere"], x, cy, floor+303, 0, folder,
                             (.58, .58, .72), mat=t.M["glow"], solid=False), "QuayReady")
            for dx in (-20, 20):
                for dy in (-20, 20):
                    tube(x+dx, cy+dy, floor+307, 3, 84, "brass", solid=False)
            tube(x, cy, floor+307, 28, 77, "glass_lens", solid=False)
            tube(x, cy, floor+350, 33, 9, "copper", solid=False)
            tube(x, cy, floor+370, 8, 36, "brass", solid=False)
        moving(tube(x, y, z, 11, 330, "brass", roll=90, solid=False), leaf + "Axle")
        for d in (70, half - 70):
            moving(t.box(x+toward*d-7, x+toward*d+7, y-157, y+157, z+4, z+6,
                         "iron", folder, solid=False), leaf)
        t.lamp(x-toward*82, y-208, floor+205, (1.0, .41, .12), 32, 525)

    # The lockkeeper's viaduct frames the canal beyond the playable town line.
    mid = (east + west) / 2
    t.put(u.load_asset("/Game/Gothic_props_1/Static_meshes/SM_Bridge1"), mid, y-2090, -570,
          90, folder, mat=t.M["ven_istrian"], solid=False)
    for cx in (west - 750, east + 750):
        t.box(cx-420, cx+420, y-2550, y-1570, floor-45, 98, "ven_mossbrick", folder, solid=False)
        t.street_lamp(cx, y-1610, 98, True)

    # A customs clerk left the cargo tally beside the bells waiting for collection.
    bell = "/Game/Firebird/ArtKitV01/Meshes/SM_FB_Bell"
    for x, cy, span in ((west-160, y+527, 108), (east+177, y-350, 132), (east+285, y-410, 74)):
        street_kit.set_down(u, t.actors, bell, x, cy, floor, span, 15, [t.TAG], folder)
    t.crate(west-170, y+350, floor, 90, -5, 1.25)
    for name, dx, dy, size, pitch in (("Res_Book_Hardback_Paper_Brown_01", -17, 5, 43, 90),
                                      ("Res_Sto_Flask_Ceramic_Worn_01", 32, 15, 28, 0)):
        path = t.SAL + name + "/SM_" + name
        street_kit.set_down(u, t.actors, path, west-170+dx, y+350+dy, floor+93,
                            size, -17, [t.TAG], folder, pitch=pitch)
    t.log("Odo's Quay fitted between the south towpaths")
