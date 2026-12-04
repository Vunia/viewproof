#!/usr/bin/env bash
# Publish the web demo: rebuild data.js, then push the site/ folder to the gh-pages branch (served by GitHub Pages).
set -e
cd "$(dirname "$0")/.."
"${PYTHON:-python3}" site/export_data.py
git add site && git commit -m "Update web demo data" || true
git push origin "$(git subtree split --prefix site HEAD)":refs/heads/gh-pages --force
