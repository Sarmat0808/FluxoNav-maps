"""The map writer's tag mapping for the FluxoNav maps: the standard one of mapsforge-map-writer (the same version, taken
out of its jar) with the street of an address kept on houses and address points — addr:street, a variable value («%s»,
the writer's option tag-values=true). The FluxoNav app finds a house by its street and number without internet; without
the street on the house it has to guess it from the nearest streets (92–95 % of the addresses of a city centre).

Nothing else changes: the standard file's other variable values (heights, levels, colours: «%f») are left out, as they
are left out of the maps without tag-values; addr:street does not change when a thing appears — on a house it is not a
renderable tag, and an address point (a node with only an address) appears at zoom 17 as before.

usage: python3 tools/tag_mapping.py <the writer's tag-mapping.xml> <out.xml>
"""
import re
import sys

POI = '        <osm-tag key="addr:street" value="%s" zoom-appear="17" />'
WAY = '        <osm-tag key="addr:street" value="%s" renderable="false" />'


def main(src_path, out_path):
    text = open(src_path, encoding="utf-8").read()
    if "addr:street" in text:
        raise SystemExit("the standard tag mapping has addr:street already: look at it before changing it")
    # the variable-value tags (each «osm-tag» element on a line of its own in the standard file)
    out, dropped = re.subn(r'[ \t]*<osm-tag\b[^>]*\bvalue=["\']%[a-z]["\'][^>]*/>[ \t]*\r?\n', "", text)
    out, poi = re.subn(r"(<pois>[ \t]*\r?\n)", lambda m: m.group(1) + POI + "\n", out, count=1)
    out, way = re.subn(r"(<ways>[ \t]*\r?\n)", lambda m: m.group(1) + WAY + "\n", out, count=1)
    if poi != 1 or way != 1 or "%f" in out:
        raise SystemExit("unexpected tag mapping: pois %d, ways %d, %%f left %s" % (poi, way, "%f" in out))
    open(out_path, "w", encoding="utf-8").write(out)
    print("tag mapping: addr:street added to pois and ways, %d variable-value tags left out" % dropped)


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
