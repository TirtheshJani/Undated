# Undated

A date, with receipts, for the ~36,000 Canadian government publications that have none.

**Status:** pre-build probe. This repository backs an application to the [AI Builders Fellowship](https://bc-ai.ca/fellowship) (Internet Archive Canada and BC + AI). Build window September 1 to mid-October 2026. Pipeline code lands here as it is written.

## The gap

The Internet Archive's [Government Publications](https://archive.org/details/governmentpublications) collection holds 104,246 digitized Canadian public documents. 35,994 of them (34.5%) have no date field. Filter the collection by decade and a third of it vanishes.

## Probe results (August 20, 2026)

Before applying, `probe_undated.py` measured the shape of the problem through the archive.org API:

- 29 of 30 sampled undated items carry at least one candidate year (a four-digit year from 1800 to 2022) in their first pages of OCR (the first 6,000 characters), once the "Digitized by the Internet Archive in 20xx" boilerplate is stripped.
- On dated items used as ground truth (the rule sees only the OCR text; the catalogue date is used only to score it), a naive "most frequent year on the first pages" rule matches the catalogued year on only 16 of the 36 items tested from a sample of 40 (20 within one year).

The distance between that baseline and a careful, evidence-cited extractor is the project.

Run it yourself (Python standard library only):

```
python3 probe_undated.py undated
python3 probe_undated.py dated
```

Samples are seeded; the live API can reorder results, so counts may shift by an item or two between runs. Items whose OCR fetch fails are dropped from the tested count, so on a day when archive.org's download endpoint returns errors the denominators fall below 30 and 40 (a rerun on August 21, 2026 hit intermittent HTTP 500s and tested only 24 and 12 items); treat such a run as incomplete, not as a different result.

## The plan (six weeks)

Three layers over all 35,994 undated items:

1. **Recovery.** Locate imprint evidence on the item's own pages (title page, colophon, serial and fiscal-year numbering) and return a year plus the page and text span that supports it. Validated on the 68,000 catalogued items with their dates held out.
2. **Estimation.** For items with no explicit year, a LightGBM decade classifier on OCR text, with the spans it relies on surfaced per item.
3. **Audit.** Interventional masked-span ablation: mask the content evidence and test whether the model still "knows" the decade. Estimates that survive ship as estimated; the rest ship as open questions, not dates.

Outputs: an open dataset (CSV and Parquet, CC-BY, Zenodo DOI) with a page-level citation on every row; a reviewable enrichment file for Internet Archive Canada and the contributing libraries; a static finding aid with a before-and-after timeline, an open-questions lane, and a Date Detective mode (guess an item's decade from its first page, then see the model's evidence; disagreements file as review flags); a short write-up of what a dating model actually reads when it reads scanned public records.

## Method lineage

The audit method comes from my stellar-spectra paper, "A masked-line ablation audit of a LightGBM F/G/K temperature-class classifier for Gaia-ESO UVES spectra: what survives, and a train-test scale mismatch" (independent research paper, October 2026; code, model and data at [doi:10.5281/zenodo.23482245](https://doi.org/10.5281/zenodo.23482245)). Code: [ges-uves-mk-audit](https://github.com/TirtheshJani/ges-uves-mk-audit).

## Author

Tirthesh Jani, [tirtheshjani.com](https://tirtheshjani.com)

License: MIT (code). Dataset outputs will ship CC-BY.
