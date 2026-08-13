# Federal recompete offer counts

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.21924171.svg)](https://doi.org/10.5281/zenodo.21924171)

Citable deposit with a permanent DOI, including a data dictionary and the collector script:
https://doi.org/10.5281/zenodo.21924171

A public dataset of **867 U.S. federal contracts that expire within 18 months**, across 28 NAICS
codes, each carrying the field that decides whether the next competition is worth entering:
`number_of_offers_received` from the award it is replacing.

That field exists in USAspending's award detail endpoint, but it is not exposed in the award
*search* endpoint and it is not in any of the recompete products we are aware of. Joining it back
onto a list of expiring contracts is the whole point of this repository.

## The finding

Of the 658 contracts here that carry an offer count, **253 — 38 percent — drew exactly one offer at
their last competition.** Those 253 are worth **$5.23bn of the $15.04bn** in the offer-counted set.

The share held at 38 percent when the sample was widened on 13 August 2026 from 12 NAICS codes and
237 offer-counted contracts to 28 codes and 658 contracts. That is the most useful thing in this
repository: the rate is not an artefact of which codes we happened to pick first.

A single-offer award is not proof that a competition was wired. It usually means the requirement
was written so tightly, or advertised so narrowly, that one firm was the only realistic bidder —
which is the same information from the buyer's side. It varies enormously by NAICS:

| NAICS | Title | Contracts with an offer count | Single-offer | Share |
|---|---|---|---|---|
| 332721 | Precision turned product manufacturing | 6 | 5 | 83% |
| 561720 | Janitorial services | 39 | 31 | 79% |
| 561730 | Landscaping services | 21 | 15 | 71% |
| 493110 | General warehousing and storage | 23 | 14 | 61% |
| 484210 | Used household and office goods moving | 15 | 9 | 60% |
| 541715 | R&D in physical, engineering and life sciences | 29 | 17 | 59% |
| 517311 | Wired telecommunications carriers | 30 | 17 | 57% |
| 561110 | Office administrative services | 26 | 14 | 54% |
| 488510 | Freight transportation arrangement | 4 | 2 | 50% |
| 541310 | Architectural services | 24 | 12 | 50% |
| 541611 | Administrative and general management consulting | 14 | 7 | 50% |
| 811310 | Commercial machinery repair and maintenance | 13 | 6 | 46% |
| 541620 | Environmental consulting services | 23 | 10 | 43% |
| 541519 | Other computer related services | 21 | 8 | 38% |
| 541990 | All other professional, scientific and technical services | 21 | 8 | 38% |
| 336611 | Ship building and repairing | 33 | 12 | 36% |
| 541511 | Custom computer programming services | 15 | 5 | 33% |
| 611430 | Professional and management development training | 35 | 11 | 31% |
| 541614 | Process, physical distribution and logistics consulting | 24 | 7 | 29% |
| 561320 | Temporary help services | 21 | 6 | 29% |
| 541330 | Engineering services | 20 | 5 | 25% |
| 561210 | Facilities support services | 20 | 5 | 25% |
| 541512 | Computer systems design services | 21 | 5 | 24% |
| 236220 | Commercial and institutional building construction | 24 | 5 | 21% |
| 238220 | Plumbing, heating and air-conditioning contractors | 36 | 7 | 19% |
| 236210 | Industrial building construction | 40 | 6 | 15% |
| 561612 | Security guards and patrol services | 28 | 4 | 14% |
| 237310 | Highway, street and bridge construction | 32 | 0 | 0% |

Highway and bridge construction is the floor: none of its 32 offer-counted contracts drew a single
offer. Janitorial services is the ceiling at 79 percent of 39.

## Files

- `recompetes.csv` — one row per contract. Columns: naics, naics_title, award_id, recipient_name,
  awarding_agency, award_amount_usd, end_date, number_of_offers_received, extent_competed,
  type_set_aside, solicitation_procedures, verdict, usaspending_url, description.
- `fetch_recompetes.py` — the collector. No API key, no account, two public endpoints.

Every row carries a `usaspending_url`. Open any of them and check the number yourself; that is
the reason the column is there.

## How it was built

1. `POST https://api.usaspending.gov/api/v2/search/spending_by_award/` filtered on NAICS,
   award type A–D, with `Period of Performance Current End Date` inside the window. Returns the
   contract list, the recipient, the amount and the end date.
2. `GET https://api.usaspending.gov/api/v2/awards/<generated_internal_id>/` per award. Returns
   `number_of_offers_received`, `extent_competed_description` and `type_set_aside_description`
   under `latest_transaction_contract_data`.

Run it yourself:

```
python3 fetch_recompetes.py 541611 --months 18 --detail 25
```

## Caveats, stated plainly

- `number_of_offers_received` is self-reported by the contracting office in FPDS. It is
  occasionally blank and occasionally wrong. 209 of the 867 rows have no usable value and are kept
  in the CSV with an empty field rather than dropped.
- An end date is the current period of performance end, not a guarantee the work recompetes. Option
  years, extensions and in-scope modifications all move it.
- The `verdict` column is our interpretation, not data. Ignore it if you want the
  raw facts only; every other column comes straight from USAspending.
- Snapshot taken 9–13 August 2026. Rerun the collector for current figures.

## Who made this

[Bee Industries](https://beeindustriesgov.com). We publish free ranked recompete tables per NAICS at
[beeindustriesgov.com/r/](https://beeindustriesgov.com/r/), and the write-up of the single-offer
analysis at [beeindustriesgov.com/single-offer.html](https://beeindustriesgov.com/single-offer.html).
If you want a code that is not in the 28 here, we build it for $149 —
[details on the site](https://beeindustriesgov.com).

Data is from a U.S. Government public domain source. Everything in this repository is released
under CC0: use it, redistribute it, no attribution required.
