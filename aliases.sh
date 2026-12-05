# Source this from ~/.bashrc:   source /c/Agents/my-scripts/aliases.sh
# Auto-detects where the repo lives, so it works on any machine.
export SCRIPTS_HOME="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
[ -f "$SCRIPTS_HOME/shell/gitacct.sh" ] && source "$SCRIPTS_HOME/shell/gitacct.sh"  # gitacct function

alias analyze='bash "$SCRIPTS_HOME/shell/analyze.sh"'  # shell/analyze.sh
alias alias-any='bash "$SCRIPTS_HOME/shell/aliasAnyProgramOrScipt.sh"'
alias devpilot='bash "$SCRIPTS_HOME/shell/devpilot.sh"'  # shell/devpilot.sh
alias git-account='bash "$SCRIPTS_HOME/shell/git_account.sh"'  # shell/git_account.sh
alias ai-clis='bash "$SCRIPTS_HOME/shell/install_ai_clis.sh"'  # shell/install_ai_clis.sh
alias install-ai-clis='bash "$SCRIPTS_HOME/shell/install_ai_clis.sh"'
alias install-tools='bash "$SCRIPTS_HOME/shell/install_tools.sh"'  # shell/install_tools.sh
alias k8s-tail='bash "$SCRIPTS_HOME/shell/k8s_tail.sh"'  # shell/k8s_tail.sh
alias kube-pods-menu='python "$SCRIPTS_HOME/python/kube_pods_menu.py"'  # python/kube_pods_menu.py
alias kubectl-logs-dynamic='bash "$SCRIPTS_HOME/shell/kubectlLogsDynamic.sh"'  # shell/kubectlLogsDynamic.sh
alias kubectl-port-forward-and-swagger='bash "$SCRIPTS_HOME/shell/kubectlPortForwardAndSwagger.sh"'  # shell/kubectlPortForwardAndSwagger.sh
alias kubectlget-image='bash "$SCRIPTS_HOME/shell/kubectlgetImage.sh"'  # shell/kubectlgetImage.sh
alias legacy-app-env-setup-and-analysis='bash "$SCRIPTS_HOME/shell/legacyAppEnvSetupAndAnalysis.sh"'  # shell/legacyAppEnvSetupAndAnalysis.sh
alias logs-analyzer='python "$SCRIPTS_HOME/python/logsAnalyzer.py"'  # python/logsAnalyzer.py
alias redisclijava='bash "$SCRIPTS_HOME/shell/redisclijava.sh"'  # shell/redisclijava.sh
alias release-helper='bash "$SCRIPTS_HOME/shell/releaseHelper.sh"'  # shell/releaseHelper.sh
alias rovo-upgrade='pwsh -NoProfile -File "$SCRIPTS_HOME/powershell/rovo_upgrade.ps1"'  # powershell/rovo_upgrade.ps1
alias run-java-service='bash "$SCRIPTS_HOME/shell/run_java_service.sh"'  # shell/run_java_service.sh
alias sync-branch='bash "$SCRIPTS_HOME/shell/sync-branch.sh"'  # shell/sync-branch.sh
alias versions-check='bash "$SCRIPTS_HOME/shell/versionsCheck.sh"'  # shell/versionsCheck.sh
