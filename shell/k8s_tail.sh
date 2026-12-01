#!/bin/bash
# Purpose: Shows or follows logs for a matching Kubernetes pod.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/k8s_tail.sh <env> <app> [lines] [-f]
# Alias (add to ~/.bashrc, see aliases.sh): alias k8s-tail='bash "$SCRIPTS_HOME/shell/k8s_tail.sh"'
# Replace <placeholders>; do not type the angle brackets.
# Tail logs of the first pod matching an app name.
# Usage: k8s_tail.sh <env:dev|qa|uat|prod> <app> [lines=100] [-f]
ENV=${1:?env}; APP=${2:?app}; N=${3:-100}; F=$4
K="/c/kubectl/kubectl.exe --kubeconfig /c/kubectl/$ENV.yaml"
read NS POD < <($K get pods -A --no-headers -o custom-columns=NS:.metadata.namespace,NAME:.metadata.name | grep "$APP" | head -1)
[ -z "$POD" ] && { echo "No pod matching '$APP' in $ENV"; exit 1; }
echo "ENV=$ENV NS=$NS POD=$POD"
$K -n "$NS" logs $F "$POD" --tail="$N"
