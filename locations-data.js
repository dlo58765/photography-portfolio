// 挪威地點坐標數據
const LOCATIONS_DATA = {
    "tromso":          { lat: 69.6492, lng: 18.9553, name: "Tromsø", number: "01" },
    "kvaloya":         { lat: 69.6930, lng: 18.6160, name: "Kvaløya", number: "02" },
    "senja":           { lat: 69.5361, lng: 17.5192, name: "Senja", number: "03" },
    "frovaghamn":      { lat: 69.0761, lng: 17.0502, name: "Frovåghamn", number: "04" },
    "harstad":         { lat: 68.7933, lng: 16.5436, name: "Harstad", number: "05" },
    "svolvaer":        { lat: 68.2414, lng: 14.5711, name: "Svolvær", number: "06" },
    "trollfjord":      { lat: 68.3640, lng: 14.9550, name: "Trollfjord", number: "07" },
    "stamsund":        { lat: 68.1257, lng: 13.8580, name: "Stamsund", number: "08" },
    "mannen":          { lat: 68.2000, lng: 13.5200, name: "Mannen", number: "09" },
    "kyllingdalen":    { lat: 68.0846, lng: 13.5319, name: "Kyllingdalen", number: "10" },
    "reine":           { lat: 67.9319, lng: 13.0906, name: "Reine", number: "11" },
    "henningsvaer":    { lat: 68.1550, lng: 14.2030, name: "Henningsvær", number: "12" },
    "tjeldbergtinden": { lat: 68.2290, lng: 14.5040, name: "Tjeldbergtinden", number: "13" },
    "sortland":        { lat: 68.6931, lng: 15.4933, name: "Sortland", number: "14" },
    "narvik":          { lat: 68.4397, lng: 17.4228, name: "Narvik", number: "15" }
};

// 冰島地點坐標數據 — key 對應 Iceland/<slug>/ 資料夾名稱
const ICELAND_LOCATIONS_DATA = {
    "Reykjavík":          { lat: 64.1466, lng: -21.9426, name: "Reykjavík", number: "01" },
    "Kirkjufell":         { lat: 64.9411, lng: -23.3067, name: "Kirkjufell", number: "02" },
    "Kolugljufur canyon": { lat: 65.3556, lng: -20.5486, name: "Kolugljúfur", number: "03" },
    "Hvítserkur":         { lat: 65.6060, lng: -20.6367, name: "Hvítserkur", number: "04" },
    "Siglufjörður":       { lat: 66.1509, lng: -18.9088, name: "Siglufjörður", number: "05" },
    "Akureyri":           { lat: 65.6835, lng: -18.0878, name: "Akureyri", number: "06" },
    "Aldeyjarfoss":       { lat: 65.3661, lng: -17.3379, name: "Aldeyjarfoss", number: "07" },
    "Goðafoss":           { lat: 65.6828, lng: -17.5500, name: "Goðafoss", number: "08" },
    "Kinn":               { lat: 65.9580, lng: -17.6204, name: "Kinn", number: "09" },
    "Mývatn":             { lat: 65.6039, lng: -16.9964, name: "Mývatn", number: "10" },
    "Seyðisfjörður":      { lat: 65.2605, lng: -14.0093, name: "Seyðisfjörður", number: "11" },
    "Vestrahorn":         { lat: 64.2544, lng: -14.9928, name: "Vestrahorn", number: "12" },
    "Jökulsárlón":        { lat: 64.0784, lng: -16.2306, name: "Jökulsárlón", number: "13" },
    "Fjaðrárgljúfur":     { lat: 63.7708, lng: -18.1719, name: "Fjaðrárgljúfur", number: "14" },
    "Breiðamerkurjökull": { lat: 64.0981, lng: -16.3389, name: "Breiðamerkurjökull Ice Cave", number: "15" },
    "Vík":                { lat: 63.4194, lng: -19.0064, name: "Vík", number: "16" },
    "Sólheimajökull":     { lat: 63.5356, lng: -19.3650, name: "Sólheimajökull", number: "17" },
    "Gullfoss":           { lat: 64.3271, lng: -20.1199, name: "Gullfoss & Geysir", number: "18" }
};

// 奧地利・匈牙利地點坐標數據 — key 對應 austria/<slug>/ 資料夾名稱
const AUSTRIA_LOCATIONS_DATA = {
    "vienna":       { lat: 48.2085, lng: 16.3731, name: "Vienna",                number: "01" },
    "schonbrunn":   { lat: 48.1845, lng: 16.3122, name: "Schönbrunn",            number: "02" },
    "salzburg":     { lat: 47.7981, lng: 13.0465, name: "Salzburg",              number: "03" },
    "konigssee":    { lat: 47.5650, lng: 12.9780, name: "Königssee",             number: "04" },
    "hallstatt":    { lat: 47.5622, lng: 13.6493, name: "Hallstatt",             number: "05" },
    "rathausplatz": { lat: 48.2104, lng: 16.3588, name: "Rathausplatz, Vienna",  number: "06" },
    "budapest":     { lat: 47.5072, lng: 19.0458, name: "Budapest",              number: "07" }
};

// 上海地點坐標數據 — key 對應 shanghai/<slug>/ 資料夾名稱
const SHANGHAI_LOCATIONS_DATA = {
    "north-bund": { lat: 31.2478, lng: 121.4905, name: "North Bund",                       number: "01" },
    "the-bund":   { lat: 31.2385, lng: 121.4890, name: "The Bund",                         number: "02" },
    "jingan":     { lat: 31.2235, lng: 121.4456, name: "Jing’an Temple",                   number: "03" },
    "yuyuan":     { lat: 31.2272, lng: 121.4921, name: "Yu Garden",                        number: "04" },
    "encore":     { lat: 31.2249, lng: 121.5370, name: "Shanghai Oriental Art Center",     number: "05" }
};
