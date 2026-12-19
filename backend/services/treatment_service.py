"""Curated verified agricultural knowledge base for disease treatments and crop cultivation."""

from __future__ import annotations

from typing import Any

# Curated knowledge base aligned with ICAR / KVK / standard extension guidance.
# Note: Chemical active ingredients are listed for reference only without inventing
# unverified dosage numbers; farmers must follow official product labels and local KVK advice.
DISEASE_KNOWLEDGE_BASE: dict[str, dict[str, Any]] = {
    "Tomato___Early_blight": {
        "crop": "Tomato",
        "disease": "Early blight",
        "pathogen": "Alternaria solani (Fungus)",
        "description": (
            "Early blight is a common fungal foliar disease of tomato that starts on older, lower "
            "leaves and progresses upward during warm, humid weather."
        ),
        "symptoms": [
            "Dark brown to black spots with concentric target-like rings on older leaves",
            "Yellowing halo surrounding leaf lesions leading to premature leaf drop",
            "Dark sunken lesions near stem base or fruit calyx in severe infections",
        ],
        "prevention": [
            "Rotate tomato away from solanaceous crops (potato, brinjal, chilli) for 2-3 years",
            "Use disease-free certified seeds or resistant varieties and remove infected crop debris",
            "Space plants adequately and stake plants to improve airflow and keep foliage off the soil",
            "Irrigate at the root zone (drip/furrow) rather than overhead watering",
        ],
        "cultural_biological_control": [
            "Prune and safely destroy heavily infected lower leaves early",
            "Apply Trichoderma viride or Pseudomonas fluorescens biocontrol formulations as per label",
            "Mulch soil surface to reduce rain-splash of fungal spores onto lower foliage",
        ],
        "organic_treatments": [
            "Neem oil (azadirachtin) foliar spray as a preventive/early suppressive measure per label",
            "Copper-based organic-approved protectant formulations where locally permitted",
        ],
        "chemical_control": [
            "Approved protectant fungicides such as Mancozeb or Chlorothalonil, or labelled Azoxystrobin products, strictly following the registered product label and local KVK guidance",
        ],
        "safety_precautions": [
            "Always follow exact dosage, dilution, and pre-harvest interval printed on the official product label",
            "Wear gloves, mask, and protective eyewear while mixing or spraying",
            "Avoid spraying during high wind or right before rain to prevent drift and runoff",
        ],
        "expert_consultation": (
            "Consult your nearest Krishi Vigyan Kendra (KVK) or horticulture officer if lesions spread "
            "rapidly to stems and fruit, or if you need region-specific fungicide registration advice."
        ),
    },
    "Tomato___Late_blight": {
        "crop": "Tomato",
        "disease": "Late blight",
        "pathogen": "Phytophthora infestans (Oomycete)",
        "description": (
            "Late blight is a fast-spreading oomycete disease favored by cool, wet, and cloudy conditions "
            "that can destroy foliage and fruit quickly if unmanaged."
        ),
        "symptoms": [
            "Irregular water-soaked pale green to dark brown patches on leaves",
            "White cottony/moldy growth on leaf undersides during humid mornings",
            "Dark firm greasy rot on green or ripe tomato fruits and brown stem lesions",
        ],
        "prevention": [
            "Avoid planting tomatoes near infected potato fields",
            "Ensure good field drainage and avoid dense canopy humidity",
            "Inspect fields daily during cool, rainy, or foggy weather",
        ],
        "cultural_biological_control": [
            "Immediately uproot and bag/bury isolated severely infected plants to stop spore spread",
            "Avoid overhead irrigation and prune excess suckers for faster leaf drying",
        ],
        "organic_treatments": [
            "Preventive copper oxychloride or copper hydroxide sprays approved for organic use per label",
        ],
        "chemical_control": [
            "Registered systemic/translaminar oomycete fungicides (e.g., Cymoxanil + Mancozeb or Metalaxyl-M combinations) strictly as recommended by your local agricultural university/KVK and product label",
        ],
        "safety_precautions": [
            "Do not guess chemical rates; follow the manufacturer label and observe the mandatory waiting period before harvest",
            "Never contaminate irrigation canals or drinking water sources when rinsing sprayers",
        ],
        "expert_consultation": (
            "Late blight spreads within days during cool wet weather—contact your local KVK or plant "
            "protection officer immediately when white downy growth appears."
        ),
    },
    "Tomato___Bacterial_spot": {
        "crop": "Tomato",
        "disease": "Bacterial spot",
        "pathogen": "Xanthomonas spp. (Bacterium)",
        "description": (
            "Bacterial spot causes necrotic lesions on tomato leaves, stems, and fruits, spreading rapidly "
            "via rain splash, wind-driven rain, and contaminated tools or transplants."
        ),
        "symptoms": [
            "Small water-soaked circular spots on leaves that turn dark brown or black",
            "Lesions may drop out leaving a shot-hole appearance or cause leaf yellowing",
            "Raised scabby brown spots on green tomato fruits",
        ],
        "prevention": [
            "Use pathogen-free certified seed and inspect nursery seedlings before transplanting",
            "Avoid working in the field when foliage is wet to prevent mechanical spread",
            "Sanitize pruning tools and stakes between plots",
        ],
        "cultural_biological_control": [
            "Remove severely spotted leaves and avoid overhead sprinkler irrigation",
            "Foliar applications of Pseudomonas fluorescens bio-formulation per agricultural guidance",
        ],
        "organic_treatments": [
            "Copper-based bactericide/protectant sprays where approved for organic cultivation, per label",
        ],
        "chemical_control": [
            "Registered copper bactericides (e.g., Copper hydroxide / Copper oxychloride) per official label and local extension advisory",
        ],
        "safety_precautions": [
            "Repeated excessive copper application can accumulate in soil; apply only per label schedule",
            "Wear protective gear and avoid spraying in midday heat",
        ],
        "expert_consultation": (
            "Verify bacterial vs. fungal leaf spot with an agricultural extension specialist before choosing "
            "bactericides, as standard fungicides do not control bacterial pathogens."
        ),
    },
    "Tomato___Septoria_leaf_spot": {
        "crop": "Tomato",
        "disease": "Septoria leaf spot",
        "pathogen": "Septoria lycopersici (Fungus)",
        "description": (
            "Septoria leaf spot is a fungal disease affecting tomato foliage after fruit set, causing "
            "defoliation from the bottom up during prolonged humid weather."
        ),
        "symptoms": [
            "Numerous small circular spots with dark brown margins and tan or gray centers",
            "Tiny black fungal fruiting bodies (pycnidia) visible in the center of mature spots",
            "Lower leaves turn yellow, dry up, and drop prematurely",
        ],
        "prevention": [
            "Practice 2-3 year crop rotation and clear all tomato debris after harvest",
            "Control solanaceous weeds (like nightshade) that harbor the fungus",
            "Mulch around plants and water at soil level",
        ],
        "cultural_biological_control": [
            "Trim infected lower leaves and wash hands/tools afterward",
            "Maintain good spacing and stake plants upright",
        ],
        "organic_treatments": [
            "Approved copper-based protectant sprays or bio-fungicides per label instructions",
        ],
        "chemical_control": [
            "Label-approved protectant fungicides such as Mancozeb or Chlorothalonil following official label directions and KVK recommendations",
        ],
        "safety_precautions": [
            "Follow product label waiting periods before harvesting ripe tomatoes",
            "Use proper PPE during spraying",
        ],
        "expert_consultation": (
            "Seek advice from your local horticulture officer if defoliation exposes fruit to sunscald."
        ),
    },
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus": {
        "crop": "Tomato",
        "disease": "Tomato Yellow Leaf Curl Virus",
        "pathogen": "Begomovirus (Transmitted by Whitefly - Bemisia tabaci)",
        "description": (
            "Tomato Yellow Leaf Curl Virus (TYLCV) is a viral disease transmitted by silverleaf whiteflies "
            "that causes severe stunting and yield loss; infected plants cannot be cured with fungicides."
        ),
        "symptoms": [
            "Upward curling and cupping of young leaves with yellowing margins",
            "Stunted, bushy plant growth with reduced leaf size",
            "Flower drop and severely reduced fruit set",
        ],
        "prevention": [
            "Grow TYLCV-tolerant/resistant tomato hybrids recommended for your region",
            "Raise seedlings inside insect-proof net nurseries (40-50 mesh)",
            "Install yellow sticky traps to monitor and reduce whitefly populations early",
        ],
        "cultural_biological_control": [
            "Rogue out and destroy infected young plants early to remove virus reservoirs",
            "Control alternate weed hosts and plant barrier crops (e.g., maize/sorghum borders)",
            "Conserve natural whitefly predators such as ladybird beetles and lacewings",
        ],
        "organic_treatments": [
            "Neem oil / azadirachtin or Beauveria bassiana sprays targeting the whitefly vector per label",
        ],
        "chemical_control": [
            "No chemical cures the virus itself; vector (whitefly) management using registered insecticides (e.g., Imidacloprid or Thiamethoxam) should only be done if whitefly threshold is exceeded and strictly per label & KVK guidance",
        ],
        "safety_precautions": [
            "Avoid unnecessary broad-spectrum insecticide sprays that harm pollinators and beneficial insects",
            "Respect bee safety warnings and pre-harvest intervals on labels",
        ],
        "expert_consultation": (
            "Consult your KVK entomologist or plant virologist for region-specific whitefly IPM schedules "
            "and virus-tolerant cultivars."
        ),
    },
    "Tomato___healthy": {
        "crop": "Tomato",
        "disease": "Healthy",
        "pathogen": "None detected",
        "description": "The tomato leaf appears healthy with normal green coloration and no visible disease lesions.",
        "symptoms": ["No disease symptoms observed on the analysed leaf."],
        "prevention": [
            "Continue balanced NPK and micronutrient management based on soil test results",
            "Maintain consistent soil moisture and good field sanitation",
            "Scout crops weekly for early signs of pests or leaf spots",
        ],
        "cultural_biological_control": ["Keep mulch intact and ensure proper staking/airflow."],
        "organic_treatments": ["Preventive compost tea or neem-based pest monitoring is sufficient if needed."],
        "chemical_control": ["No chemical treatment required for healthy plants."],
        "safety_precautions": ["Avoid unnecessary prophylactic pesticide spraying."],
        "expert_consultation": "Contact local KVK only if new discoloration, wilting, or pest damage develops.",
    },
    "Potato___Early_blight": {
        "crop": "Potato",
        "disease": "Early blight",
        "pathogen": "Alternaria solani (Fungus)",
        "description": (
            "Potato early blight causes concentric dark lesions on older foliage and can reduce tuber "
            "size when defoliation occurs during bulking."
        ),
        "symptoms": [
            "Circular to angular dark brown spots with concentric rings on lower leaves",
            "Yellowing of surrounding leaf tissue and progressive leaf drying",
        ],
        "prevention": [
            "Use healthy certified seed tubers and rotate crops every 2-3 years",
            "Maintain adequate nitrogen and potassium nutrition, as stressed plants are more susceptible",
        ],
        "cultural_biological_control": [
            "Avoid excess overhead irrigation late in the evening",
            "Destroy volunteer potato plants and crop residue after harvest",
        ],
        "organic_treatments": [
            "Approved copper-based protectants or Trichoderma/Bacillus bio-fungicides per label",
        ],
        "chemical_control": [
            "Label-approved protectant or systemic fungicides (e.g., Mancozeb or Azoxystrobin) applied strictly per official label and local KVK advisory",
        ],
        "safety_precautions": [
            "Follow official pre-harvest intervals and avoid spraying in windy conditions",
        ],
        "expert_consultation": "Consult your local potato research station or KVK if foliar loss exceeds 10%.",
    },
    "Potato___Late_blight": {
        "crop": "Potato",
        "disease": "Late blight",
        "pathogen": "Phytophthora infestans (Oomycete)",
        "description": (
            "Late blight is a devastating disease of potato under cool, moist weather that can rot both "
            "haulms and tubers if not managed promptly."
        ),
        "symptoms": [
            "Water-soaked dark green to brown lesions starting at leaf tips or margins",
            "Whitish downy fungal growth on leaf undersides in humid conditions",
            "Foul-smelling soft rot if tubers become infected",
        ],
        "prevention": [
            "Plant disease-free certified tubers and select tolerant cultivars",
            "Ensure high ridging/earthing up to protect tubers from spores washed off foliage",
            "Monitor regional late blight weather forecasts during cool humid spells",
        ],
        "cultural_biological_control": [
            "Remove and destroy initial infected foci and cull piles",
            "De-haulm (cut vines) 10-14 days before harvest if blight is present to protect tubers",
        ],
        "organic_treatments": [
            "Preventive copper-based organic protectants per label before infection escalates",
        ],
        "chemical_control": [
            "Registered oomycete-targeted fungicides (such as Cymoxanil + Mancozeb or Dimethomorph) strictly following official product labels and KVK blight advisories",
        ],
        "safety_precautions": [
            "Do not harvest tubers from wet blighted soil; observe mandatory label safety intervals",
        ],
        "expert_consultation": (
            "Contact your district agriculture officer immediately upon spotting late blight in potato fields."
        ),
    },
    "Potato___healthy": {
        "crop": "Potato",
        "disease": "Healthy",
        "pathogen": "None detected",
        "description": "The potato leaf appears healthy without visible blight or necrotic spotting.",
        "symptoms": ["Normal foliage appearance."],
        "prevention": ["Maintain earthing-up, balanced fertilization, and weekly scouting during cool humid weather."],
        "cultural_biological_control": ["Keep ridges weed-free and well-drained."],
        "organic_treatments": ["No treatment needed."],
        "chemical_control": ["No chemical spray needed."],
        "safety_precautions": ["Only apply inputs when genuinely needed."],
        "expert_consultation": "Reach out to KVK if weather alerts indicate high late-blight risk.",
    },
    "Corn_(maize)___Common_rust_": {
        "crop": "Corn (maize)",
        "disease": "Common rust",
        "pathogen": "Puccinia sorghi (Fungus)",
        "description": (
            "Common rust produces cinnamon-brown pustules on maize leaves during cool to moderate "
            "humid weather."
        ),
        "symptoms": [
            "Small elongated cinnamon-brown powdery pustules on both upper and lower leaf surfaces",
            "Pustules darken to black as the crop matures",
        ],
        "prevention": [
            "Cultivate rust-resistant or tolerant maize hybrids recommended for your state",
            "Timely sowing helps avoid peak spore pressure",
        ],
        "cultural_biological_control": [
            "Maintain balanced nutrition and manage weeds to reduce humidity inside the canopy",
        ],
        "organic_treatments": [
            "Mild sulfur or neem-based preventive measures where locally recommended per label",
        ],
        "chemical_control": [
            "In severe outbreaks on susceptible hybrids before tasseling, registered fungicides (e.g., Mancozeb or Propiconazole) may be used strictly per official label and KVK advice",
        ],
        "safety_precautions": [
            "Always follow label precautions and protective equipment instructions",
        ],
        "expert_consultation": "Consult a maize agronomist if pustules cover upper leaves before silking.",
    },
    "Corn_(maize)___Northern_Leaf_Blight": {
        "crop": "Corn (maize)",
        "disease": "Northern Leaf Blight",
        "pathogen": "Exserohilum turcicum (Fungus)",
        "description": (
            "Northern corn leaf blight causes long cigar-shaped necrotic lesions on maize leaves, reducing "
            "photosynthetic area during grain fill."
        ),
        "symptoms": [
            "Long, elliptical grayish-green to tan cigar-shaped lesions (2.5-15 cm)",
            "Lesions coalesce and blight entire leaves under heavy infection",
        ],
        "prevention": [
            "Choose resistant maize hybrids",
            "Rotate maize with non-host crops (pulses/oilseeds) and incorporate/manage infected stubble",
        ],
        "cultural_biological_control": [
            "Avoid excessive nitrogen application and maintain recommended plant spacing",
        ],
        "organic_treatments": [
            "Trichoderma-based residue management and approved bio-fungicides per label",
        ],
        "chemical_control": [
            "Registered foliar fungicides (e.g., Azoxystrobin or Propiconazole formulations) only when disease threshold is met and strictly per product label and KVK advisory",
        ],
        "safety_precautions": [
            "Observe pre-harvest and fodder-use intervals if maize stover is used as cattle feed",
        ],
        "expert_consultation": "Seek KVK guidance if ear leaves show lesions during flowering/silking.",
    },
    "Corn_(maize)___healthy": {
        "crop": "Corn (maize)",
        "disease": "Healthy",
        "pathogen": "None detected",
        "description": "The maize leaf appears healthy with uniform green color and no blight or rust pustules.",
        "symptoms": ["No disease lesions detected."],
        "prevention": ["Follow recommended spacing, balanced nitrogen splits, and weed control."],
        "cultural_biological_control": ["Scout for fall armyworm and foliar spots weekly."],
        "organic_treatments": ["No treatment required."],
        "chemical_control": ["No chemical treatment required."],
        "safety_precautions": ["Keep spraying equipment clean and avoid unneeded applications."],
        "expert_consultation": "Contact local KVK if leaf streaks or whorl pest damage appear.",
    },
    "Pepper,_bell___Bacterial_spot": {
        "crop": "Pepper bell",
        "disease": "Bacterial spot",
        "pathogen": "Xanthomonas spp. (Bacterium)",
        "description": (
            "Bacterial spot is a major disease of bell pepper/capsicum in warm rainy weather, leading "
            "to leaf drop and blemished fruit."
        ),
        "symptoms": [
            "Water-soaked spots on leaves that turn dark brown with greasy appearance",
            "Yellowing and heavy defoliation of lower leaves",
            "Raised corky/scabby lesions on bell pepper fruits",
        ],
        "prevention": [
            "Use certified pathogen-free seed and clean nursery media",
            "Rotate peppers away from tomatoes and chillies for at least 2-3 years",
        ],
        "cultural_biological_control": [
            "Avoid working in wet pepper rows and use drip irrigation instead of overhead sprinklers",
            "Remove infected plants/leaves from nursery trays promptly",
        ],
        "organic_treatments": [
            "Approved copper-based formulations and Pseudomonas fluorescens sprays per label",
        ],
        "chemical_control": [
            "Registered copper bactericides per official label and local horticulture advisory",
        ],
        "safety_precautions": [
            "Follow waiting periods before picking capsicum/peppers and wash produce thoroughly",
        ],
        "expert_consultation": "Consult a horticulture officer if defoliation threatens fruit sunscald.",
    },
    "Pepper,_bell___healthy": {
        "crop": "Pepper bell",
        "disease": "Healthy",
        "pathogen": "None detected",
        "description": "The bell pepper leaf appears healthy and free of bacterial spot lesions.",
        "symptoms": ["Normal healthy leaf."],
        "prevention": ["Use drip irrigation, mulching, and balanced micronutrients."],
        "cultural_biological_control": ["Monitor undersides of leaves for thrips and mites."],
        "organic_treatments": ["No treatment needed."],
        "chemical_control": ["No chemical spray needed."],
        "safety_precautions": ["Avoid unnecessary sprays."],
        "expert_consultation": "Consult KVK if leaf curling or fruit spotting occurs.",
    },
    "Grape___Black_rot": {
        "crop": "Grape",
        "disease": "Black rot",
        "pathogen": "Guignardia bidwellii (Fungus)",
        "description": (
            "Grape black rot is a fungal disease affecting leaves, shoots, and berries during warm, wet "
            "spring and summer weather."
        ),
        "symptoms": [
            "Reddish-brown circular spots on leaves with dark borders and tiny black fruiting dots",
            "Infected berries shrivel into hard, wrinkled black mummies",
        ],
        "prevention": [
            "Remove and destroy mummified berries and infected canes during winter pruning",
            "Train vines and manage canopy for good sunlight penetration and air movement",
        ],
        "cultural_biological_control": [
            "Keep vineyard floor clean of fallen infected berries and leaves",
            "Use drip irrigation and control weeds beneath the trellis",
        ],
        "organic_treatments": [
            "Approved sulfur or copper protectants where compatible with grape cultivar, per label",
        ],
        "chemical_control": [
            "Registered vineyard fungicides (e.g., Mancozeb or Captan/Myclobutanil where approved) applied strictly per official label and NRCG/KVK grape spray schedule",
        ],
        "safety_precautions": [
            "Strictly observe export/domestic pre-harvest intervals (PHI) on table grapes",
        ],
        "expert_consultation": "Consult a viticulture officer or NRCG/KVK advisory before flowering sprays.",
    },
    "Grape___healthy": {
        "crop": "Grape",
        "disease": "Healthy",
        "pathogen": "None detected",
        "description": "The grape leaf appears healthy with no black rot lesions.",
        "symptoms": ["Healthy leaf surface."],
        "prevention": ["Continue canopy management, balanced drip fertigation, and vineyard sanitation."],
        "cultural_biological_control": ["Prune excess shoots for airflow."],
        "organic_treatments": ["No treatment needed."],
        "chemical_control": ["No chemical spray needed."],
        "safety_precautions": ["Follow standard vineyard hygiene."],
        "expert_consultation": "Consult KVK/viticulture expert during flowering and berry set.",
    },
}

# Verified basic cultivation reference for all 22 crops in Crop_recommendation.csv
CROP_CULTIVATION_GUIDE: dict[str, dict[str, str]] = {
    "rice": {
        "season": "Kharif (June–November) / Rabi in irrigated southern belts",
        "soil_preference": "Clayey to loamy soils with good water retention (pH 5.5–7.0)",
        "water_requirement": "High; thrives with bunded standing water or alternate wetting & drying",
        "notes": "Requires warm humid climate and high rainfall or assured canal/borewell irrigation.",
    },
    "maize": {
        "season": "Kharif, Rabi, and Spring",
        "soil_preference": "Well-drained fertile loamy soil (pH 5.5–7.5)",
        "water_requirement": "Moderate; sensitive to waterlogging at knee-high and flowering stages",
        "notes": "Split nitrogen application at basal, knee-high, and tasseling stages improves yield.",
    },
    "chickpea": {
        "season": "Rabi (October–March)",
        "soil_preference": "Well-drained sandy loam to clay loam (pH 6.0–7.5)",
        "water_requirement": "Low; suited to conserved soil moisture or 1–2 light irrigations",
        "notes": "Fixes atmospheric nitrogen via Rhizobium seed inoculation.",
    },
    "kidneybeans": {
        "season": "Kharif / Mild hill summers",
        "soil_preference": "Well-drained loam rich in organic matter (pH 6.0–7.0)",
        "water_requirement": "Moderate; avoid heavy waterlogging",
        "notes": "Best in cool-to-moderate temperatures; sensitive to frost and extreme heat.",
    },
    "pigeonpeas": {
        "season": "Kharif (June–December)",
        "soil_preference": "Deep well-drained loamy or black cotton soils (pH 6.0–7.5)",
        "water_requirement": "Low to Moderate; deep root system tolerates dry spells",
        "notes": "Commonly intercropped with sorghum, millets, or groundnut.",
    },
    "mothbeans": {
        "season": "Kharif (Arid & semi-arid)",
        "soil_preference": "Light sandy to sandy loam soils (pH 6.5–8.0)",
        "water_requirement": "Very Low; highly drought-tolerant legume",
        "notes": "Provides soil cover and nitrogen enrichment in dryland regions.",
    },
    "mungbean": {
        "season": "Kharif and Summer",
        "soil_preference": "Well-drained loamy to sandy loam soil (pH 6.2–7.5)",
        "water_requirement": "Low to Moderate",
        "notes": "Short-duration pulse (60–75 days), fits well in cereal crop rotations.",
    },
    "blackgram": {
        "season": "Kharif and Rabi/Summer",
        "soil_preference": "Well-drained loam to black clay loam (pH 6.0–7.5)",
        "water_requirement": "Low to Moderate",
        "notes": "Sensitive to waterlogging; drain excess rainwater promptly.",
    },
    "lentil": {
        "season": "Rabi (October–March)",
        "soil_preference": "Light loamy to alluvial soil (pH 6.0–7.5)",
        "water_requirement": "Low",
        "notes": "Cool-season legume suited to rainfed winter cultivation.",
    },
    "pomegranate": {
        "season": "Perennial (Mrig/Hasta/Ambe bahar)",
        "soil_preference": "Deep loamy to medium black well-drained soil (pH 6.5–7.5)",
        "water_requirement": "Low to Moderate (drip irrigation recommended)",
        "notes": "Thrives in semi-arid climates; avoid high humidity at fruiting to reduce bacterial blight.",
    },
    "banana": {
        "season": "Year-round irrigated planting",
        "soil_preference": "Deep fertile loamy soil rich in organic matter (pH 6.0–7.5)",
        "water_requirement": "High; consistent moisture via drip irrigation is ideal",
        "notes": "High potassium feeder; windbreaks help protect tall varieties.",
    },
    "mango": {
        "season": "Perennial orchard (planting June–August)",
        "soil_preference": "Deep well-drained alluvial or lateritic loam (pH 5.5–7.5)",
        "water_requirement": "Moderate for young trees; dry spell before flowering aids fruiting",
        "notes": "Avoid waterlogged or poorly drained heavy soils.",
    },
    "grapes": {
        "season": "Perennial (pruning April & October in peninsular India)",
        "soil_preference": "Well-drained sandy loam to medium black soil (pH 6.5–7.5)",
        "water_requirement": "Moderate via regulated drip irrigation",
        "notes": "Requires trellising, timely pruning, and humidity-aware disease scouting.",
    },
    "watermelon": {
        "season": "Summer / Zaid (January–May)",
        "soil_preference": "Sandy loam to well-drained riverbeds (pH 6.0–7.0)",
        "water_requirement": "Moderate; reduce irrigation near ripening for sweetness",
        "notes": "Warm sunny weather and bee pollination are key for good fruit set.",
    },
    "muskmelon": {
        "season": "Summer / Zaid (January–May)",
        "soil_preference": "Well-drained sandy loam (pH 6.0–7.0)",
        "water_requirement": "Moderate; avoid wetting foliage late in growth",
        "notes": "Warm dry climate during ripening improves sugar content.",
    },
    "apple": {
        "season": "Temperate perennial (winter chilling required)",
        "soil_preference": "Deep well-drained loamy soil (pH 5.5–6.5)",
        "water_requirement": "Moderate; well-distributed moisture",
        "notes": "Requires 800–1500 chilling hours; suited to temperate hilly regions.",
    },
    "orange": {
        "season": "Perennial citrus orchard",
        "soil_preference": "Deep well-drained light to medium loam (pH 6.0–7.5)",
        "water_requirement": "Moderate; sensitive to standing water at collar",
        "notes": "Zinc and micronutrient sprays often benefit citrus groves per soil test.",
    },
    "papaya": {
        "season": "Year-round frost-free tropical/subtropical",
        "soil_preference": "Well-drained fertile sandy loam (pH 6.0–7.0)",
        "water_requirement": "Moderate; strict drainage needed to prevent collar rot",
        "notes": "Fast-growing fruit crop; sensitive to frost and waterlogging.",
    },
    "coconut": {
        "season": "Perennial coastal/tropical",
        "soil_preference": "Sandy loam, red loam, or coastal alluvial (pH 5.5–7.5)",
        "water_requirement": "Moderate to High (summer basin or drip irrigation)",
        "notes": "Thrives in warm humid coastal and southern inland belts.",
    },
    "cotton": {
        "season": "Kharif (May–December)",
        "soil_preference": "Deep black cotton (vertisol) or fertile loam (pH 6.0–8.0)",
        "water_requirement": "Moderate; sensitive to waterlogging at seedling stage",
        "notes": "Warm sunny boll-opening weather prevents boll rot.",
    },
    "jute": {
        "season": "Pre-Kharif / Kharif (March–August)",
        "soil_preference": "Alluvial loamy soils in river basins (pH 6.0–7.5)",
        "water_requirement": "High rainfall & warm humidity; retting requires clean water",
        "notes": "Suited to eastern/northeastern humid plains.",
    },
    "coffee": {
        "season": "Perennial shade-grown plantation",
        "soil_preference": "Deep forest loam rich in humus (pH 5.5–6.5)",
        "water_requirement": "High well-distributed rainfall with brief dry period before blossom showers",
        "notes": "Cultivated under partial shade in Western Ghats hills (Karnataka, Kerala, Tamil Nadu).",
    },
}


def get_treatment_for_prediction(raw_label: str) -> dict[str, Any]:
    """Return verified treatment guidance for a trained PlantVillage class label."""
    if raw_label in DISEASE_KNOWLEDGE_BASE:
        return DISEASE_KNOWLEDGE_BASE[raw_label]

    # Fallback lookup by case-insensitive match
    lowered = raw_label.strip().lower()
    for key, val in DISEASE_KNOWLEDGE_BASE.items():
        if key.lower() == lowered:
            return val

    return {
        "crop": "Unknown",
        "disease": raw_label,
        "pathogen": "Unverified",
        "description": "This class does not have a verified local treatment sheet yet.",
        "symptoms": [],
        "prevention": [
            "Isolate affected plants where practical and avoid overhead irrigation",
        ],
        "cultural_biological_control": [],
        "organic_treatments": [],
        "chemical_control": [
            "No chemical recommendation is generated without verified guidance. Consult a local agriculture expert."
        ],
        "safety_precautions": [
            "Do not apply unverified pesticides.",
        ],
        "expert_consultation": "Please consult your nearest Krishi Vigyan Kendra (KVK) or plant clinic for accurate diagnosis.",
    }


def get_crop_cultivation_info(crop_name: str) -> dict[str, str]:
    """Return verified basic cultivation info for a recommended crop."""
    key = crop_name.strip().lower()
    if key in CROP_CULTIVATION_GUIDE:
        return CROP_CULTIVATION_GUIDE[key]
    return {
        "season": "Consult local agricultural calendar",
        "soil_preference": "Verify via regional soil health card",
        "water_requirement": "Depends on local rainfall and irrigation availability",
        "notes": "Validate suitability with local Krishi Vigyan Kendra (KVK).",
    }
