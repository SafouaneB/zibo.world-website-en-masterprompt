// Land polygons (Natural Earth, public domain, through world-atlas) -> GeoJSON for earth_tex.py
import fs from 'fs'; import { feature } from 'topojson-client'
const w = JSON.parse(fs.readFileSync('node_modules/world-atlas/land-50m.json')); fs.writeFileSync(process.argv[2], JSON.stringify(feature(w, w.objects.land)))
