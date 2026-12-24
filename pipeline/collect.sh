#!/bin/bash
# first-friction collector wrapper — invoked by launchd.
export HOME=/Users/bluebirddoodle
export PATH=/opt/homebrew/bin:/usr/bin:/bin
cd /Users/bluebirddoodle/Documents/workspace/first-friction/first-friction
exec /opt/homebrew/bin/python3 pipeline/collect.py >> data/collect.log 2>&1
