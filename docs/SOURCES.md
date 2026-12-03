# Data sources

- Inholland teaching dataset `data/raw/titanic.txt`, supplied by the project owner, who confirms permission to share it. The original course archive is not included. SHA-256 is recorded in `outputs/audit.json`.
- Related dataset documentation: [Vanderbilt Titanic notes](https://hbiostat.org/data/repo/titanic) and [variable dictionary](https://hbiostat.org/data/repo/ctitanic3). The schema matches titanic3; exact equality has not been independently verified.
- Historical aggregate context: base R `datasets::Titanic`, also described in [Michael Friendly's historical study](https://friendly.github.io/papers/titanic/). These aggregates are separate from the passenger extract.
- Boat design capacities: [British Wreck Commissioner's Inquiry (1912)](https://www.titanicinquiry.org/BOTInq/BOTReport/BOTRepBoats.php) and [findings](https://www.titanicinquiry.org/BOTInq/BOTReport/botRepFindings.php). Design capacities are not actual occupancy counts.

The original voyage sequence is schematic. The interactive geographic map uses a regional subset of [Natural Earth 1:110m countries](https://github.com/nvkelso/natural-earth-vector/blob/master/geojson/ne_110m_admin_0_countries.geojson) (public domain), stored locally. Port reference coordinates are approximate contemporary locations; sources are linked on map.html. No complete crew manifest, deck plan or historical imagery is included.
