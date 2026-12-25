# Ideas: not planned

Ideas that are further out than the [planned](README.md#planned) items. Nothing here is built or scheduled, and nothing in the base or linked layer changes because of them. Each would have to follow [the rules](README.md#the-rules) before it could be built.

Facts below are from the pins of release `ct-2026-09-25_cosmos-r19.4` (COSMoS Package 19, commit 41fdf29; SDTM CT 2026-09-25; NCIt 26.09d). They are not recounted for later COSMoS packages.

## A QUDT unit layer

[QUDT](https://qudt.org) gives each unit a quantity kind, a dimension vector and a conversion multiplier to the SI unit. A layer that links the CDISC units to QUDT units could tell apart two units that measure the same quantity on another scale from two units that measure different quantities.

**The motivating case**

A review query (`review_unit_same_bc_specimen.rq`, removed on 2026-12-21 because it rested on an expectation no published rule states) listed pairs of Dataset Specializations (DSS) with the same BC and the same specimen whose --STRESU terms have different NCIt concepts. It found one pair: GLUCSERPL (mmol/L, C64387) and GLUCSERPLMT (pmol/L, C67434), both SERUM OR PLASMA, BC Glucose Measurement. The query could only say "different concept". With QUDT the two would be the same quantity kind (amount of substance concentration), the same dimension vector, a factor 10^9 apart. A pair with different dimension vectors would be a real difference.

**What is published today**

- SDTM CT already records unit equivalence, as CDISC Synonyms of the Unit (C71620) term: ng/mL is a synonym of ug/L (C67306), mg/mL of g/L (C42576), pg/mL of ng/L (C67327), mIU/mL of IU/L (C67376), /uL of 10^6/L (C67452). This is lexical: it says the strings mean the same unit. It gives no conversion factor between different units and no dimension. QUDT would add those two.
- DSS units: the --ORRESU and --STRESU values (assigned_value and value_list) are 103 distinct strings, used by 613 DSS. All 103 are exact CDISC Submission Values of C71620. 62 are composite (contain "/" or "*"), used by 359 of the 613 DSS.
- BC units: the example_set of the unit DECs has 154 distinct strings. 92 are submission values, 31 match only a CDISC Synonym, 31 match neither (spelling and case variants, plurals, UCUM-style notation, non-units such as Cigarette).
- So a link to QUDT would start from the DSS units (the C71620 terms they use), not from the BC examples.

**Analyte ratios**

A unit such as "mg/mmol creatinine" names the denominator substance. CDISC mostly puts the analyte in the test, not in the unit: ALBCREATURIN (Albumin/Creatinine, urine) uses g/kg, mmol/mol, g/mol; PROTCRTURIN uses g/g, g/kg, kg/mol, g/mol. C71620 has one such term, C105511 mmol/mol CREATININE, and no DSS uses it. For these ratios QUDT gives a dimensionless or generic ratio; the denominator substance would have to come from the BC or the test code.

**Limits**

- Arbitrary and international units (U/mL, IU/mL, IU/L, U/L, mU/L, mIU/L, MPL U/mL, BAU/mL, Arbitrary U/mL) are used by 202 DSS. QUDT can give the dimension (per volume) but not comparability: the unit is defined by the assay or calibrator, which COSMoS does not carry.
- Qualified units such as mg/L FEU, ug/L FEU and ug/L DDU (one DSS, DDIMERPPP) change the measured quantity, not the scale. QUDT arithmetic does not cover this.
- Rule 5, nothing of ours. A QUDT unit and its dimension vector are not CDISC content. QUDT would come in as a pinned external source, with its own base graph and links by stated rule from the C71620 terms, or as a separate review layer whose answers are places to look, like the review queries.
- Open: is there a published key to anchor the links? SDTM CT publishes no UCUM code for the C71620 terms. If a published C71620-to-UCUM (or QUDT) map exists, the link rests on it. If not, the link rests on a stated rule (for example, the submission value or a synonym equals the QUDT unit's UCUM code), and what does not match is reported in Link_Check.

**Possible entry point**

Derek's AZ QUDT unit designer, if it is released as open source. It is not yet.
