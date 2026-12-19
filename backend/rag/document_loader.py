"""Official government agricultural scheme documents & permitted PDF/HTML extractor."""

from __future__ import annotations

from dataclasses import dataclass, field
from urllib.parse import urlparse

import pymupdf
import requests
from bs4 import BeautifulSoup

PERMITTED_OFFICIAL_DOMAINS = (
    "agriwelfare.gov.in",
    "www.myscheme.gov.in",
    "myscheme.gov.in",
    "pmkisan.gov.in",
    "pmfby.gov.in",
    "raitamitra.karnataka.gov.in",
)


@dataclass
class SchemeDocument:
    scheme_id: str
    scheme_name: str
    department: str
    category: str
    source_url: str
    effective_date: str
    summary: str
    eligibility: str
    benefits: str
    application_procedure: str
    required_documents: list[str] = field(default_factory=list)
    deadline_info: str = "Ongoing / check official portal for seasonal cut-off dates"
    content: str = ""


VERIFIED_OFFICIAL_SCHEMES: list[SchemeDocument] = [
    SchemeDocument(
        scheme_id="pm-kisan",
        scheme_name="Pradhan Mantri Kisan Samman Nidhi (PM-KISAN)",
        department="Ministry of Agriculture & Farmers Welfare, Government of India",
        category="Income Support",
        source_url="https://pmkisan.gov.in/",
        effective_date="2019-02-24",
        summary=(
            "PM-KISAN is a Central Sector scheme providing direct income support to landholding "
            "farmer families across India to supplement financial needs for agricultural inputs."
        ),
        eligibility=(
            "All landholding farmer families having cultivable landholding in their names, subject to "
            "exclusion criteria (institutional landholders, constitutional post holders, serving/retired "
            "government employees above Group D/MTS, income tax payers, and registered professionals)."
        ),
        benefits=(
            "Direct Benefit Transfer (DBT) of Rs. 6,000 per year into Aadhaar-seeded bank accounts, "
            "released in three equal four-monthly installments of Rs. 2,000 each."
        ),
        application_procedure=(
            "Register online at pmkisan.gov.in via 'New Farmer Registration', through Common Service "
            "Centres (CSCs), or via State Nodal Officers/Patwari. Complete mandatory e-KYC (OTP/biometric/face)."
        ),
        required_documents=[
            "Aadhaar Card (mandatory for e-KYC)",
            "Land ownership records / RTC / Khatauni",
            "Aadhaar-seeded active Bank Account details",
            "Mobile number linked to Aadhaar",
        ],
        deadline_info="Ongoing registration; installment cut-offs depend on state e-KYC & land seeding verification.",
    ),
    SchemeDocument(
        scheme_id="pmfby",
        scheme_name="Pradhan Mantri Fasal Bima Yojana (PMFBY)",
        department="Department of Agriculture & Farmers Welfare, Government of India",
        category="Crop Insurance",
        source_url="https://pmfby.gov.in/",
        effective_date="2016-01-13",
        summary=(
            "PMFBY provides affordable comprehensive crop insurance against non-preventable natural risks "
            "from pre-sowing to post-harvest losses due to drought, flood, hailstorm, pests, and diseases."
        ),
        eligibility=(
            "All farmers including sharecroppers and tenant farmers growing notified crops in notified "
            "areas who have an insurable interest in the crop. Voluntary for both loanee and non-loanee farmers."
        ),
        benefits=(
            "Maximum farmer premium share capped at 2% of sum insured for Kharif food/oilseed crops, "
            "1.5% for Rabi crops, and 5% for annual commercial/horticultural crops; remaining actuarial "
            "premium is subsidized by Central and State Governments."
        ),
        application_procedure=(
            "Apply online at pmfby.gov.in, via nearest Bank/PACs branch, CSCs, or the Crop Insurance mobile app "
            "before the notified seasonal cut-off date."
        ),
        required_documents=[
            "Aadhaar Card",
            "Land possession certificate / Pahani / RTC or valid tenancy agreement",
            "Sowing certificate / crop details",
            "Bank passbook copy",
        ],
        deadline_info="Seasonal cut-off dates notified per state for Kharif (typically July) and Rabi (typically December).",
    ),
    SchemeDocument(
        scheme_id="kcc-miss",
        scheme_name="Kisan Credit Card (KCC) & Modified Interest Subvention Scheme",
        department="Ministry of Agriculture & Farmers Welfare / NABARD",
        category="Agricultural Credit",
        source_url="https://agriwelfare.gov.in/",
        effective_date="2024-04-01",
        summary=(
            "Provides timely, adequate short-term institutional credit to farmers for cultivation, "
            "post-harvest expenses, working capital, and allied animal husbandry/fisheries needs."
        ),
        eligibility=(
            "Individual/joint owner cultivators, tenant farmers, oral lessees, sharecroppers, SHGs/JLGs, "
            "and farmers engaged in animal husbandry or fisheries."
        ),
        benefits=(
            "Short-term crop loans up to Rs. 3 lakh at a subsidized 7% interest rate, with an additional "
            "3% Prompt Repayment Incentive (effective 4% per annum for timely repayment). Collateral-free "
            "limit as per RBI/bank guidelines."
        ),
        application_procedure=(
            "Apply at any scheduled commercial bank, Regional Rural Bank (RRB), cooperative bank, or via "
            "PM-KISAN / CSC KCC saturation portals with land and identity documents."
        ),
        required_documents=[
            "Completed KCC application form",
            "Aadhaar Card / PAN / Voter ID",
            "Land records (RTC / Khata / Lease proof)",
            "Passport-size photographs",
        ],
        deadline_info="Year-round application through participating banks.",
    ),
    SchemeDocument(
        scheme_id="soil-health-card",
        scheme_name="Soil Health & Fertility (Soil Health Card Scheme)",
        department="Department of Agriculture & Farmers Welfare, Government of India",
        category="Soil & Inputs",
        source_url="https://agriwelfare.gov.in/",
        effective_date="2015-02-19",
        summary=(
            "Issues crop-wise Soil Health Cards to farmers assessing 12 soil parameters (N, P, K, S, pH, EC, "
            "organic carbon, and micronutrients Zn, Fe, Cu, Mn, B) to guide balanced fertilizer use."
        ),
        eligibility="All farmers across India holding agricultural land.",
        benefits=(
            "Free or subsidized soil sample testing and crop-specific nutrient & soil amendment "
            "recommendations to reduce excess chemical fertilizer costs and improve soil fertility."
        ),
        application_procedure=(
            "Contact your Village Level Worker, Raitha Samparka Kendra (RSK), or State Soil Testing "
            "Laboratory, or view your issued card online on the national Soil Health portal."
        ),
        required_documents=[
            "Aadhaar Card / Farmer ID",
            "Land survey / plot number details",
        ],
        deadline_info="Ongoing soil sampling cycles.",
    ),
    SchemeDocument(
        scheme_id="pmksy-pdmc",
        scheme_name="Per Drop More Crop (Micro-Irrigation under PMKSY / RKVY)",
        department="Department of Agriculture & Farmers Welfare, Government of India",
        category="Irrigation",
        source_url="https://agriwelfare.gov.in/",
        effective_date="2015-07-01",
        summary=(
            "Promotes precision water-use efficiency at the farm level through Drip and Sprinkler "
            "micro-irrigation systems."
        ),
        eligibility=(
            "Farmers owning or cultivating agricultural land with an assured irrigation source; "
            "priority and higher subsidy slabs often apply for small and marginal farmers."
        ),
        benefits=(
            "Financial assistance/subsidy (typically 55% for small/marginal farmers and 45% for other farmers "
            "under Central guidelines, with top-up subsidies varying by state) for installing drip/sprinkler units."
        ),
        application_procedure=(
            "Apply through your State Agriculture/Horticulture portal (e.g., KKISAN in Karnataka) or "
            "nearest Raitha Samparka Kendra / District Horticulture Office with Aadhaar, RTC, and quotation."
        ),
        required_documents=[
            "Aadhaar Card and Farmer Registration ID (e.g., FRUITS ID in Karnataka)",
            "Land ownership document (RTC/Pahani)",
            "Water source proof and Bank Passbook",
        ],
        deadline_info="Subject to annual district budget allocation; check state portal.",
    ),
    SchemeDocument(
        scheme_id="karnataka-raitamitra",
        scheme_name="Karnataka Raita Mitra / Raitha Siri & Krishi Bhagya Services",
        department="Department of Agriculture, Government of Karnataka",
        category="State Farmer Welfare",
        source_url="https://raitamitra.karnataka.gov.in/",
        effective_date="2024-01-01",
        summary=(
            "Official portal of the Karnataka Department of Agriculture providing state subsidies on farm "
            "mechanization, micro-irrigation, seeds, Krishi Bhagya farm ponds, Raitha Siri millet incentives, "
            "and weather/pest advisories."
        ),
        eligibility=(
            "Farmers residing and cultivating agricultural land in Karnataka, registered on the FRUITS "
            "(Farmer Registration and Unified Beneficiary Information System) portal."
        ),
        benefits=(
            "Access to subsidized quality seeds, custom hiring centres for farm machinery, farm pond "
            "support under Krishi Bhagya, and state crop insurance/input subsidies as notified."
        ),
        application_procedure=(
            "Register for a FRUITS ID at your nearest Raitha Samparka Kendra (RSK) or CSC, then apply "
            "for respective departmental schemes via raitamitra.karnataka.gov.in / KKISAN."
        ),
        required_documents=[
            "FRUITS Farmer ID",
            "Aadhaar Card",
            "Karnataka Pahani / RTC",
            "Caste certificate (if claiming SC/ST category subsidy) and Bank Passbook",
        ],
        deadline_info="Seasonal notifications published on raitamitra.karnataka.gov.in.",
    ),
    SchemeDocument(
        scheme_id="myscheme-agri",
        scheme_name="myScheme National Agricultural Schemes Directory",
        department="National e-Governance Division (NeGD), Government of India",
        category="Scheme Discovery",
        source_url="https://www.myscheme.gov.in/",
        effective_date="2024-01-01",
        summary=(
            "Central government portal allowing farmers to discover eligible Central and State schemes "
            "using eligibility filters such as state, landholding size, and category."
        ),
        eligibility="Open to all Indian citizens/farmers to check personalized eligibility across schemes.",
        benefits="Single-window verified discovery of eligibility, benefits, and official application links.",
        application_procedure="Visit myscheme.gov.in, select 'Agriculture, Rural & Environment', and filter by state.",
        required_documents=["Varies by selected scheme; Aadhaar and land records commonly needed."],
        deadline_info="Depends on each individual scheme listed on myscheme.gov.in.",
    ),
]


def is_permitted_url(url: str) -> bool:
    """Verify URL belongs to one of the permitted official government domains."""
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    return any(host == domain or host.endswith("." + domain) for domain in PERMITTED_OFFICIAL_DOMAINS)


def extract_text_from_pdf_bytes(pdf_bytes: bytes) -> str:
    """Extract readable text from an official PDF document using PyMuPDF."""
    text_parts: list[str] = []
    with pymupdf.open(stream=pdf_bytes, filetype="pdf") as doc:
        for page in doc:
            txt = page.get_text("text").strip()
            if txt:
                text_parts.append(txt)
    return "\n\n".join(text_parts)


def fetch_permitted_webpage_text(url: str, timeout: int = 15) -> str:
    """Fetch and clean text from a permitted official URL without bypassing access controls."""
    if not is_permitted_url(url):
        raise ValueError(f"URL domain not in permitted official domains: {url}")

    resp = requests.get(
        url,
        headers={"User-Agent": "KrishiAI-Academic-Monitor/1.0 (+respects robots & rate limits)"},
        timeout=timeout,
    )
    resp.raise_for_status()

    content_type = resp.headers.get("Content-Type", "").lower()
    if "application/pdf" in content_type or url.lower().endswith(".pdf"):
        return extract_text_from_pdf_bytes(resp.content)

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "noscript"]):
        tag.decompose()
    lines = [line.strip() for line in soup.get_text(separator="\n").splitlines()]
    return "\n".join(line for line in lines if len(line) > 2)


def get_seed_scheme_documents() -> list[SchemeDocument]:
    """Return all curated verified official scheme documents with formatted full text."""
    docs: list[SchemeDocument] = []
    for item in VERIFIED_OFFICIAL_SCHEMES:
        formatted = (
            f"Scheme Name: {item.scheme_name}\n"
            f"Department: {item.department}\n"
            f"Category: {item.category}\n"
            f"Effective/Launch Date: {item.effective_date}\n"
            f"Official Source URL: {item.source_url}\n"
            f"Summary: {item.summary}\n"
            f"Eligibility: {item.eligibility}\n"
            f"Benefits: {item.benefits}\n"
            f"Application Procedure: {item.application_procedure}\n"
            f"Required Documents: {', '.join(item.required_documents)}\n"
            f"Deadlines: {item.deadline_info}\n"
        )
        docs.append(
            SchemeDocument(
                scheme_id=item.scheme_id,
                scheme_name=item.scheme_name,
                department=item.department,
                category=item.category,
                source_url=item.source_url,
                effective_date=item.effective_date,
                summary=item.summary,
                eligibility=item.eligibility,
                benefits=item.benefits,
                application_procedure=item.application_procedure,
                required_documents=item.required_documents,
                deadline_info=item.deadline_info,
                content=formatted,
            )
        )
    return docs
