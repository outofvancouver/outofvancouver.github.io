"""Flag emojis for the country names that Google uses."""

COUNTRY_CODES = {
    # North America and the Caribbean
    "Anguilla": "AI", "Antigua & Barbuda": "AG", "Aruba": "AW", "Bahamas": "BS",
    "Barbados": "BB", "Belize": "BZ", "Bermuda": "BM", "British Virgin Islands": "VG",
    "Canada": "CA", "Caribbean Netherlands": "BQ", "Cayman Islands": "KY",
    "Costa Rica": "CR", "Cuba": "CU", "Curaçao": "CW", "Dominica": "DM",
    "Dominican Republic": "DO", "Grenada": "GD", "Guadeloupe": "GP", "Haiti": "HT",
    "Jamaica": "JM", "Martinique": "MQ", "Mexico": "MX", "Panama": "PA",
    "Puerto Rico": "PR", "Sint Maarten": "SX", "St. Kitts & Nevis": "KN",
    "St. Lucia": "LC", "St. Vincent & Grenadines": "VC", "Trinidad & Tobago": "TT",
    "Turks & Caicos Islands": "TC", "U.S. Virgin Islands": "VI", "United States": "US",
    # Europe
    "Albania": "AL", "Austria": "AT", "Belgium": "BE", "Bulgaria": "BG",
    "Croatia": "HR", "Cyprus": "CY", "Czechia": "CZ", "Denmark": "DK",
    "Estonia": "EE", "Finland": "FI", "France": "FR", "Germany": "DE",
    "Greece": "GR", "Hungary": "HU", "Iceland": "IS", "Ireland": "IE",
    "Italy": "IT", "Latvia": "LV", "Lithuania": "LT", "Luxembourg": "LU",
    "Malta": "MT", "Montenegro": "ME", "Netherlands": "NL", "Norway": "NO",
    "Poland": "PL", "Portugal": "PT", "Romania": "RO", "Russia": "RU",
    "Serbia": "RS", "Slovakia": "SK", "Slovenia": "SI", "Spain": "ES",
    "Sweden": "SE", "Switzerland": "CH", "Türkiye": "TR", "Ukraine": "UA",
    "United Kingdom": "GB",
    # Asia
    "Armenia": "AM", "Azerbaijan": "AZ", "Bahrain": "BH", "Bangladesh": "BD",
    "Cambodia": "KH", "China": "CN", "Georgia": "GE", "Hong Kong": "HK",
    "India": "IN", "Indonesia": "ID", "Israel": "IL", "Japan": "JP",
    "Jordan": "JO", "Kazakhstan": "KZ", "Kuwait": "KW", "Laos": "LA",
    "Lebanon": "LB", "Macao": "MO", "Malaysia": "MY", "Maldives": "MV",
    "Mongolia": "MN", "Nepal": "NP", "Oman": "OM", "Pakistan": "PK",
    "Philippines": "PH", "Qatar": "QA", "Saudi Arabia": "SA", "Singapore": "SG",
    "South Korea": "KR", "Sri Lanka": "LK", "Taiwan": "TW", "Thailand": "TH",
    "United Arab Emirates": "AE", "Uzbekistan": "UZ", "Vietnam": "VN",
    # Oceania
    "Australia": "AU", "Cook Islands": "CK", "Fiji": "FJ", "French Polynesia": "PF",
    "Guam": "GU", "Micronesia": "FM", "New Caledonia": "NC", "New Zealand": "NZ",
    "Niue": "NU", "Northern Mariana Islands": "MP", "Palau": "PW",
    "Papua New Guinea": "PG", "Samoa": "WS", "Solomon Islands": "SB", "Tonga": "TO",
    "Vanuatu": "VU",
}
REGIONAL_INDICATOR_A = ord("🇦")


def flag(country):
    """The country's flag, or an empty string if it isn't listed above."""
    code = COUNTRY_CODES.get(country, "")
    return "".join(chr(REGIONAL_INDICATOR_A + ord(letter) - ord("A")) for letter in code)
