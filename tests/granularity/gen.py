#!/usr/bin/env python3
"""Write the granularity and identity tests (.kif.tq) for granularity.kif."""

DAY = "(DayFn 21 (MonthFn December (YearFn 2026)))"


def clock(h, m, s=None):
    t = f"(MinuteFn {m} (HourFn {h} {DAY}))"
    return t if s is None else f"(SecondFn {s} {t})"


HEADER = """;; Granularity and identity test {num} ({slug}), for granularity.kif
;; (Pease and Rose, "Substances, Objects, Granularity, and Identity").
;; {desc}
;; Expected: {expect}
;; Needs the modal THF translation with THF arithmetic:
;;   sumo test --modal true --thf-arith true --backend tha
(note granularity_{num}_{slug})
(category Granularity)
(minLang thf)
(holUseModals true)
(time 60)
(file Merge.kif)
(file Mid-level-ontology.kif)
{files}(file granularity.kif)
"""

TESTS = []


def test(num, slug, desc, body, query, answer, files=()):
    TESTS.append((num, slug, desc, body, query, answer, files))


# --- substances -------------------------------------------------------------
test("01", "molecule_not_water",
     "A molecule that is part of a water sample is not itself water.",
     """(instance WaterSample1 WaterSolution)
(instance Molecule1 WaterMolecule)
(part Molecule1 WaterSample1)""",
     "(not (instance Molecule1 WaterSolution))", "yes", ("Elements&Molecules.kif",))

test("02", "water_has_molecule",
     "Every quantity of water has a water molecule as a part (substanceCorpuscle).",
     "(instance WaterSample1 WaterSolution)",
     "(exists (?M) (and (instance ?M WaterMolecule) (part ?M WaterSample1)))", "yes",
     ("Elements&Molecules.kif",))

test("03", "cluster_not_water",
     "A cluster of 21 water molecules is not, as such, a quantity of water.",
     """(instance Cluster21 WaterCluster)
(memberCount Cluster21 21)""",
     "(not (instance Cluster21 WaterSolution))", "yes", ("Elements&Molecules.kif",))

# --- processes --------------------------------------------------------------
WALK = f"""(instance John Human)
(instance Walking1 Walking)
(agent Walking1 John)
;; John walks from 14:00 to 14:10.
(processClockSpan Walking1 {clock(14, 0)} {clock(14, 10)})"""

test("04", "walk_segment_is_walking",
     "Five minutes (14:02 to 14:07) of John's ten-minute walk are themselves walking.",
     WALK + f"""
(subProcess Segment1 Walking1)
(agent Segment1 John)
(processClockSpan Segment1 {clock(14, 2)} {clock(14, 7)})""",
     "(instance Segment1 Walking)", "yes")

test("05", "step_not_walking",
     "A one-second step of the walk is not thereby walking (below the grain).",
     WALK + f"""
(instance Step1 Stepping)
(subProcess Step1 Walking1)
(agent Step1 John)
(processClockSpan Step1 {clock(14, 3, 1)} {clock(14, 3, 2)})""",
     "(instance Step1 Walking)", "no")

test("06", "walk_has_step",
     "Every walk has a step as a subprocess (processCorpuscle Walking Stepping).",
     WALK,
     "(exists (?S) (and (instance ?S Stepping) (subProcess ?S Walking1)))", "yes")

test("07", "search_divisible_finding_not",
     "The first five minutes of a ten-minute search are searching, but no proper part of finding is finding.",
     f"""(instance Mary Human)
(instance Search1 Searching)
(agent Search1 Mary)
(processClockSpan Search1 {clock(9, 0)} {clock(9, 10)})
(subProcess SearchStart1 Search1)
(agent SearchStart1 Mary)
(processClockSpan SearchStart1 {clock(9, 0)} {clock(9, 5)})
(instance Finding1 Discovering)
(subProcess Finding1 Search1)
(subProcess FindingPart1 Finding1)
(not (equal FindingPart1 Finding1))""",
     "(and (instance SearchStart1 Searching) (not (instance FindingPart1 Discovering)))", "yes")

# --- Ship of Theseus ----------------------------------------------------------
SHIP = """(instance ShipOfTheseus Ship)
(instance Year1600 (YearFn 1600))
(instance Year1650 (YearFn 1650))
(instance Year1700 (YearFn 1700))
(instance ShipStage1 ObjectStage)
(instance ShipStage2 ObjectStage)
(instance ShipStage3 ObjectStage)
(stageOf ShipStage1 ShipOfTheseus)
(stageTime ShipStage1 Year1600)
(stageTime ShipStage2 Year1650)
(stageTime ShipStage3 Year1700)
(continuesAs ShipStage1 ShipStage2)
(continuesAs ShipStage2 ShipStage3)
;; Boards are replaced between the stages; by 1700 none of the original remain.
(instance OldPlank1 CorpuscularObject)
(material Wood OldPlank1)
(part OldPlank1 ShipStage1)
(instance NewPlank1 CorpuscularObject)
(material Wood NewPlank1)
(part NewPlank1 ShipStage3)
;; The old planks are rebuilt into a second ship.
(instance RebuiltStage ObjectStage)
(stageTime RebuiltStage Year1700)
(part OldPlank1 RebuiltStage)"""

test("08", "theseus_continuity",
     "Under the continuity criterion the repaired ship is the Ship of Theseus, so its new plank is part of that ship in 1700.",
     SHIP + """
(adoptedIdentityCriterion Ship ContinuityCriterion)
(sameObjectUnder ShipStage1 ShipStage2 ContinuityCriterion)
(sameObjectUnder ShipStage2 ShipStage3 ContinuityCriterion)
(sameObjectUnder ShipStage1 RebuiltStage MaterialCriterion)""",
     "(holdsDuring Year1700 (part NewPlank1 ShipOfTheseus))", "yes")

test("09", "theseus_rebuilt_not_original",
     "The rebuilt ship is the original only under the material criterion, so it is not a stage of the Ship of Theseus.",
     SHIP + """
(adoptedIdentityCriterion Ship ContinuityCriterion)
(sameObjectUnder ShipStage1 ShipStage2 ContinuityCriterion)
(sameObjectUnder ShipStage2 ShipStage3 ContinuityCriterion)
(sameObjectUnder ShipStage1 RebuiltStage MaterialCriterion)""",
     "(stageOf RebuiltStage ShipOfTheseus)", "no")

test("10", "theseus_belief_closure",
     "Alice, who judges identity by continuity, believes the repaired ship is the Ship of Theseus.",
     SHIP + """
(instance Alice Human)
(instance Bob Human)
(believes Alice
  (and
    (adoptedIdentityCriterion Ship ContinuityCriterion)
    (instance ShipOfTheseus Ship)
    (stageOf ShipStage1 ShipOfTheseus)
    (sameObjectUnder ShipStage1 ShipStage3 ContinuityCriterion)))
(believes Bob
  (and
    (adoptedIdentityCriterion Ship MaterialCriterion)
    (instance ShipOfTheseus Ship)
    (stageOf ShipStage1 ShipOfTheseus)
    (sameObjectUnder ShipStage1 RebuiltStage MaterialCriterion)))""",
     "(believes Alice (stageOf ShipStage3 ShipOfTheseus))", "yes")

test("11", "theseus_belief_control",
     "Bob, who judges identity by material, need not believe the repaired ship is the Ship of Theseus.",
     SHIP + """
(instance Alice Human)
(instance Bob Human)
(believes Alice
  (and
    (adoptedIdentityCriterion Ship ContinuityCriterion)
    (instance ShipOfTheseus Ship)
    (stageOf ShipStage1 ShipOfTheseus)
    (sameObjectUnder ShipStage1 ShipStage3 ContinuityCriterion)))
(believes Bob
  (and
    (adoptedIdentityCriterion Ship MaterialCriterion)
    (instance ShipOfTheseus Ship)
    (stageOf ShipStage1 ShipOfTheseus)
    (sameObjectUnder ShipStage1 RebuiltStage MaterialCriterion)))""",
     "(believes Bob (stageOf ShipStage3 ShipOfTheseus))", "no")

# --- organisms ----------------------------------------------------------------
test("12", "mammal_no_branching",
     "Two stages of Jane in 2026 that are both the same person as Jane in 2006 are one stage.",
     """(instance Jane Human)
(instance Year2006 (YearFn 2006))
(instance Year2026 (YearFn 2026))
(instance JaneStage2006 ObjectStage)
(instance JaneStageA ObjectStage)
(instance JaneStageB ObjectStage)
(stageOf JaneStage2006 Jane)
(stageTime JaneStage2006 Year2006)
(stageTime JaneStageA Year2026)
(stageTime JaneStageB Year2026)
(sameObject JaneStage2006 JaneStageA)
(sameObject JaneStage2006 JaneStageB)""",
     "(equal JaneStageA JaneStageB)", "yes")

FLATWORM = """(instance Worm1 Flatworm)
(instance Year2025 (YearFn 2025))
(instance Year2026 (YearFn 2026))
(instance WormStage1 ObjectStage)
(instance WormStage2 ObjectStage)
(instance WormStage3 ObjectStage)
(stageOf WormStage1 Worm1)
(stageTime WormStage1 Year2025)
(stageTime WormStage2 Year2026)
(stageTime WormStage3 Year2026)
;; The worm is cut in two and both halves regenerate.
(continuesAs WormStage1 WormStage2)
(continuesAs WormStage1 WormStage3)
(not (equal WormStage2 WormStage3))"""

test("13", "flatworm_branches_consistently",
     "A divided flatworm continues as two distinct worms; both descend from it, and nothing contradicts their distinctness.",
     FLATWORM,
     "(and (historicallyContinuous WormStage1 WormStage2) (historicallyContinuous WormStage1 WormStage3) (earlier Year2025 Year2026))",
     "yes")

test("14", "flatworm_halves_not_identical",
     "Continuity alone does not make the two halves of a divided flatworm the same worm.",
     FLATWORM,
     "(sameObject WormStage2 WormStage3)", "no")

test("15", "flatworm_can_divide",
     "A flatworm can possibly reproduce by dividing.",
     "(instance Worm1 Flatworm)",
     "(modalAttribute (exists (?D) (and (instance ?D AsexualReproduction) (patient ?D Worm1))) Possibility)",
     "yes")

# --- languages ----------------------------------------------------------------
ENGLISH = """(instance OldEnglishStage ObjectStage)
(instance MiddleEnglishStage ObjectStage)
(instance EarlyModernEnglishStage ObjectStage)
(instance LateModernEnglishStage ObjectStage)
(instance AmericanEnglishStage ObjectStage)
(instance BritishEnglishStage ObjectStage)
(stageOf MiddleEnglishStage EnglishLanguage)
""" + "\n".join(f"(instance Year{y} (YearFn {y}))"
                for y in (450, 1099, 1100, 1499, 1500, 1699, 1700, 1899, 1900, 2026)) + """
(stageTime OldEnglishStage (TimeIntervalFn (BeginFn Year450) (EndFn Year1099)))
(stageTime MiddleEnglishStage (TimeIntervalFn (BeginFn Year1100) (EndFn Year1499)))
(stageTime EarlyModernEnglishStage (TimeIntervalFn (BeginFn Year1500) (EndFn Year1699)))
(stageTime LateModernEnglishStage (TimeIntervalFn (BeginFn Year1700) (EndFn Year1899)))
(stageTime AmericanEnglishStage (TimeIntervalFn (BeginFn Year1900) (EndFn Year2026)))
(stageTime BritishEnglishStage (TimeIntervalFn (BeginFn Year1900) (EndFn Year2026)))
(continuesAs OldEnglishStage MiddleEnglishStage)
(continuesAs MiddleEnglishStage EarlyModernEnglishStage)
(continuesAs EarlyModernEnglishStage LateModernEnglishStage)
(continuesAs LateModernEnglishStage AmericanEnglishStage)
(continuesAs LateModernEnglishStage BritishEnglishStage)"""

test("16", "english_branches",
     "Old English is historically continuous with both American and British English.",
     ENGLISH,
     "(and (historicallyContinuous OldEnglishStage AmericanEnglishStage) (historicallyContinuous OldEnglishStage BritishEnglishStage))",
     "yes", ("Languages.kif",))

test("17", "chaucer_year",
     "Middle English was French-influenced from 1100 to 1499, so English was during 1390, Chaucer's time.",
     ENGLISH + """
(instance FrenchInfluenced RelationalAttribute)
(attribute MiddleEnglishStage FrenchInfluenced)
(instance Year1390 (YearFn 1390))""",
     "(holdsDuring Year1390 (attribute EnglishLanguage FrenchInfluenced))", "yes", ("Languages.kif",))

# --- artifacts ----------------------------------------------------------------
MUSTANG = """(instance Mustang1967 Automobile)
(instance GarageCar Automobile)
(instance Year1970 (YearFn 1970))
(instance Year2026 (YearFn 2026))
(instance CarStage1970 ObjectStage)
(instance CarStage2026 ObjectStage)
(stageOf CarStage1970 Mustang1967)
(stageOf CarStage2026 GarageCar)
(stageTime CarStage1970 Year1970)
(stageTime CarStage2026 Year2026)
;; Engine and body have been exchanged, but the VIN is the same.
(holdsDuring Year1970 (uniqueIdentifier "7R01C123456" Mustang1967))
(holdsDuring Year2026 (uniqueIdentifier "7R01C123456" GarageCar))"""

test("18", "mustang_legal_identity",
     "Under the legal criterion the car in the garage is the 1967 Mustang, because the VIN is the same.",
     MUSTANG + "\n(adoptedIdentityCriterion Automobile LegalCriterion)",
     "(equal GarageCar Mustang1967)", "yes", ("Transportation.kif",))

test("19", "mustang_no_criterion",
     "Without an adopted criterion, the same VIN makes the cars the same only under the legal criterion.",
     MUSTANG,
     "(equal GarageCar Mustang1967)", "no", ("Transportation.kif",))


# --- kinds of process (process-granularity.kif) --------------------------------
PG = ("process-granularity.kif",)
STEPS = """(instance John Human)
(instance Walking1 Walking)
(agent Walking1 John)
(instance Stretch1 Process)
(subProcess Stretch1 Walking1)
(instance Step1 Stepping)
(instance Step2 Stepping)
(subProcess Step1 Stretch1)
(subProcess Step2 Stretch1)"""

test("20", "two_steps_are_walking",
     "A stretch of a walk that contains two distinct steps is walking (substance-like, corpuscle Stepping).",
     STEPS + "\n(not (equal Step1 Step2))",
     "(instance Stretch1 Walking)", "yes", PG)

test("21", "half_step_not_walking",
     "Half of a step is not walking: no proper part of the corpuscle keeps the class.",
     STEPS + """
(instance HalfStep1 Process)
(subProcess HalfStep1 Step1)
(not (equal HalfStep1 Step1))""",
     "(not (instance HalfStep1 Walking))", "yes", PG)

test("22", "part_of_selecting_not_selecting",
     "No proper part of a selecting is a selecting (object-like).",
     """(instance Mary Human)
(instance Selecting1 Selecting)
(agent Selecting1 Mary)
(instance Comparing1 Comparing)
(subProcess Comparing1 Selecting1)
(not (equal Comparing1 Selecting1))""",
     "(not (instance Comparing1 Selecting))", "yes", PG)

test("23", "one_step_not_enough",
     "A stretch of a walk with only one known step is not thereby walking.",
     """(instance John Human)
(instance Walking1 Walking)
(agent Walking1 John)
(instance Stretch1 Process)
(subProcess Stretch1 Walking1)
(instance Step1 Stepping)
(subProcess Step1 Stretch1)""",
     "(instance Stretch1 Walking)", "no", PG)

test("24", "group_arrest_consistent",
     "Arresting a group is made of arrests of its members (Mid-level-ontology.kif), so PlacingUnderArrest is substance-like; the control asks for a falsehood only an inconsistent knowledge base would prove.",
     """(instance Arrest1 PlacingUnderArrest)
(instance Gang1 GroupOfPeople)
(instance Suspect1 Human)
(member Suspect1 Gang1)
(arrested Arrest1 Gang1)
(instance Officer1 Human)
(attribute Officer1 PoliceOfficer)
(agent Arrest1 Officer1)""",
     "(equal Officer1 Suspect1)", "no", PG)

test("25", "hurricane_has_wind",
     "Every hurricane has wind as a subprocess (object-like, corpuscle Wind).",
     "(instance Hurricane1 Hurricane)",
     "(exists (?W) (and (instance ?W Wind) (subProcess ?W Hurricane1)))", "yes",
     ("Weather.kif",) + PG)


# --- substance corpuscles (substance-granularity.kif) --------------------------
SG = ("substance-granularity.kif",)


def has_part(cls, whole):
    return f"(exists (?C) (and (instance ?C {cls}) (part ?C {whole})))"


test("26", "gold_has_gold_atom",
     "A quantity of gold has an atom of gold as a part (AtomFn).",
     "(instance GoldBar1 Gold)",
     has_part("(AtomFn Gold)", "GoldBar1"), "yes", SG)

test("27", "beer_has_ethanol_molecule",
     "A quantity of beer has an ethanol molecule as a part (inherited from AlcoholicBeverage).",
     "(instance Beer1 Beer)",
     has_part("(MoleculeFn Ethanol)", "Beer1"), "yes", ("Food.kif",) + SG)

test("28", "ethanol_molecule_not_ethanol",
     "An ethanol molecule is not itself a quantity of ethanol.",
     "(instance Molecule1 (MoleculeFn Ethanol))",
     "(not (instance Molecule1 Ethanol))", "yes", SG)

test("29", "steel_has_iron_atom",
     "A quantity of steel has an iron atom as a part.",
     "(instance Girder1 Steel)",
     has_part("(AtomFn Iron)", "Girder1"), "yes", SG)

test("30", "beef_has_cell",
     "A steak has a cell as a part.",
     "(instance Steak1 Beef)",
     has_part("Cell", "Steak1"), "yes", ("Food.kif",) + SG)

test("31", "cell_of_beef_not_beef",
     "A cell of a steak is not itself beef.",
     """(instance Steak1 Beef)
(instance Cell1 Cell)
(part Cell1 Steak1)""",
     "(not (instance Cell1 Beef))", "yes", ("Food.kif",) + SG)

test("32", "co2_molecule_two_elements",
     "A carbon dioxide molecule has atoms of two different elements (MoleculeFn of a compound).",
     "(instance Molecule1 (MoleculeFn CarbonDioxide))",
     "(exists (?A1 ?A2 ?E1 ?E2) (and (instance ?A1 (AtomFn ?E1)) (instance ?A2 (AtomFn ?E2)) "
     "(part ?A1 Molecule1) (part ?A2 Molecule1) (not (equal ?E1 ?E2))))", "yes", SG)

test("33", "salt_has_chlorine_atom",
     "A quantity of sodium chloride has a chlorine atom as a part.",
     "(instance Salt1 SodiumChloride)",
     has_part("(AtomFn Chlorine)", "Salt1"), "yes", SG)

test("34", "hydrogen_has_hydrogen_atom",
     "A quantity of hydrogen has a HydrogenAtom as a part (Elements&Molecules.kif's class).",
     "(instance Gas1 Hydrogen)",
     has_part("HydrogenAtom", "Gas1"), "yes", ("Elements&Molecules.kif",) + SG)

test("35", "gold_no_silver_atom",
     "Nothing says a quantity of gold has a silver atom.",
     "(instance GoldBar1 Gold)",
     has_part("(AtomFn Silver)", "GoldBar1"), "no", SG)

test("36", "air_no_water_molecule",
     "Nothing says a quantity of air has a water molecule (its stated corpuscles are nitrogen and oxygen molecules).",
     "(instance AirSample1 Air)",
     has_part("WaterMolecule", "AirSample1"), "no", SG)

test("37", "blood_has_blood_cell",
     "A quantity of blood has a blood cell as a part.",
     "(instance BloodSample1 Blood)",
     has_part("BloodCell", "BloodSample1"), "yes", SG)

test("38", "substances_consistent",
     "Many surveyed substances together; the control asks for a falsehood only an inconsistent knowledge base would prove.",
     """(instance GoldBar1 Gold)
(instance Beer1 Beer)
(instance Girder1 Steel)
(instance Steak1 Beef)
(instance Salt1 SodiumChloride)
(instance BloodSample1 Blood)
(instance AirSample1 Air)
(instance Board1 PineWood)
(instance Pill1 Aspirin)""",
     "(equal GoldBar1 Beer1)", "no", ("Food.kif",) + SG)

for num, slug, desc, body, query, answer, files in TESTS:
    expect = "proved" if answer == "yes" else "not proved (control)"
    head = HEADER.format(num=num, slug=slug, desc=desc, expect=expect,
                         files="".join(f"(file {f})\n" for f in files))
    with open(f"G{num}_{slug}.kif.tq", "w") as out:
        out.write(f"{head}\n{body}\n\n(query\n  {query})\n(answer {answer})\n")
print(len(TESTS), "tests")
