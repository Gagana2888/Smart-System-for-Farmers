import re
import unicodedata

# Current agriculture/farmer schemes sourced from official Government of India
# scheme lists and official government scheme portals.
# Keep application/detail URLs official; do not use third-party links.

SCHEME_CATALOG = [
    {
        "name": "PM-KISAN Samman Nidhi",
        "aliases": ["pm kisan", "pm-kisan", "pmkisan", "kisan samman nidhi"],
        "benefit": "Eligible landholding farmer families receive ₹6,000 per year in three equal installments, subject to scheme rules and exclusions.",
        "eligibility": "Eligible landholding farmer families, subject to the scheme guidelines and exclusion categories.",
        "url": "https://pmkisan.gov.in/",
    },
    {
        "name": "Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        "aliases": ["pmfby", "pm fasal bima", "fasal bima", "crop insurance"],
        "benefit": "Provides crop insurance protection against specified crop losses caused by notified risks such as natural calamities, pests and diseases.",
        "eligibility": "Farmers growing notified crops in notified areas, according to the applicable PMFBY guidelines.",
        "url": "https://pmfby.gov.in/",
    },
    {
        "name": "Kisan Credit Card (KCC)",
        "aliases": ["kcc", "kisan credit card", "credit card for farmers"],
        "benefit": "Provides timely agricultural credit for cultivation and eligible allied or related farming needs through participating banks.",
        "eligibility": "Eligible farmers can apply through participating banks and financial institutions under applicable KCC guidelines.",
        "url": "https://www.myscheme.gov.in/schemes/kcc",
    },
    {
        "name": "PM-KUSUM",
        "aliases": ["pm kusum", "pm-kusum", "kusum", "solar pump", "solar pumps"],
        "benefit": "Supports deployment of solar energy systems for agriculture, including solar pumps, under the scheme components and state implementation rules.",
        "eligibility": "Eligibility and implementation depend on the applicable PM-KUSUM component and state/UT guidelines.",
        "url": "https://www.myscheme.gov.in/schemes/pm-kusum",
    },
    {
        "name": "Soil Health & Fertility / Soil Health Card",
        "aliases": ["soil health card", "soil card", "soil health", "soil fertility"],
        "benefit": "Supports soil testing and soil-health information to help farmers make better nutrient and fertilizer decisions.",
        "eligibility": "Farmers can access soil testing and soil-health services according to the applicable programme and local implementation.",
        "url": "https://soilhealth.dac.gov.in/",
    },
    {
        "name": "Agriculture Infrastructure Fund (AIF)",
        "aliases": ["aif", "agriculture infrastructure fund", "farm infrastructure"],
        "benefit": "Provides financing support for eligible agriculture infrastructure projects and post-harvest management infrastructure.",
        "eligibility": "Eligible beneficiaries and projects are covered according to AIF guidelines.",
        "url": "https://agriinfra.dac.gov.in/",
    },
    {
        "name": "Paramparagat Krishi Vikas Yojana (PKVY)",
        "aliases": ["pkvy", "paramparagat krishi vikas yojana", "organic farming scheme"],
        "benefit": "Supports promotion of organic and natural-resource-based farming through eligible clusters and programme activities.",
        "eligibility": "Farmers participating through eligible clusters and implementation arrangements under the scheme guidelines.",
        "url": "https://www.myscheme.gov.in/",
    },
    {
        "name": "Per Drop More Crop (PDMC)",
        "aliases": ["pdmc", "per drop more crop", "micro irrigation", "drip irrigation", "sprinkler"],
        "benefit": "Promotes efficient use of irrigation water, including micro-irrigation systems such as drip and sprinkler irrigation.",
        "eligibility": "Eligible farmers can receive support according to applicable component and state implementation guidelines.",
        "url": "https://www.myscheme.gov.in/",
    },
    {
        "name": "National Mission on Natural Farming (NMNF)",
        "aliases": ["nmnf", "natural farming", "natural farming mission"],
        "benefit": "Promotes natural farming practices and supports farmers and clusters adopting the programme approach.",
        "eligibility": "Eligibility and benefits follow the applicable programme and state implementation guidelines.",
        "url": "https://www.myscheme.gov.in/",
    },
    {
        "name": "Pradhan Mantri Kisan Maandhan Yojana (PM-KMY)",
        "aliases": ["pm kmy", "pm-kmy", "kisan maandhan", "kisan pension"],
        "benefit": "Provides a contributory pension framework for eligible small and marginal farmers subject to scheme conditions.",
        "eligibility": "Eligible small and marginal farmers meeting the applicable age and scheme conditions.",
        "url": "https://www.myscheme.gov.in/",
    },
]

# The Government's myScheme platform is the live discovery layer for schemes.
# It currently covers Central and State/UT schemes and adds schemes over time.
LIVE_SCHEME_PORTAL = "https://www.myscheme.gov.in/"
AGRICULTURE_SCHEME_PORTAL = "https://www.myscheme.gov.in/"

# myScheme is the official live discovery portal. We intentionally do NOT scrape
# its pages from the app: its current Terms of Use prohibit unauthorized bots
# or automatic copying. The app therefore links farmers directly to the live
# portal for the complete, continuously maintained scheme database.
LIVE_PORTAL_NOTE = (
    "Live official scheme discovery is available through myScheme. "
    "The portal combines Central and State/UT schemes and provides scheme "
    "details, eligibility and application navigation."
)


def _normalize(text):
    if not text:
        return ""
    text = unicodedata.normalize("NFKC", str(text)).lower().strip()
    text = re.sub(r"[^a-z0-9\s-]", " ", text)
    return re.sub(r"\s+", " ", text)


SCHEME_TRANSLATIONS_KN = {
    "PM-KISAN Samman Nidhi": {
        "name": "ಪಿಎಂ-ಕಿಸಾನ್ ಸಮ್ಮಾನ್ ನಿಧಿ (PM-KISAN)",
        "benefit": "ಅರ್ಹ ಭೂಮಾಲೀಕ ರೈತ ಕುಟುಂಬಗಳಿಗೆ ಯೋಜನೆಯ ನಿಯಮಗಳಿಗೆ ಒಳಪಟ್ಟು ವರ್ಷಕ್ಕೆ ₹6,000 ಅನ್ನು ಮೂರು ಸಮಾನ ಕಂತುಗಳಲ್ಲಿ ನೀಡಲಾಗುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಭೂಮಾಲೀಕ ರೈತ ಕುಟುಂಬಗಳು.",
    },
    "Pradhan Mantri Fasal Bima Yojana (PMFBY)": {
        "name": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಫಸಲ್ ಬೀಮಾ ಯೋಜನೆ (PMFBY)",
        "benefit": "ಪ್ರಕೃತಿ ವಿಕೋಪಗಳು, ಕೀಟಗಳು ಮತ್ತು ರೋಗಗಳಿಂದ ಉಂಟಾಗುವ ಬೆಳೆ ನಷ್ಟಕ್ಕೆ ಬೆಳೆ ವಿಮೆ ರಕ್ಷಣೆಯನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ಅಧಿಸೂಚಿತ ಪ್ರದೇಶಗಳಲ್ಲಿ ಅಧಿಸೂಚಿತ ಬೆಳೆಗಳನ್ನು ಬೆಳೆಯುವ ರೈತರು.",
    },
    "Kisan Credit Card (KCC)": {
        "name": "ಕಿಸಾನ್ ಕ್ರೆಡಿಟ್ ಕಾರ್ಡ್ (KCC)",
        "benefit": "ಕೃಷಿ ಮತ್ತು ಸಂಬಂಧಿತ ಅಗತ್ಯಗಳಿಗಾಗಿ ಭಾಗವಹಿಸುವ ಬ್ಯಾಂಕ್‌ಗಳ ಮೂಲಕ ಸಮಯೋಚಿತ ಕೃಷಿ ಸಾಲವನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "KCC ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು ಬ್ಯಾಂಕ್‌ಗಳ ಮೂಲಕ ಅರ್ಜಿ ಸಲ್ಲಿಸಬಹುದು.",
    },
    "PM-KUSUM": {
        "name": "ಪಿಎಂ-ಕುಸುಮ್ ಯೋಜನೆ (PM-KUSUM)",
        "benefit": "ಕೃಷಿಗಾಗಿ ಸೌರ ಪಂಪ್‌ಗಳು ಸೇರಿದಂತೆ ಸೌರಶಕ್ತಿ ವ್ಯವಸ್ಥೆಗಳ ಅಳವಡಿಕೆಗೆ ನೆರವು ನೀಡುತ್ತದೆ.",
        "eligibility": "PM-KUSUM ಘಟಕಗಳು ಮತ್ತು ರಾಜ್ಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "Soil Health & Fertility / Soil Health Card": {
        "name": "ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಕಾರ್ಡ್ ಯೋಜನೆ",
        "benefit": "ರೈತರು ಉತ್ತಮ ಪೋಷಕಾಂಶ ಮತ್ತು ಗೊಬ್ಬರ ನಿರ್ಧಾರಗಳನ್ನು ತೆಗೆದುಕೊಳ್ಳಲು ಮಣ್ಣಿನ ಪರೀಕ್ಷೆ ಮತ್ತು ಮಣ್ಣಿನ ಆರೋಗ್ಯ ಮಾಹಿತಿಯನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ನಿಯಮಗಳ ಪ್ರಕಾರ ರೈತರು ಮಣ್ಣು ಪರೀಕ್ಷಾ ಸೇವೆಗಳನ್ನು ಪಡೆಯಬಹುದು.",
    },
    "Agriculture Infrastructure Fund (AIF)": {
        "name": "ಕೃಷಿ ಮೂಲಸೌಕರ್ಯ ನಿಧಿ (AIF)",
        "benefit": "ಕೃಷಿ ಮೂಲಸೌಕರ್ಯ ಮತ್ತು ಕೊಯ್ಲು ನಂತರದ ನಿರ್ವಹಣಾ ಯೋಜನೆಗಳಿಗೆ ಹಣಕಾಸು ನೆರವು ನೀಡುತ್ತದೆ.",
        "eligibility": "AIF ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಫಲಾನುಭವಿಗಳು ಮತ್ತು ಯೋಜನೆಗಳು.",
    },
    "Paramparagat Krishi Vikas Yojana (PKVY)": {
        "name": "ಪರಂಪರಾಗತ ಕೃಷಿ ವಿಕಾಸ ಯೋಜನೆ (PKVY)",
        "benefit": "ಸಾವಯವ ಮತ್ತು ನೈಸರ್ಗಿಕ ಸಂಪನ್ಮೂಲ ಆಧಾರಿತ ಕೃಷಿಯನ್ನು ಉತ್ತೇಜಿಸಲು ಬೆಂಬಲ ನೀಡುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ಕ್ಲಸ್ಟರ್‌ಗಳ ಮೂಲಕ ಭಾಗವಹಿಸುವ ರೈತರು.",
    },
    "Per Drop More Crop (PDMC)": {
        "name": "ಪ್ರತಿ ಹನಿ ಹೆಚ್ಚು ಬೆಳೆ (PDMC)",
        "benefit": "ಹನಿ ನೀರಾವರಿ ಮತ್ತು ತುಂತುರು ನೀರಾವರಿ ಸೇರಿದಂತೆ ನೀರಿನ ದಕ್ಷ ಬಳಕೆಯನ್ನು ಉತ್ತೇಜಿಸುತ್ತದೆ.",
        "eligibility": "ರಾಜ್ಯ ಅನುಷ್ಠಾನ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "National Mission on Natural Farming (NMNF)": {
        "name": "ರಾಷ್ಟ್ರೀಯ ನೈಸರ್ಗಿಕ ಕೃಷಿ ಮಿಷನ್ (NMNF)",
        "benefit": "ನೈಸರ್ಗಿಕ ಕೃಷಿ ಪದ್ಧತಿಗಳನ್ನು ಉತ್ತೇಜಿಸುತ್ತದೆ ಮತ್ತು ರೈತರಿಗೆ ಬೆಂಬಲ ನೀಡುತ್ತದೆ.",
        "eligibility": "ಯೋಜನೆ ಮತ್ತು ರಾಜ್ಯ ಮಾರ್ಗಸೂಚಿಗಳ ಪ್ರಕಾರ ಅರ್ಹ ರೈತರು.",
    },
    "Pradhan Mantri Kisan Maandhan Yojana (PM-KMY)": {
        "name": "ಪ್ರಧಾನ ಮಂತ್ರಿ ಕಿಸಾನ್ ಮಾನ್‌ಧನ್ ಯೋಜನೆ (PM-KMY)",
        "benefit": "ಅರ್ಹ ಸಣ್ಣ ಮತ್ತು ಅತಿ ಸಣ್ಣ ರೈತರಿಗೆ ಪಿಂಚಣಿ ಸೌಲಭ್ಯವನ್ನು ಒದಗಿಸುತ್ತದೆ.",
        "eligibility": "ನಿಗದಿತ ವಯಸ್ಸು ಮತ್ತು ಯೋಜನೆಯ ಷರತ್ತುಗಳನ್ನು ಪೂರೈಸುವ ಸಣ್ಣ ಮತ್ತು ಅತಿ ಸಣ್ಣ ರೈತರು.",
    },
}


def get_localized_scheme(scheme, language="English"):
    """Return a copy of scheme with Kannada fields when Kannada is selected."""
    if not scheme:
        return None
    if language != "ಕನ್ನಡ":
        return scheme
    kn = SCHEME_TRANSLATIONS_KN.get(scheme["name"])
    if not kn:
        return scheme
    return {
        **scheme,
        "name": kn["name"],
        "benefit": kn["benefit"],
        "eligibility": kn["eligibility"],
    }


def get_all_schemes(language="English"):
    """Return the verified farmer/agriculture scheme catalog used by the app."""
    if language == "ಕನ್ನಡ":
        return [get_localized_scheme(s, language) for s in SCHEME_CATALOG]
    return SCHEME_CATALOG.copy()


def get_scheme_info(query):
    """Find a scheme from a farmer's natural-language query."""
    q = _normalize(query)
    if not q:
        return None

    # Exact alias/name match first.
    for scheme in SCHEME_CATALOG:
        names = [scheme["name"]] + scheme.get("aliases", [])
        for name in names:
            n = _normalize(name)
            if q == n or n in q:
                return scheme

    # Keyword overlap for natural queries such as "tell me about crop insurance".
    best = None
    best_score = 0
    q_words = set(q.split())
    for scheme in SCHEME_CATALOG:
        for name in [scheme["name"]] + scheme.get("aliases", []):
            words = set(_normalize(name).split())
            score = len(words & q_words)
            if score > best_score:
                best = scheme
                best_score = score

    return best if best_score >= 2 else None


def format_scheme(scheme, language="English"):
    if not scheme:
        return None

    localized = get_localized_scheme(scheme, language)

    if language == "ಕನ್ನಡ":
        return (
            f"🏛 ಯೋಜನೆ: {localized['name']}\n\n"
            f"💰 ಪ್ರಯೋಜನ: {localized['benefit']}\n\n"
            f"👨‍🌾 ಅರ್ಹತೆ: {localized['eligibility']}\n\n"
            f"🔗 ಅಧಿಕೃತ ವಿವರಗಳು / ಅರ್ಜಿ: {localized['url']}"
        )

    return (
        f"🏛 Scheme: {localized['name']}\n\n"
        f"💰 Benefit: {localized['benefit']}\n\n"
        f"👨‍🌾 Eligibility: {localized['eligibility']}\n\n"
        f"🔗 Official details / application: {localized['url']}"
    )


def get_live_portal_url():
    """Return the official live scheme-discovery portal."""
    return LIVE_SCHEME_PORTAL


def get_live_portal_note(language="English"):
    if language == "ಕನ್ನಡ":
        return (
            "ಲೈವ್ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳನ್ನು ನೋಡಲು ಅಧಿಕೃತ myScheme ಪೋರ್ಟಲ್ ಬಳಸಿ. "
            "ಇದು ಕೇಂದ್ರ ಮತ್ತು ರಾಜ್ಯ/ಕೇಂದ್ರಾಡಳಿತ ಪ್ರದೇಶಗಳ ಯೋಜನೆಗಳನ್ನು ಒಳಗೊಂಡಿದೆ."
        )
    return LIVE_PORTAL_NOTE
