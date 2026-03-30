import json
import pandas as pd
import cbsodata
import os

# Load raw JSON and inspect structure
#ADD YOUR FILEPATH HERE
with open("/raw_data/cbs_kerncijfers_2023/kerncijfers_2023.json", "r", encoding="utf-8") as f:
    raw = json.load(f)

# Get the table identifier from your metadata
table_id = raw["Identifier"]  # e.g. "85984NED"
print("Table ID:", table_id)

# Download full dataset
data = cbsodata.get_data(table_id)
df = pd.DataFrame(data)

print(df.shape)
print(df.columns.tolist())

import numpy as np

# Define your target wijken
target_wijken = [
    'WK059901',  # Stadscentrum / Centrum
    'WK059903',  # Delfshaven
    'WK059904',  # Overschie
    'WK059905',  # Noord
    'WK059906',  # Hillegersberg-Schiebroek
    'WK059908',  # Kralingen-Crooswijk
    'WK059910',  # Feijenoord
    'WK059912',  # IJsselmonde
    'WK059914',  # Prins Alexander
    'WK059915',  # Charlois
    'WK059918',  # Spaanse Polder
    'WK059919',  # Nieuw-Mathenesse
    'WK059921',  # Waalhaven-Eemhaven 
    'WK059924',  # Rotterdam-Noord-West
    'WK059925',  # Rivium
    'WK059926',  # Bedrijventerrein Schieveen
]

# Strip whitespace from all string columns used in filtering
df["SoortRegio_2"] = df["SoortRegio_2"].str.strip()
df["Codering_3"] = df["Codering_3"].str.strip()

# Now derive wijk code
df["wijk_code_derived"] = "WK" + df["Codering_3"].str[2:8]

# Debug: see what SoortRegio values actually exist
print(df["SoortRegio_2"].unique())

# Filter
rotterdam = df[
    (df["SoortRegio_2"] == "Buurt") &
    (df["wijk_code_derived"].isin(target_wijken))
].copy()

rotterdam.replace([-99997, -99998, -99999], np.nan, inplace=True)
print(f"Buurten in selection: {len(rotterdam)}")


# --- Select and rename variables ---
keep = {
    # Identifiers 
    "Codering_3": "buurt_code", 
    "WijkenEnBuurten": "buurt_naam", 
    "wijk_code_derived": "wijk_code",
    
    # Population
    "AantalInwoners_5": "n_inhabitants",
    "Mannen_6": "n_men",
    "Vrouwen_7": "n_women",
    "k_0Tot15Jaar_8": "n_age_0_15",
    "k_15Tot25Jaar_9": "n_age_15_25",
    "k_65JaarOfOuder_12": "n_age_65_plus",

    # Origin
    "EuropaExclusiefNederland_18": "n_origin_europe_excl_nl",
    "BuitenEuropa_19": "n_origin_outside_europe",
    "EuropaExclusiefNederland_23": "n_born_outside_nl_in_europe",
    "BuitenEuropa_24": "n_born_outside_europe",

    # Households / density
    "HuishoudensZonderKinderen_31": "n_households_without_children",
    "Bevolkingsdichtheid_34": "density_population_per_km2",

    # Students / pupils by education type
    "LeerlingenPo_65": "n_students_primary",
    "LeerlingenVoInclVavo_66": "n_students_secondary_vavo",
    "StudentenMboExclExtranei_67": "n_students_mbo",
    "StudentenHbo_68": "n_students_hbo",
    "StudentenWo_69": "n_students_wo",

    # Highest attained education
    "BasisonderwijsVmboMbo1_70": "n_education_low",
    "HavoVwoMbo24_71": "n_education_middle",
    "HboWo_72": "n_education_high",

    # Work / income / urbanity
    "Nettoarbeidsparticipatie_74": "pct_work_participation",
    "GemiddeldInkomenPerInwoner_81": "avg_income_per_inhabitant",
    "k_40PersonenMetLaagsteInkomen_82": "pct_lowest_40_income_group",
    "MateVanStedelijkheid_125": "urbanity_level",
}

# Keep only columns that exist
available = {k: v for k, v in keep.items() if k in rotterdam.columns}
missing   = [k for k in keep if k not in rotterdam.columns]

rotterdam_clean = rotterdam[list(available.keys())].copy()
rotterdam_clean.rename(columns=available, inplace=True)

print(f"\nKept: {len(available)} variables")
if missing:
    print(f"Still missing: {missing}")
print(f"\nNull counts:\n{rotterdam_clean.isnull().sum()}")

# --- Export ---
os.makedirs("data_processed", exist_ok=True)
rotterdam_clean.to_csv("data_processed/rotterdam_kerncijfers_2023_clean.csv", index=False)
print("\nSaved: data_processed/rotterdam_kerncijfers_2023_clean.csv")