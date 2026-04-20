"""
graph_generator.py — Fixed version

BUGS FIXED:
  BUG-1: Geocoding returns wrong country (Salem OR not Salem TN).
          Fix: append country_hint to query.
  BUG-2: OSRM annotations param wrong — was "distance" string but needs
          the query to request 'distances' key; also validate matrix is sane.
  BUG-3: No manual distance fallback when APIs fail.
  BUG-4: Node positions not normalised → nodes cluster/overlap on map.
"""
import math, random, requests, time
import networkx as nx

NOMINATIM = "https://nominatim.openstreetmap.org/search"
OSRM      = "https://router.project-osrm.org/table/v1/driving"
HEADERS   = {"User-Agent": "QuantumRouteOptimizer/2.0"}


def geocode(city: str, country_hint: str = "India") -> tuple | None:
    """FIX BUG-1: append country_hint to avoid ambiguous city names."""
    query = f"{city}, {country_hint}" if country_hint else city
    try:
        r = requests.get(NOMINATIM,
                         params={"q": query, "format": "json", "limit": 1},
                         headers=HEADERS, timeout=8)
        data = r.json()
        if data:
            return float(data[0]["lat"]), float(data[0]["lon"])
    except Exception:
        pass
    return None


def haversine(c1: tuple, c2: tuple) -> float:
    R = 6371.0
    lat1, lon1 = math.radians(c1[0]), math.radians(c1[1])
    lat2, lon2 = math.radians(c2[0]), math.radians(c2[1])
    dlat, dlon = lat2 - lat1, lon2 - lon1
    a = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return round(R * 2 * math.asin(math.sqrt(min(a, 1.0))), 2)


def osrm_distance(coords: list) -> list | None:
    """FIX BUG-2: use 'distances' key (metres) and validate result."""
    try:
        locs = ";".join(f"{lon},{lat}" for lat, lon in coords)
        r = requests.get(f"{OSRM}/{locs}",
                         params={"annotations": "distance"},
                         timeout=10)
        data = r.json()
        if data.get("code") == "Ok" and "distances" in data:
            raw = data["distances"]          # metres
            matrix = [[round(v / 1000, 2) if v else 0.0 for v in row] for row in raw]
            n = len(matrix)
            if any(matrix[i][j] > 0 for i in range(n) for j in range(n) if i != j):
                return matrix
    except Exception:
        pass
    return None


def parse_cities(city_input: str) -> list:
    for sep in ["->", "→", ","]:
        if sep in city_input:
            return [c.strip().title() for c in city_input.split(sep) if c.strip()]
    parts = [c.strip().title() for c in city_input.split("-") if c.strip()]
    return parts if len(parts) > 1 else [c.strip().title() for c in city_input.split() if c.strip()]


def _build_graph(cities, coord_list, dist_matrix):
    n = len(cities)
    G = nx.complete_graph(n)
    nx.set_node_attributes(G, {i: cities[i] for i in range(n)}, "label")
    # FIX BUG-4: normalise positions so nodes spread across canvas
    lats = [c[0] for c in coord_list]; lons = [c[1] for c in coord_list]
    lat_span = max(max(lats) - min(lats), 0.01)
    lon_span = max(max(lons) - min(lons), 0.01)
    pos = {i: ((lons[i]-min(lons))/lon_span, (lats[i]-min(lats))/lat_span) for i in range(n)}
    nx.set_node_attributes(G, pos, "pos")
    for i in range(n):
        for j in range(i+1, n):
            G[i][j]["weight"] = round(max(dist_matrix[i][j], 1.0), 2)
    return G


def build_city_graph(city_names: list, country_hint: str = "India",
                     manual_matrix: list | None = None) -> tuple:
    """
    FIX BUG-3: accepts optional manual_matrix (list[list[float]], km)
    so users can supply distances when geocoding/OSRM fails.
    """
    errors, coords = [], {}
    for city in city_names:
        coord = geocode(city, country_hint)
        time.sleep(0.4)
        if coord:
            coords[city] = coord
        else:
            coord2 = geocode(city, "")
            time.sleep(0.4)
            if coord2:
                coords[city] = coord2
                errors.append(f"'{city}': geocoded without country hint — verify location")
            else:
                errors.append(f"Could not geocode '{city}'")

    if len(coords) < 2:
        return None, coords, "Failed", errors

    cities = list(coords.keys())
    coord_list = [coords[c] for c in cities]
    n = len(cities)

    if manual_matrix is not None:
        dist_matrix = manual_matrix
        method = "Manual (user-supplied)"
    else:
        dist_matrix = osrm_distance(coord_list)
        if dist_matrix:
            method = "OSRM (road distances)"
        else:
            errors.append("OSRM unavailable — using Haversine straight-line distances")
            dist_matrix = [[haversine(coord_list[i], coord_list[j]) for j in range(n)] for i in range(n)]
            method = "Haversine (straight-line)"

    G = _build_graph(cities, coord_list, dist_matrix)
    return G, coords, method, errors


def generate_graph(n: int, seed: int = 42) -> nx.Graph:
    random.seed(seed)
    G = nx.complete_graph(n)
    for u, v in G.edges():
        G[u][v]["weight"] = random.randint(10, 200)
    pos = {i: (math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n)) for i in range(n)}
    nx.set_node_attributes(G, pos, "pos")
    nx.set_node_attributes(G, {i: f"City{i}" for i in range(n)}, "label")
    return G


def get_distance_matrix(G: nx.Graph) -> list:
    n = len(G.nodes)
    mat = [[0.0]*n for _ in range(n)]
    for u, v, d in G.edges(data=True):
        mat[u][v] = mat[v][u] = d.get("weight", 0.0)
    return mat


def graph_summary(G: nx.Graph) -> dict:
    labels = nx.get_node_attributes(G, "label")
    return {
        "nodes": [labels.get(nd, str(nd)) for nd in G.nodes],
        "num_nodes": G.number_of_nodes(),
        "num_edges": G.number_of_edges(),
        "edges": {(labels.get(u,u), labels.get(v,v)): d["weight"] for u,v,d in G.edges(data=True)},
    }