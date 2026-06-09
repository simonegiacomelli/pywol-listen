#!/bin/bash
# cd in the current script folder
cd "$(dirname "$0")"

main() {
  echo "Starting pywol-listen..."
  while true; do
    python3 main.py
    echo "Restarting in 300 seconds..."
    sleep 300;
  done
}

main 2>&1 | tee >(logger -t pywol-listen)
