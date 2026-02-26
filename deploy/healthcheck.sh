#!/usr/bin/env bash
set -euo pipefail

if ! systemctl is-active --quiet gmail-slack-alert; then
  echo "gmail-slack-alert service is not active"
  exit 1
fi

echo "gmail-slack-alert service is active"
