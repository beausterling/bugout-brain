#!/usr/bin/env bash
set -euo pipefail

project_root=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
dist_root="$project_root/dist"

rm -rf "$dist_root"
mkdir -p "$dist_root/server" "$dist_root/.openai"
cp "$project_root/worker/index.js" "$dist_root/server/index.js"
cp "$project_root/.openai/hosting.json" "$dist_root/.openai/hosting.json"

echo "Built $dist_root"
cp -r "$project_root/drizzle" "$dist_root/drizzle"
cd "$project_root"
python3 scripts/plates.py
./node_modules/.bin/esbuild worker/kit.js --bundle --format=esm --minify --legal-comments=inline --outfile=dist/kit.tmp
node scripts/pack.mjs
rm dist/kit.tmp
