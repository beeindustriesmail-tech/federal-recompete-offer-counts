#!/usr/bin/env python3
"""Recompete contestability list for a NAICS code, from USAspending's public API.

Answers the question r/govcon asks and nobody sells cheaply to a ten-person shop:
which contracts in my code come up for recompete soon, who holds them, and how many
bidders showed up last time — because one offer last cycle means it is effectively
wired and five or more means it is genuinely contestable.

Usage:
    python3 recompete.py 541611                 # ends in next 18 months, min $250k
    python3 recompete.py 236220 --months 12 --min 500000 --max 25000000 --detail 60
    python3 recompete.py 541611 --json out.json

No API key. Two endpoints:
  POST /api/v2/search/spending_by_award/   -> award id, recipient, amount, end date
  GET  /api/v2/awards/<generated_internal_id>/ -> number_of_offers_received,
       extent_competed_description, type_set_aside_description, awarding agency

There is NO period-of-performance-end filter in the search API, so the window is
applied client-side over paginated results. Detail calls are one HTTP request per
award, so --detail caps how many we look up.
"""
import argparse, datetime as dt, json, sys, time, urllib.parse, urllib.request

API = "https://api.usaspending.gov"
UA = {"User-Agent": "bee-industries-recompete/1.0", "Content-Type": "application/json"}


def _post(path, payload):
    req = urllib.request.Request(API + path, data=json.dumps(payload).encode(), headers=UA)
    return json.load(urllib.request.urlopen(req, timeout=90))


def _get(path):
    req = urllib.request.Request(API + path, headers={"User-Agent": UA["User-Agent"]})
    return json.load(urllib.request.urlopen(req, timeout=90))


def search(naics, lo, hi, pages, since_years):
    """Awards in this NAICS with action dates in the last `since_years` years."""
    start = (dt.date.today() - dt.timedelta(days=365 * since_years)).isoformat()
    out = []
    for page in range(1, pages + 1):
        payload = {
            "filters": {
                "award_type_codes": ["A", "B", "C", "D"],
                "naics_codes": [naics],
                "time_period": [{"start_date": start, "end_date": dt.date.today().isoformat()}],
                "award_amounts": [{"lower_bound": lo, "upper_bound": hi}],
            },
            "fields": ["Award ID", "Recipient Name", "Award Amount", "End Date",
                       "Awarding Agency", "generated_internal_id"],
            "sort": "Award Amount", "order": "desc",
            "limit": 100, "page": page, "subawards": False,
        }
        d = _post("/api/v2/search/spending_by_award/", payload)
        res = d.get("results", [])
        out += res
        if not d.get("page_metadata", {}).get("hasNext"):
            break
        time.sleep(0.3)
    return out


def in_window(row, months):
    end = row.get("End Date")
    if not end:
        return False
    try:
        d = dt.date.fromisoformat(end[:10])
    except ValueError:
        return False
    today = dt.date.today()
    return today <= d <= today + dt.timedelta(days=int(30.4 * months))


def detail(row):
    gid = urllib.parse.quote(row["generated_internal_id"])
    a = _get("/api/v2/awards/%s/" % gid)
    t = a.get("latest_transaction_contract_data") or {}
    row["offers"] = t.get("number_of_offers_received")
    row["extent"] = t.get("extent_competed_description")
    row["set_aside"] = t.get("type_set_aside_description")
    row["solicitation_procedures"] = t.get("solicitation_procedures_description")
    row["description"] = (a.get("description") or "")[:300]
    return row


def verdict(row):
    """Plain-language contestability read. Conservative on purpose."""
    n, extent = row.get("offers"), (row.get("extent") or "").upper()
    if "NOT AVAILABLE FOR COMPETITION" in extent or "NOT COMPETED" in extent:
        return "SOLE SOURCE", "Last cycle was not competed (%s). Only worth chasing if you can " \
                              "change the agency's mind before the next one." % (row.get("set_aside") or extent).title()
    if n is None:
        return "UNKNOWN", "No offer count reported on the last award. Treat as unread."
    n = int(n)
    if n <= 1:
        return "WIRED", "One offer last cycle. Competed on paper, decided in practice. " \
                        "Do not spend proposal hours here without an inside reason."
    if n == 2:
        return "THIN", "Two offers last cycle. A second bidder showed up, so it is not closed, " \
                       "but the incumbent had almost no pressure."
    if n <= 5:
        return "CONTESTABLE", "%d offers last cycle. A real competition at a size a small shop " \
                              "can price into." % n
    return "CROWDED", "%d offers last cycle. Genuinely open, and you will be one of many; " \
                      "win themes matter more than price alone." % n


def main():
    p = argparse.ArgumentParser()
    p.add_argument("naics")
    p.add_argument("--months", type=int, default=18)
    p.add_argument("--min", dest="lo", type=int, default=250_000)
    p.add_argument("--max", dest="hi", type=int, default=50_000_000)
    p.add_argument("--pages", type=int, default=5, help="search pages of 100 to scan")
    p.add_argument("--detail", type=int, default=40, help="max awards to look up offer counts for")
    p.add_argument("--since-years", type=int, default=6)
    p.add_argument("--json", dest="jsonout")
    a = p.parse_args()

    rows = search(a.naics, a.lo, a.hi, a.pages, a.since_years)
    seen, uniq = set(), []
    for r in rows:
        k = r.get("Award ID")
        if k in seen:
            continue
        seen.add(k)
        if in_window(r, a.months):
            uniq.append(r)
    uniq.sort(key=lambda r: r.get("Award Amount") or 0, reverse=True)
    print("scanned %d awards in NAICS %s, %d end within %d months"
          % (len(rows), a.naics, len(uniq), a.months), file=sys.stderr)

    out = []
    for r in uniq[: a.detail]:
        try:
            out.append(detail(r))
        except Exception as e:
            print("detail failed for %s: %s" % (r.get("Award ID"), e), file=sys.stderr)
        time.sleep(0.2)

    rank = {"CONTESTABLE": 0, "CROWDED": 1, "THIN": 2, "UNKNOWN": 3, "WIRED": 4, "SOLE SOURCE": 5}
    for r in out:
        r["verdict"], r["read"] = verdict(r)
    out.sort(key=lambda r: (rank[r["verdict"]], -(r.get("Award Amount") or 0)))

    for r in out:
        print("\n%-12s %s  ends %s  $%s" % (r["verdict"], r["Award ID"], r["End Date"],
                                            format(int(r.get("Award Amount") or 0), ",")))
        print("  incumbent: %s" % r.get("Recipient Name"))
        print("  agency:    %s" % r.get("Awarding Agency"))
        print("  offers last cycle: %s | %s | set-aside: %s"
              % (r.get("offers"), r.get("extent"), r.get("set_aside") or "none"))
        print("  %s" % r["read"])
        if r.get("description"):
            print("  scope: %s" % r["description"])

    if a.jsonout:
        with open(a.jsonout, "w") as f:
            json.dump(out, f, indent=1)
        print("\nwrote %s (%d rows)" % (a.jsonout, len(out)), file=sys.stderr)


if __name__ == "__main__":
    main()
