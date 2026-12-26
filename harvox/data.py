"""Reference data: crops, markets, districts, and a labelled SAMPLE price set.

The sample prices below are illustrative values in realistic Agmarknet ranges,
bundled so the agent works with no API key. They are ALWAYS labelled as sample
data in speech, SMS and UI. With DATA_GOV_API_KEY set, live Agmarknet prices
replace them (see prices.py).
"""
from __future__ import annotations

SAMPLE_DATE = "26 Dec 2026"
SAMPLE_LABEL = "sample data (demo)"

# crop key -> names in English / Hindi (Devanagari) / Hinglish transliterations
CROPS: dict[str, dict] = {
    "onion":      {"en": "Onion", "hi": "प्याज़", "aliases": ["onion", "pyaaz", "pyaz", "piyaz", "kanda", "प्याज", "प्याज़", "कांदा"], "perishable": True},
    "tomato":     {"en": "Tomato", "hi": "टमाटर", "aliases": ["tomato", "tamatar", "टमाटर"], "perishable": True},
    "potato":     {"en": "Potato", "hi": "आलू", "aliases": ["potato", "aloo", "alu", "आलू", "बटाटा", "batata"], "perishable": False},
    "wheat":      {"en": "Wheat", "hi": "गेहूं", "aliases": ["wheat", "gehun", "gehu", "गेहूं", "गेहूँ"], "perishable": False},
    "soybean":    {"en": "Soybean", "hi": "सोयाबीन", "aliases": ["soybean", "soya", "soyabean", "सोयाबीन"], "perishable": False},
    "cotton":     {"en": "Cotton", "hi": "कपास", "aliases": ["cotton", "kapas", "कपास", "रुई"], "perishable": False},
    "maize":      {"en": "Maize", "hi": "मक्का", "aliases": ["maize", "makka", "makai", "corn", "मक्का"], "perishable": False},
    "banana":     {"en": "Banana", "hi": "केला", "aliases": ["banana", "kela", "केला"], "perishable": True},
    "grapes":     {"en": "Grapes", "hi": "अंगूर", "aliases": ["grapes", "angoor", "angur", "अंगूर"], "perishable": True},
    "arhar":      {"en": "Arhar/Tur Dal", "hi": "अरहर", "aliases": ["arhar", "tur", "toor", "अरहर", "तूर"], "perishable": False},
    "chana":      {"en": "Chana", "hi": "चना", "aliases": ["chana", "gram", "चना", "हरभरा", "harbhara"], "perishable": False},
    "groundnut":  {"en": "Groundnut", "hi": "मूंगफली", "aliases": ["groundnut", "moongphali", "mungfali", "peanut", "मूंगफली"], "perishable": False},
    "chilli":     {"en": "Green Chilli", "hi": "मिर्ची", "aliases": ["chilli", "chili", "mirchi", "mirch", "मिर्ची", "मिर्च"], "perishable": True},
    "garlic":     {"en": "Garlic", "hi": "लहसुन", "aliases": ["garlic", "lehsun", "lahsun", "लहसुन"], "perishable": False},
    "ginger":     {"en": "Ginger", "hi": "अदरक", "aliases": ["ginger", "adrak", "अदरक"], "perishable": True},
    "pomegranate":{"en": "Pomegranate", "hi": "अनार", "aliases": ["pomegranate", "anaar", "anar", "अनार"], "perishable": True},
    "sugarcane":  {"en": "Sugarcane", "hi": "गन्ना", "aliases": ["sugarcane", "ganna", "गन्ना", "ऊस", "oos"], "perishable": True},
    "paddy":      {"en": "Paddy/Rice", "hi": "धान", "aliases": ["paddy", "rice", "dhaan", "dhan", "धान", "चावल"], "perishable": False},
    "bajra":      {"en": "Bajra", "hi": "बाजरा", "aliases": ["bajra", "बाजरा", "बाजरी", "bajri"], "perishable": False},
    "jowar":      {"en": "Jowar", "hi": "ज्वार", "aliases": ["jowar", "ज्वार", "ज्वारी", "jwari"], "perishable": False},
}

# market key -> display names, state, coordinates (for distance/transport)
MARKETS: dict[str, dict] = {
    "nashik":     {"en": "Nashik", "hi": "नाशिक", "state": "Maharashtra", "lat": 19.9975, "lon": 73.7898, "aliases": ["nashik", "nasik", "नाशिक"]},
    "lasalgaon":  {"en": "Lasalgaon", "hi": "लासलगांव", "state": "Maharashtra", "lat": 20.1450, "lon": 74.2380, "aliases": ["lasalgaon", "लासलगांव", "लासलगाव"]},
    "pune":       {"en": "Pune", "hi": "पुणे", "state": "Maharashtra", "lat": 18.5204, "lon": 73.8567, "aliases": ["pune", "पुणे", "पूना"]},
    "vashi":      {"en": "Vashi (Mumbai)", "hi": "वाशी (मुंबई)", "state": "Maharashtra", "lat": 19.0771, "lon": 72.9986, "aliases": ["vashi", "mumbai", "वाशी", "मुंबई", "bombay"]},
    "nagpur":     {"en": "Nagpur", "hi": "नागपुर", "state": "Maharashtra", "lat": 21.1458, "lon": 79.0882, "aliases": ["nagpur", "नागपुर"]},
    "ahmednagar": {"en": "Ahmednagar", "hi": "अहमदनगर", "state": "Maharashtra", "lat": 19.0948, "lon": 74.7480, "aliases": ["ahmednagar", "nagar", "अहमदनगर", "ahilyanagar"]},
    "jalgaon":    {"en": "Jalgaon", "hi": "जळगांव", "state": "Maharashtra", "lat": 21.0077, "lon": 75.5626, "aliases": ["jalgaon", "जळगांव", "जलगांव"]},
    "solapur":    {"en": "Solapur", "hi": "सोलापुर", "state": "Maharashtra", "lat": 17.6599, "lon": 75.9064, "aliases": ["solapur", "सोलापुर"]},
    "kolhapur":   {"en": "Kolhapur", "hi": "कोल्हापुर", "state": "Maharashtra", "lat": 16.7050, "lon": 74.2433, "aliases": ["kolhapur", "कोल्हापुर"]},
    "latur":      {"en": "Latur", "hi": "लातूर", "state": "Maharashtra", "lat": 18.4088, "lon": 76.5604, "aliases": ["latur", "लातूर"]},
    "sambhajinagar": {"en": "Chhatrapati Sambhajinagar", "hi": "छत्रपति संभाजीनगर", "state": "Maharashtra", "lat": 19.8762, "lon": 75.3433, "aliases": ["aurangabad", "sambhajinagar", "औरंगाबाद", "संभाजीनगर"]},
    "indore":     {"en": "Indore", "hi": "इंदौर", "state": "Madhya Pradesh", "lat": 22.7196, "lon": 75.8577, "aliases": ["indore", "इंदौर"]},
    "bhopal":     {"en": "Bhopal", "hi": "भोपाल", "state": "Madhya Pradesh", "lat": 23.2599, "lon": 77.4126, "aliases": ["bhopal", "भोपाल"]},
    "lucknow":    {"en": "Lucknow", "hi": "लखनऊ", "state": "Uttar Pradesh", "lat": 26.8467, "lon": 80.9462, "aliases": ["lucknow", "लखनऊ"]},
    "kanpur":     {"en": "Kanpur", "hi": "कानपुर", "state": "Uttar Pradesh", "lat": 26.4499, "lon": 80.3319, "aliases": ["kanpur", "कानपुर"]},
    "agra":       {"en": "Agra", "hi": "आगरा", "state": "Uttar Pradesh", "lat": 27.1767, "lon": 78.0081, "aliases": ["agra", "आगरा"]},
    "ludhiana":   {"en": "Ludhiana", "hi": "लुधियाना", "state": "Punjab", "lat": 30.9010, "lon": 75.8573, "aliases": ["ludhiana", "लुधियाना"]},
    "delhi":      {"en": "Azadpur (Delhi)", "hi": "आज़ादपुर (दिल्ली)", "state": "Delhi", "lat": 28.7041, "lon": 77.1025, "aliases": ["delhi", "azadpur", "दिल्ली", "आज़ादपुर"]},
}

# District a farmer may name -> nearest market key + coordinates.
# (District names mostly coincide with market towns in our coverage area;
#  extra farming districts map to their usual mandi.)
DISTRICTS: dict[str, dict] = {
    **{k: {"market": k, "lat": v["lat"], "lon": v["lon"], "aliases": v["aliases"]} for k, v in MARKETS.items()},
    "thane":   {"market": "vashi", "lat": 19.2183, "lon": 72.9781, "aliases": ["thane", "ठाणे", "kalyan", "कल्याण"]},
    "satara":  {"market": "pune", "lat": 17.6805, "lon": 74.0183, "aliases": ["satara", "सातारा"]},
    "sangli":  {"market": "kolhapur", "lat": 16.8524, "lon": 74.5815, "aliases": ["sangli", "सांगली"]},
    "akola":   {"market": "nagpur", "lat": 20.7002, "lon": 77.0082, "aliases": ["akola", "अकोला"]},
    "amravati":{"market": "nagpur", "lat": 20.9320, "lon": 77.7523, "aliases": ["amravati", "अमरावती"]},
    "nanded":  {"market": "latur", "lat": 19.1383, "lon": 77.3210, "aliases": ["nanded", "नांदेड़"]},
    "ujjain":  {"market": "indore", "lat": 23.1765, "lon": 75.7885, "aliases": ["ujjain", "उज्जैन"]},
    "varanasi":{"market": "lucknow", "lat": 25.3176, "lon": 82.9739, "aliases": ["varanasi", "banaras", "वाराणसी", "बनारस"]},
}

# SAMPLE modal prices, Rs per quintal, by crop -> market.
# Illustrative values in realistic ranges; labelled sample everywhere.
SAMPLE_PRICES: dict[str, dict[str, int]] = {
    "onion":       {"lasalgaon": 1850, "nashik": 1780, "pune": 2100, "vashi": 2350, "ahmednagar": 1720, "jalgaon": 1690, "nagpur": 1980, "indore": 1920, "delhi": 2450},
    "tomato":      {"nashik": 1400, "pune": 1650, "vashi": 1900, "ahmednagar": 1320, "nagpur": 1550, "indore": 1480, "delhi": 2050, "agra": 1380},
    "potato":      {"agra": 1150, "kanpur": 1240, "lucknow": 1290, "delhi": 1420, "indore": 1330, "pune": 1560, "vashi": 1680, "nashik": 1490},
    "wheat":       {"ludhiana": 2425, "indore": 2380, "bhopal": 2355, "kanpur": 2410, "agra": 2395, "delhi": 2460, "nagpur": 2440, "pune": 2520},
    "soybean":     {"indore": 4650, "bhopal": 4580, "latur": 4720, "nagpur": 4690, "jalgaon": 4610, "sambhajinagar": 4660, "nashik": 4550},
    "cotton":      {"jalgaon": 7150, "nagpur": 7280, "sambhajinagar": 7090, "ahmednagar": 6980, "indore": 7240, "latur": 7120},
    "maize":       {"nashik": 2280, "ahmednagar": 2210, "indore": 2340, "bhopal": 2290, "ludhiana": 2360, "kanpur": 2320},
    "banana":      {"jalgaon": 1650, "pune": 1980, "vashi": 2240, "nashik": 1820, "indore": 1910, "nagpur": 1870},
    "grapes":      {"nashik": 5200, "pune": 5650, "vashi": 6100, "solapur": 4980, "delhi": 6400},
    "arhar":       {"latur": 9850, "nagpur": 10050, "indore": 9920, "kanpur": 10180, "bhopal": 9760},
    "chana":       {"indore": 5620, "bhopal": 5540, "latur": 5710, "kanpur": 5780, "delhi": 5890, "ahmednagar": 5490},
    "groundnut":   {"jalgaon": 6380, "solapur": 6520, "kolhapur": 6610, "indore": 6450, "ahmednagar": 6290},
    "chilli":      {"nashik": 3400, "pune": 3850, "vashi": 4300, "nagpur": 3680, "indore": 3540, "delhi": 4520},
    "garlic":      {"indore": 9200, "nashik": 8750, "pune": 9650, "vashi": 10400, "bhopal": 8980, "delhi": 10850},
    "ginger":      {"pune": 5400, "vashi": 5950, "nashik": 5120, "indore": 5280, "nagpur": 5360},
    "pomegranate": {"solapur": 6800, "nashik": 7250, "pune": 7690, "vashi": 8240, "ahmednagar": 7020, "delhi": 8560},
    "sugarcane":   {"kolhapur": 355, "pune": 348, "ahmednagar": 342, "solapur": 338, "lucknow": 370, "kanpur": 365},
    "paddy":       {"ludhiana": 2320, "kanpur": 2265, "lucknow": 2240, "nagpur": 2310, "bhopal": 2285, "delhi": 2380},
    "bajra":       {"ahmednagar": 2580, "nashik": 2640, "agra": 2690, "delhi": 2760, "indore": 2620},
    "jowar":       {"solapur": 3120, "ahmednagar": 3050, "nashik": 3180, "indore": 3240, "nagpur": 3160},
}

# SAMPLE 7-day modal-price trend (oldest -> today) for home-market sell/hold.
# Only a few series bundled; missing series = "trend unknown", never invented.
SAMPLE_TRENDS: dict[str, list[int]] = {
    "onion":  [1620, 1680, 1710, 1690, 1760, 1810, 1850],
    "tomato": [1780, 1690, 1610, 1540, 1490, 1440, 1400],
    "soybean":[4820, 4790, 4760, 4740, 4710, 4690, 4650],
    "wheat":  [2390, 2400, 2405, 2410, 2415, 2420, 2425],
    "grapes": [4850, 4920, 5010, 5080, 5140, 5180, 5200],
}
