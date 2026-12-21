#!/usr/bin/env bash
set -euo pipefail

# One-command Cloudflare Worker deployment for PDF edge proxy & nationwide analytics.
# Run this once on your Mac after logging in to your Cloudflare account.
cd "$(dirname "$0")"

echo "1/4 Checking Cloudflare login..."
npx --yes wrangler whoami >/dev/null 2>&1 || npx --yes wrangler login

echo "2/4 Deploying PDF Edge Proxy (cea-pdf-proxy)..."
npx --yes wrangler deploy --config wrangler.toml

echo "3/4 Preparing D1 database for analytics (cea-analytics)..."
npx --yes wrangler d1 create cea-analytics || true
npx --yes wrangler d1 execute cea-analytics --remote --file=schema.sql || true

echo "4/4 Done! Next:"
echo "  - Copy the deployed cea-pdf-proxy URL into window.CEA_PDF_PROXY in assets/site.js"
echo "  - Bind D1 'cea-analytics' as DB and set ADMIN_TOKEN when deploying worker/analytics.js"
echo "  - Run: python3 build_fast_bundles.py && git push"
