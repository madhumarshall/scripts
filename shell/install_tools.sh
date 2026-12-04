#!/usr/bin/env bash
# Purpose: Menu to install or upgrade dev tools (Git Bash, VS Code Insiders, DBeaver, MongoDB Compass, IntelliJ) per-user without admin.
# How to run: bash shell/install_tools.sh   (Git Bash on Windows; needs winget)   or   bash shell/install_tools.sh --status
# Alias: alias install-tools='bash "$SCRIPTS_HOME/shell/install_tools.sh"'
# Never elevates: every install uses winget --scope user. If a package has no per-user installer it is reported, not forced.
set -uo pipefail

# key | winget id | label | folder pattern under %LOCALAPPDATA% (detects installs not tracked by winget)
TOOLS=(
  "git|Git.Git|Git for Windows (Git Bash)|Programs/Git"
  "vscode|Microsoft.VisualStudioCode.Insiders|Visual Studio Code Insiders|Programs/Microsoft VS Code Insiders"
  "dbeaver|DBeaver.DBeaver.Community|DBeaver Community|Programs/DBeaver*"
  "compass|MongoDB.Compass.Full|MongoDB Compass|Programs/MongoDBCompass*"
  "idea-ce|JetBrains.IntelliJIDEA.Community|IntelliJ IDEA Community|Programs/IntelliJ IDEA Community*"
  "idea-ult|JetBrains.IntelliJIDEA.Ultimate|IntelliJ IDEA Ultimate|Programs/IntelliJ IDEA*"
  "toolbox|JetBrains.Toolbox|JetBrains Toolbox (per-user way to manage IntelliJ)|JetBrains/Toolbox"
)

WINGET_COMMON=(--exact --source winget --scope user --silent --accept-package-agreements --accept-source-agreements)
INSTALLED=""

is_admin() { id -G 2>/dev/null | tr ' ' '\n' | grep -qx 544; }

check_env() {
  echo "=== Environment check ==="
  echo "  OS            : $(uname -s)"
  if is_admin; then echo "  Elevated      : YES (running as admin - user-scope installs still preferred)"
  else echo "  Elevated      : no (good: installs are per-user)"; fi
  if command -v winget >/dev/null 2>&1; then echo "  winget        : $(winget --version 2>/dev/null | tr -d '\r')"
  else
    echo "  winget        : MISSING - install 'App Installer' from the Microsoft Store (no admin needed), then retry."
    return 1
  fi
  if command -v git >/dev/null 2>&1; then echo "  git           : $(git --version | tr -d '\r')  [$(command -v git)]"
  else echo "  git           : not on PATH (option 1 installs it)"; fi
  if curl -sS -m 8 -o /dev/null https://cdn.winget.microsoft.com 2>/dev/null; then echo "  network       : ok"
  else echo "  network       : probe failed (proxy/VPN?) - not fatal, winget may still work"; fi
  echo
}

refresh_installed() { INSTALLED="$(winget list --source winget --accept-source-agreements 2>/dev/null | tr -d '\r')"; }

status_of() {
  local id="$1"
  if grep -qiF -- "$id" <<<"$INSTALLED"; then echo "installed"; return; fi
  if [ -n "$dir" ]; then
    for p in "$LOCALAPPDATA"/$dir; do [ -e "$p" ] && { echo "installed (not winget-managed)"; return; }; done
  fi
  echo "not installed"
}

show_menu() {
  echo "=== Install tools (per-user, no admin) ==="
  local i=1 entry key id label
  for entry in "${TOOLS[@]}"; do
    IFS='|' read -r key id label dir <<<"$entry"
    printf "  %d) %-62s [%s]\n" "$i" "$label" "$(status_of "$id" "$dir")"
    i=$((i + 1))
  done
  echo "  a) Install ALL not-yet-installed (except IntelliJ Ultimate)"
  echo "  u) Upgrade every tool listed above that is installed"
  echo "  r) Re-check environment / refresh status"
  echo "  q) Quit"
}

install_one() {
  local id="$1" label="$2" dir="${3:-}"
  if [[ "$(status_of "$id" "$dir")" == installed* ]]; then
    echo ">> $label already installed (use 'u' to upgrade)."
    return 0
  fi
  echo ">> Installing $label ($id) for current user ..."
  if winget install --id "$id" "${WINGET_COMMON[@]}"; then
    echo ">> $label installed."
  else
    echo "!! $label failed. Likely no per-user installer for this package or a network issue."
    echo "   Nothing was elevated. Try the JetBrains Toolbox option for IntelliJ, or ask IT for admin install."
    return 1
  fi
}

upgrade_one() {
  local id="$1" label="$2"
  echo ">> Upgrading $label ..."
  winget upgrade --id "$id" "${WINGET_COMMON[@]}" || echo "   (no upgrade available or failed for $label)"
}

post_note() {
  echo
  echo "Note: a newly installed Git needs a new Git Bash window to appear on PATH."
  echo "      Installs land under %LOCALAPPDATA%\\Programs (per-user)."
}

status_only() { refresh_installed; local entry key id label
  for entry in "${TOOLS[@]}"; do IFS='|' read -r key id label dir <<<"$entry"; printf "%-62s %s\n" "$label" "$(status_of "$id" "$dir")"; done; }

main() {
  check_env || exit 1
  refresh_installed
  if [ "${1:-}" = "--status" ]; then status_only; return; fi
  while true; do
    show_menu
    read -r -p "Choose (number, a, u, r, q; several numbers separated by space): " sel || break
    case "$sel" in
      q|Q|"") break ;;
      r|R) check_env; refresh_installed ;;
      a|A)
        for entry in "${TOOLS[@]}"; do IFS='|' read -r key id label dir <<<"$entry"
          [ "$key" = "idea-ult" ] && continue
          install_one "$id" "$label" "$dir"
        done
        refresh_installed; post_note ;;
      u|U)
        for entry in "${TOOLS[@]}"; do IFS='|' read -r key id label dir <<<"$entry"
          [[ "$(status_of "$id" "$dir")" == "installed" ]] && upgrade_one "$id" "$label"
        done
        refresh_installed ;;
      *)
        for n in $sel; do
          if [[ "$n" =~ ^[0-9]+$ ]] && [ "$n" -ge 1 ] && [ "$n" -le "${#TOOLS[@]}" ]; then
            IFS='|' read -r key id label dir <<<"${TOOLS[$((n - 1))]}"
            install_one "$id" "$label" "$dir"
          else echo "Invalid choice: $n"; fi
        done
        refresh_installed; post_note ;;
    esac
    echo
  done
}

main "$@"
