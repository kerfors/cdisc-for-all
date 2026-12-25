# Planned

In no fixed order. All of it follows [the rules](README.md#the-rules).

- **Dereferenceable IRIs**: today `def/`, `id/`, `link/`, `rule/` and `check/` are identifiers only. Options: w3id redirects to generated pages, or the vocabulary graph served at `def/`.
- **SSSOM** for the other links by rule.
- **A DOI per release** (Zenodo), citable.
- **Named relations, in a separate repository**: what a link means, for example that a Dataset Specialization specializes a BC, or that one concept is broader than another. Every statement there is marked as interpretation and points back to the cdisc-for-all link it rests on, so a reader can always tell what CDISC and NCI published from what that layer adds. It starts from the questions a study designer asks of the content, those with the fewest dependencies first, and reuses existing vocabularies (SKOS, the OBO Relation Ontology) where their meaning fits.
- **Codes for COSMoS Result Scale and Result Data Type** (asked of CDISC as BCD-98). Result Scale has a link by rule until COSMoS publishes the codes; Result Data Type stays text. [Details](#1-cosmos-result-scale-and-result-data-type-words-not-codes).
- **A published key for instrument membership** (raised with CDISC as BCD-91). Until then it is a link by rule. [Details](#2-instrument-membership).

Facts below are from the pins in [`Reference_Versions.json`](Reference_Versions.json) (COSMoS Package 20, SDTM CT 2026-09-25, NCIt 26.09d), unless another release is named.

## 1. COSMoS Result Scale and Result Data Type: words, not codes

**What is published**

- COSMoS's BC model (`model/cosmos_bc_model.yaml`) has two pick-lists whose values are words only, with no codelist and no NCIt code: BiomedicalConceptResultScaleEnum (Nominal, Ordinal, Quantitative, Narrative, Temporal) and DataElementConceptDataTypeEnum (boolean, string, integer, float, decimal, date, datetime, duration, uri). In the export they are the columns `result_scales` and `data_type`.
- Since Package 20 the export uses four of the five Result Scale values: the 29 BCs that had Temporal now have Quantitative. The model (unchanged since Package 19) still lists Temporal.
- Two pick-lists of COSMoS's SDTM model (`model/cosmos_sdtm_model.yaml`) do carry codes: Origin Type (code set C170449) and Origin Source (C170450), with an NCIt code per value.
- SDTM CT has C177910 Result Scale Response (RSLSCLRS): NARRATIVE C80446, NOMINAL C47798, ORDINAL C47797, QUANTITATIVE C70766, SEMI-QUANTITATIVE C178986. SDTMIG v3.4 binds it to LBRESSCL and CPRESSCL. COSMoS does not refer to it.
- Temporal is not in C177910. NCIt has C73990 Temporal; it is in no CDISC codelist.
- SDTM CT has no codelist of data types. NCIt has data-type concepts under C42645 Data Type; in NCIt 26.11d none of them is an ISO 8601 duration literal.

**In cdisc-for-all today**

- Both columns are cell text in the COSMoS base graph, and their values are in the COSMoS model graph as published. Result Scale has a link by rule to C177910; Result Data Type has no link: no published key and no codelist.
- C177910 is in the SDTM CT graph, which carries SDTM CT in full.

**Asked of CDISC:** [BCD-98](https://jira.cdisc.org/browse/BCD-98) (2026-11-29). A codelist reference and an NCIt code per value for both pick-lists, as Origin Type and Origin Source have. Result Scale: refer to C177910, and decide on Temporal (add it to C177910, where NCIt C73990 exists, or move it to Result Data Type). Result Data Type: a new codelist that reuses the NCIt data-type concepts. In Package 20, CDISC moved the Temporal BCs to Quantitative; the codelist reference and the codes are not in the model yet.

**Possible next steps**

1. Done 2026-12-25: a link by rule from each Result Scale value of a BC to the term of C177910 (from the BC hierarchy table, one row per BC). The rule: the COSMoS value equals the term's CDISC Submission Value, compared without regard to case (COSMoS "Nominal", SDTM CT "NOMINAL"). The link goes in the by-rule graph.
2. A value with no target in C177910 is listed in Link_Check. In Package 20 there is none: Temporal is no longer used.
3. Result Data Type stays text until CDISC publishes a codelist for it.
4. If CDISC adds the codes to COSMoS's model, the COSMoS model graph carries them as published, and a published-key link replaces the link by rule.

To recheck with each new COSMoS package, SDTM CT and NCIt release.

## 2. Instrument membership

Which questionnaire, functional test or clinical classification an item belongs to.

**What is published**

- An instrument is a term of one of the category codelists QSCAT (C100129), FTCAT (C115304) and CCCAT (C118971). Example: APACHE II is C121005 in CCCAT, with the CDISC Synonym APCH1. The instrument's NCIt concept has C20993 Research or Clinical Assessment Tool as an ancestor.
- The test codes of an instrument are a codelist whose CDISC Submission Value is the instrument's CDISC Synonym followed by "TC": for APACHE II, APCH1TC (C120985).
- The NCIt concept of each test code term has a "Question" concept of its instrument as parent, under C211913 CDISC QRS Instruments Questions. Example: C121096 APACHE II - Temperature, Rectal, parent C120994 APACHE II Clinical Classification Question, parent C211913.
- COSMoS has BCs for some instruments and their items. Their `bc_categories` cell names the instrument as text (for APACHE II: "QRS;Clinical or Research Assessment Classification;Acute Physiology and Chronic Health Evaluation II Clinical Classification;APACHE II;APCH1"), and the item BCs' hierarchy follows the NCIt "Question" concepts under C211913.
- No published key joins an instrument term to its test-code codelist: the join rests on the naming of the codelist. The kind of item (a question, a score) is not published.

| Instrument | Category codelist | Term, CDISC Synonym | Test-code codelist | COSMoS BC |
|---|---|---|---|---|
| APACHE II | CCCAT | C121005, APCH1 | APCH1TC (C120985) | yes |
| ADAS-Cog, CDISC Version | FTCAT | C100762, ADC | ADCTC (C100132) | yes |
| ADAS-Cog, 30 June 2015 Version | FTCAT | C214447, ADC1 | ADC1TC (C213938) | no |
| C-SSRS Baseline | QSCAT | C100765, CSS01 | CSS01TC (C100168) | no |

**Asked of CDISC:** [BCD-91](https://jira.cdisc.org/browse/BCD-91), on instrument membership.

**In cdisc-for-all today**

- SDTM CT is carried in full (since 2026-12-15), so the three category codelists and all four test-code codelists (APCH1TC, ADCTC, ADC1TC, CSS01TC) are in the graphs.
- An instrument term has a link by rule to its test-code codelist (since 2026-12-25).

**Possible next steps**

1. Done 2026-12-15: SDTM CT is carried in full, and the NCIt scope followed (the concepts of the SDTM CT rows with their ancestors).
2. Done 2026-12-25: a link by rule from the instrument term to its test-code codelist, with that rule stated. Each test code term's membership then follows from its published Codelist Code, and the item's BC from the NCIt code they share (cookbook recipe 16). The names in `bc_categories` are not used: tested against the same content, they reach fewer item BCs than the codes do. A published key would replace the rule.
3. Membership only. The kind of item is not published, so it is not added (see BCD-91).
