#!/bin/bash
# Purpose: Shows container images for a selected Kubernetes pod.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/kubectlgetImage.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias kubectlget-image='bash "$SCRIPTS_HOME/shell/kubectlgetImage.sh"'

read -p "Enter namespace: " ns
read -p "Enter pod name: " pod

kubectl get pod "$pod" -n "$ns" -o jsonpath='{.spec.containers[0].image}'
echo
