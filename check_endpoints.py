#!/usr/bin/env python3
"""
OpsAPI Gateway Endpoint Checker
--------------------------------
Check whether your service's endpoints are registered in OpsAPI Gateway.

Usage:
    python check_endpoints.py --token <bearer_token> [--config endpoints.json] [--output results.json]

Arguments:
    --token     Bearer token from space.shopee.io (required)
    --config    Path to your endpoints config JSON file (default: endpoints.json)
    --output    Path to save results JSON (default: check_results.json)
    --base-url  OpsAPI Gateway base URL (default: https://space.shopee.io/apis/opsgw/v1/endpoint_metadata)
"""

import requests
import argparse
import json
import sys
from pathlib import Path


def load_config(config_path: str) -> list:
    """Load endpoint list from a JSON config file."""
    path = Path(config_path)
    if not path.exists():
        print(f"[ERROR] Config file not found: {config_path}")
        print("  → Create an endpoints.json file. See endpoints.example.json for reference.")
        sys.exit(1)
    with open(path) as f:
        data = json.load(f)
    if not isinstance(data, list):
        print("[ERROR] endpoints.json must be a JSON array. See endpoints.example.json for reference.")
        sys.exit(1)
    return data


def fetch_all_endpoints(token: str, base_url: str) -> list:
    """Paginate through all registered endpoints in OpsAPI Gateway."""
    all_urls = []
    page = 1
    page_size = 200

    print("Fetching registered endpoints from OpsAPI Gateway...")
    while True:
        resp = requests.get(
            base_url,
            params={"page": page, "page_size": page_size, "with_endpoints": "true"},
            headers={"Authorization": f"Bearer {token}", "Accept": "application/json"},
            timeout=15,
        )
        if resp.status_code == 401:
            print("[ERROR] 401 Unauthorized — your token may be expired. Please refresh it from space.shopee.io.")
            sys.exit(1)
        resp.raise_for_status()
        data = resp.json()

        items = data.get("data", data.get("endpoint_metadata", []))
        if not items:
            break

        for item in items:
            if item.get("url"):
                all_urls.append(item["url"])
            for ep in item.get("endpoints", []):
                meta = ep.get("endpoint_metadata", {})
                if meta.get("url"):
                    all_urls.append(meta["url"])

        total = data.get("total", 0)
        print(f"  Page {page}: {len(items)} items (total: {total})")

        if page * page_size >= total or len(items) < page_size:
            break
        page += 1

    unique = list(set(all_urls))
    print(f"Total unique URLs collected: {len(unique)}\n")
    return unique


def normalize(url: str) -> str:
    """Strip query params and trailing slash for loose matching."""
    return url.split("?")[0].rstrip("/").lower()


def check(targets: list, registered: list) -> list:
    """Match each target endpoint against the registered list."""
    reg_norm = [normalize(u) for u in registered]
    results = []
    for ep in targets:
        target = normalize(ep["url"])
        # handle path templates like /v1/projects/%s/envs/%s/...
        base = target.split("%")[0].rstrip("/")
        matched = any(r == target or r.startswith(base) for r in reg_norm)
        results.append({**ep, "registered": matched})
    return results


def print_results(results: list):
    yes = [r for r in results if r["registered"]]
    no  = [r for r in results if not r["registered"]]

    print("=" * 65)
    print(f"✅  REGISTERED in OpsAPI Gateway ({len(yes)}/{len(results)})")
    print("=" * 65)
    for r in yes:
        method = r.get("method") or "?"
        print(f"  [{r['product']}] {method:6} {r['url']}")

    print()
    print("=" * 65)
    print(f"❌  NOT REGISTERED in OpsAPI Gateway ({len(no)}/{len(results)})")
    print("=" * 65)
    for r in no:
        method = r.get("method") or "?"
        print(f"  [{r['product']}] {method:6} {r['url']}")

    print()
    print(f"Summary: {len(yes)} registered, {len(no)} not registered out of {len(results)} total.")


def save_results(results: list, output_path: str):
    with open(output_path, "w") as f:
        json.dump(results, f, indent=2)
    print(f"\nFull results saved to: {output_path}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Check if your endpoints are registered in OpsAPI Gateway")
    parser.add_argument("--token",    required=True,                    help="Bearer token from space.shopee.io")
    parser.add_argument("--config",   default="endpoints.json",         help="Path to endpoints config JSON (default: endpoints.json)")
    parser.add_argument("--output",   default="check_results.json",     help="Path to save results (default: check_results.json)")
    parser.add_argument("--base-url", default="https://space.shopee.io/apis/opsgw/v1/endpoint_metadata",
                                                                         help="OpsAPI Gateway base URL")
    args = parser.parse_args()

    endpoints = load_config(args.config)
    registered_urls = fetch_all_endpoints(args.token, args.base_url)
    results = check(endpoints, registered_urls)
    print_results(results)
    save_results(results, args.output)
