# Live checklist (do this before submitting)
1. `/api/status/` answers and the header shows "API connected".
2. Autocomplete returns places; pick two cities about 300 miles apart.
3. Analyze at 25 mi. Count the routes and read any notices.
4. Compare one checkpoint's wind with the Open-Meteo website for that place and arrival hour.
5. Move the slider to +24h and +48h; switch Wind / Rain / Snow.
6. Try a 2,000+ mile trip at 10 mi and watch for rate-limit messages.
7. With a TomTom key, confirm the footer says "TomTom Routing (truck)".
8. Check the basemap loads, then repeat on a phone.

# Loom outline (about 7 minutes)
| Time | Show | Say |
|---|---|---|
| 0:00 | Dashboard | The problem: safest route by weather at arrival time and load weight |
| 0:45 | Form, autocomplete, validation | Inputs and error handling |
| 1:30 | Analyze, recommendation panel | The four priorities and why this route won |
| 2:30 | Map, popups, legend | Checkpoints follow road geometry; individual and overall risk |
| 3:15 | Change load 25,000 → 45,000 lb on a windy corridor | Load rules |
| 4:00 | Heatmap, slider, play | Same hourly data, no extra requests, unavailable is not safe |
| 4:45 | `risk_engine.py`, `recommendation_engine.py` | Boundary choices and the No Travel interpretation |
| 5:45 | `routing_service.py`, tests running | Three routes without faking; test coverage |
| 6:30 | README limitations | What is next: truck profile, rest breaks |

For the load demo, pick a day with real wind (check a wind forecast map first); calm weather shows every route as Low.
