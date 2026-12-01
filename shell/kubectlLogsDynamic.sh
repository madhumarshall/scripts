#!/bin/bash
# Purpose: Saves pod logs from its configured namespace to a local file.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/kubectlLogsDynamic.sh <pod-name> <file-suffix>
# Alias (add to ~/.bashrc, see aliases.sh): alias kubectl-logs-dynamic='bash "$SCRIPTS_HOME/shell/kubectlLogsDynamic.sh"'
# Replace <placeholders>; do not type the angle brackets.

# Usage check
if [ "$#" -ne 2 ]; then
  echo "Usage: $0 <pod-name> <file-suffix>"
  echo "Example: $0 dhs-domain-api-dev1-85999789d9-bmlqt 050613"
  exit 1
fi

POD_NAME=$1
SUFFIX=$2
NAMESPACE="fulfillment"

OUTPUT_DIR="/c/workspace/logs/dhs-domain-api"
OUTPUT_FILE="$OUTPUT_DIR/latestfulllog$SUFFIX.log"

echo "Fetching logs for pod: $POD_NAME"
echo "Saving to: $OUTPUT_FILE"

kubectl logs -n $NAMESPACE $POD_NAME --tail=-1 --timestamps=true > "$OUTPUT_FILE"

echo "✅ Logs saved successfully!"
