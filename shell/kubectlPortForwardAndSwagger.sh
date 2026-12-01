#!/bin/bash
# Purpose: Forwards a Kubernetes pod port and opens its Swagger interface.
# How to run: Git Bash: bash $SCRIPTS_HOME/shell/kubectlPortForwardAndSwagger.sh
# Alias (add to ~/.bashrc, see aliases.sh): alias kubectl-port-forward-and-swagger='bash "$SCRIPTS_HOME/shell/kubectlPortForwardAndSwagger.sh"'

read -p "Enter namespace: " ns
read -p "Enter pod name: " pod

# local:container
kubectl port-forward pod/"$pod" 8081:8080 -n "$ns" &

sleep 2

start http://localhost:8081/v1/dhs-domain-api/swagger-ui/index.html#/
