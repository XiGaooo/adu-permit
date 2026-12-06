"""
California counties (FIPS codes from Xi's Tables A1 and A2) and the county assignment rule.

Each permit gets a county in this order:
  1. STATECOUNTYFIPS, when it is a California code (06xxx).
  2. Its city's usual county (each city belongs to one county; learned from permits that have a code).
  3. A city written as a county, e.g. "KERN COUNTY" (unincorporated areas), or "CITY OF CHICO" -> CHICO.
  4. Its ZIP code's usual county.
Permits still without a California county are dropped (and counted).
"""
import pandas as pd

SOCAL = {'06037': 'Los Angeles', '06059': 'Orange', '06073': 'San Diego', '06065': 'Riverside',
         '06071': 'San Bernardino', '06111': 'Ventura', '06083': 'Santa Barbara', '06079': 'San Luis Obispo',
         '06029': 'Kern', '06025': 'Imperial'}

NORCAL_AREAS = {
    'Bay Area': {'06001': 'Alameda', '06013': 'Contra Costa', '06041': 'Marin', '06055': 'Napa',
                 '06075': 'San Francisco', '06081': 'San Mateo', '06085': 'Santa Clara', '06095': 'Solano',
                 '06097': 'Sonoma'},
    'Sacramento area': {'06067': 'Sacramento', '06113': 'Yolo', '06061': 'Placer', '06017': 'El Dorado',
                        '06101': 'Sutter', '06115': 'Yuba'},
    'Central Valley': {'06077': 'San Joaquin', '06099': 'Stanislaus', '06047': 'Merced', '06039': 'Madera',
                       '06019': 'Fresno', '06031': 'Kings', '06107': 'Tulare', '06007': 'Butte'},
    'Central Coast': {'06053': 'Monterey', '06087': 'Santa Cruz', '06069': 'San Benito'},
    'North Valley & North Coast': {'06011': 'Colusa', '06021': 'Glenn', '06103': 'Tehama', '06089': 'Shasta',
                                   '06023': 'Humboldt', '06015': 'Del Norte', '06045': 'Mendocino'},
    'Northern mountains': {'06033': 'Lake', '06105': 'Trinity', '06093': 'Siskiyou', '06049': 'Modoc',
                           '06035': 'Lassen', '06063': 'Plumas', '06091': 'Sierra'},
    'Sierra Nevada & east': {'06057': 'Nevada', '06005': 'Amador', '06009': 'Calaveras', '06109': 'Tuolumne',
                             '06043': 'Mariposa', '06003': 'Alpine', '06051': 'Mono', '06027': 'Inyo'},
}
NORCAL = {f: n for area in NORCAL_AREAS.values() for f, n in area.items()}
AREA_OF = {f: area for area, d in NORCAL_AREAS.items() for f in d}
CA = {**SOCAL, **NORCAL}
FIPS_BY_NAME = {n.upper(): f for f, n in CA.items()}
assert len(NORCAL) == 48 and len(CA) == 58


def _clean(s):
    return s.astype('string').str.strip().str.upper()


def assign_county(df):
    """Return (fips Series, how Series) for every row: how = code / city / county-name / zip / unknown."""
    fips = _clean(df['STATECOUNTYFIPS'])
    city = _clean(df['PROPERTYADDRESSCITY']).str.replace(r'^CITY OF\s+', '', regex=True)
    zipc = df['PROPERTYADDRESSZIP'].astype('string').str.extract(r'(\d{5})')[0]
    ok = fips.isin(CA.keys())
    known = pd.DataFrame({'city': city, 'zip': zipc, 'fips': fips})[ok]
    city_map = known.dropna(subset=['city']).groupby('city')['fips'].agg(lambda s: s.value_counts().index[0])
    zip_map = known.dropna(subset=['zip']).groupby('zip')['fips'].agg(lambda s: s.value_counts().index[0])

    out = fips.where(ok)
    how = pd.Series('code', index=df.index).where(ok)
    for name, guess in (('city', city.map(city_map)),
                        ('county-name', city.str.replace(r'\s+COUNTY$', '', regex=True).map(FIPS_BY_NAME)
                                        .where(city.str.endswith(' COUNTY', na=False))),
                        ('zip', zipc.map(zip_map))):
        fill = out.isna() & guess.notna()
        out[fill], how[fill] = guess[fill], name
    return out, how.fillna('unknown')
