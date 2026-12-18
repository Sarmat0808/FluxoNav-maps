# FluxoNav maps

Free offline maps for the FluxoNav navigator (Android phone and Wear OS watch): countries cut into their regions,
made from OpenStreetMap data, in the Mapsforge format.

Бесплатные офлайн-карты для навигатора FluxoNav (телефон и часы): страны по регионам, из данных OpenStreetMap,
в формате Mapsforge.

**[The latest maps / Свежие карты → MAPS.md](MAPS.md)** — Finland is made anew every month, on the 4th /
Финляндия собирается заново каждый месяц, 4-го числа.

## Licences / Лицензии

- **Map data © OpenStreetMap contributors** — https://www.openstreetmap.org/copyright. The map files are made available
  under the [Open Database License (ODbL) 1.0](https://opendatacommons.org/licenses/odbl/1-0/).
- Land and sea: land polygons from [osmdata.openstreetmap.de](https://osmdata.openstreetmap.de/) (© OpenStreetMap
  contributors, ODbL).
- Country extracts: [Geofabrik](https://download.geofabrik.de/) (© OpenStreetMap contributors, ODbL).
- The scripts of this repository: MIT licence ([LICENSE](LICENSE)).

## Speed cameras / Камеры скорости

`cameras.json` and `cameras-<date>.bin` in the release `catalog`: the speed cameras of the whole world from OpenStreetMap
(`highway=speed_camera` and the devices of `enforcement` relations — on the road and beside it), made once a month by the
job `cameras` of [`.github/workflows/monthly.yml`](.github/workflows/monthly.yml) from an
[Overpass](https://overpass-api.de/) query ([`tools/cameras.py`](tools/cameras.py), where the file is described). The app
downloads the file itself and finds the cameras on your way on the device: where you are is sent nowhere.
Data © OpenStreetMap contributors, ODbL.

Камеры скорости всего мира из OpenStreetMap — на дороге и рядом с ней — раз в месяц одним файлом; приложение само находит
те, что на вашем пути, на устройстве: ваше место никуда не отправляется.

## How the maps are made

[`.github/workflows/regions.yml`](.github/workflows/regions.yml), by hand for any country of
[`countries.json`](countries.json); for Finland it is started by
[`.github/workflows/monthly.yml`](.github/workflows/monthly.yml), by itself from the 4th of every month — and again on the
next days for the maps that did not come out:

1. the country's OpenStreetMap extract from Geofabrik;
2. its regions — OpenStreetMap's own administrative boundaries at the country's level
   ([`tools/regions.py`](tools/regions.py) `split`);
3. each region cut out with osmium; land and sea added from osmdata.openstreetmap.de (`land`);
4. each written as a Mapsforge map (osmosis + mapsforge-map-writer 0.25.0, label positions; the writer's standard tag
   mapping with the street of an address kept on houses and address points — [`tools/tag_mapping.py`](tools/tag_mapping.py),
   for the app's offline address search);
5. published as a release `<country>-<date>`; `catalog.json` in the release `catalog` lists the latest maps of every
   country (names, boxes, sizes, sha256, addresses), [`MAPS.md`](MAPS.md) is the same list as a page to read. A region
   whose map was not written in a run, or came out cut short, keeps its map from before in the catalogue; the input
   `regions` (ids with commas) makes only those regions again.
