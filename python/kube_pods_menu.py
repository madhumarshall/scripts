#!/usr/bin/env python3
# Purpose: Kubernetes pod and logs menu; includes rollout rollback actions.
# How to run: PowerShell: python $SCRIPTS_HOME/python/kube_pods_menu.py
# Alias (add to ~/.bashrc, see aliases.sh): alias kube-pods-menu='python "$SCRIPTS_HOME/python/kube_pods_menu.py"'
# Review the target and requested changes before running.
import json
import shlex
import shutil
import subprocess
import sys
from datetime import datetime


EXIT_WORDS = {"q", "quit", "exit"}


def is_exit(value: str) -> bool:
    return value.strip().lower() in EXIT_WORDS


def run_bash(command: str) -> int:
    result = subprocess.run(["bash", "-lc", command])
    return result.returncode


def run_bash_capture(command: str):
    result = subprocess.run(["bash", "-lc", command], capture_output=True, text=True)
    return result.returncode, result.stdout, result.stderr


def fetch_json(kube_prefix: str, kubectl_args: str):
    command = kube_prefix + f"kubectl {kubectl_args} -o json"
    code, stdout, stderr = run_bash_capture(command)
    if code != 0:
        return code, None, stderr

    try:
        return 0, json.loads(stdout), ""
    except json.JSONDecodeError as exc:
        return 1, None, f"Failed to parse kubectl JSON output: {exc}"


def fetch_text(kube_prefix: str, kubectl_args: str):
    command = kube_prefix + f"kubectl {kubectl_args}"
    return run_bash_capture(command)


def open_new_terminal(command: str, title: str) -> int:
    if shutil.which("wt"):
        try:
            subprocess.Popen(["wt", "new-tab", "--title", title, "bash", "-lc", command])
            return 0
        except OSError:
            pass

    if shutil.which("cmd"):
        try:
            subprocess.Popen(["cmd", "/c", "start", title, "bash", "-lc", command])
            return 0
        except OSError as exc:
            print(f"Failed to open a new terminal window: {exc}")
            return 1

    print("Could not find a supported terminal launcher for a new window.")
    return 1


def build_kube_switch_prefix(env_name: str) -> str:
    return f'''
source ~/.bashrc 2>/dev/null || true

if command -v usekube >/dev/null 2>&1; then
    usekube {env_name}
elif [ -f ~/.kube-switch.sh ]; then
    source ~/.kube-switch.sh {env_name} 2>/dev/null || bash ~/.kube-switch.sh {env_name}
else
    echo "kube switch not found (need usekube or ~/.kube-switch.sh)"
    exit 1
fi
'''


def select_namespace(namespaces):
    current = list(namespaces)
    while True:
        ns_prefix_input = input("Namespace prefix filter (Enter for all): ").strip()
        if is_exit(ns_prefix_input):
            return None

        ns_prefix = ns_prefix_input.lower()
        matched = [ns for ns in current if ns.lower().startswith(ns_prefix)] if ns_prefix else list(current)

        if not matched:
            print("No namespaces matched that prefix. Try again.")
            continue

        print("\nMatched namespaces:")
        for idx, ns in enumerate(matched, start=1):
            print(f"{idx}. {ns}")

        choice = input("\nSelect namespace number, r to refine again, or q to exit: ").strip().lower()
        if is_exit(choice):
            return None
        if choice in {"r", "refine"}:
            continue
        if choice.isdigit() and 1 <= int(choice) <= len(matched):
            return matched[int(choice) - 1]

        print("Invalid selection. Try again.")


def select_mode():
    print("\nChoose how you want to find pods:")
    print("1. Browse by namespace")
    print("2. Search pod pattern across all namespaces")

    while True:
        choice = input("Select option number or q to exit: ").strip().lower()
        if is_exit(choice):
            return None
        if choice == "1":
            return "namespace"
        if choice == "2":
            return "global-search"
        print("Invalid selection. Try again.")


def sum_restart_count(pod: dict) -> int:
    statuses = pod.get("status", {}).get("containerStatuses", [])
    return sum(item.get("restartCount", 0) for item in statuses)


def pod_images(pod: dict):
    containers = pod.get("spec", {}).get("containers", [])
    return [container.get("image", "<unknown-image>") for container in containers]


def container_names(pod: dict):
    containers = pod.get("spec", {}).get("containers", [])
    return [container.get("name", "<unknown-container>") for container in containers]


def shorten_image(image: str) -> str:
    last_segment = image.rsplit("/", 1)[-1]
    return last_segment if last_segment else image


def compact_images(pod: dict) -> str:
    images = [shorten_image(image) for image in pod_images(pod)]
    if not images:
        return "<no-images>"
    if len(images) == 1:
        return images[0]
    return ", ".join(images[:2]) + (", ..." if len(images) > 2 else "")


def truncate_text(value: str, width: int) -> str:
    if len(value) <= width:
        return value
    if width <= 3:
        return value[:width]
    return value[: width - 3] + "..."


def pod_created_at(pod: dict) -> str:
    timestamp = pod.get("metadata", {}).get("creationTimestamp", "")
    if not timestamp:
        return "-"
    return timestamp.replace("T", " ").replace("Z", " UTC")


def format_pod_line(pod: dict) -> str:
    metadata = pod.get("metadata", {})
    status = pod.get("status", {})
    name = metadata.get("name", "<unknown-pod>")
    phase = status.get("phase", "Unknown")
    restarts = sum_restart_count(pod)
    image_summary = compact_images(pod)
    return f"{name} | {phase} | restarts={restarts} | image={image_summary}"


def format_global_pod_line(pod: dict) -> str:
    metadata = pod.get("metadata", {})
    namespace = metadata.get("namespace", "<unknown-namespace>")
    name = metadata.get("name", "<unknown-pod>")
    status = pod.get("status", {}).get("phase", "Unknown")
    restarts = sum_restart_count(pod)
    return f"{namespace} | {name} | {status} | restarts={restarts}"


def print_table(headers, rows):
    widths = [len(header) for header in headers]
    for row in rows:
        for idx, value in enumerate(row):
            widths[idx] = max(widths[idx], len(value))

    header_line = "  ".join(header.ljust(widths[idx]) for idx, header in enumerate(headers))
    separator_line = "  ".join("-" * widths[idx] for idx in range(len(headers)))
    print(header_line)
    print(separator_line)
    for row in rows:
        print("  ".join(value.ljust(widths[idx]) for idx, value in enumerate(row)))


def print_pod_selection_table(pods):
    rows = []
    for idx, pod in enumerate(pods, start=1):
        rows.append([
            str(idx),
            truncate_text(pod.get("metadata", {}).get("name", "<unknown-pod>"), 44),
            pod.get("status", {}).get("phase", "Unknown"),
            str(sum_restart_count(pod)),
            truncate_text(pod_created_at(pod), 19),
            ", ".join(pod_images(pod)) or "<no-images>",
        ])

    print_table(["#", "POD", "STATUS", "RESTARTS", "CREATED", "IMAGE"], rows)


def print_global_pod_selection_table(pods):
    rows = []
    for idx, pod in enumerate(pods, start=1):
        rows.append([
            str(idx),
            truncate_text(pod.get("metadata", {}).get("namespace", "<unknown-namespace>"), 24),
            truncate_text(pod.get("metadata", {}).get("name", "<unknown-pod>"), 40),
            pod.get("status", {}).get("phase", "Unknown"),
            str(sum_restart_count(pod)),
            truncate_text(pod_created_at(pod), 19),
            ", ".join(pod_images(pod)) or "<no-images>",
        ])

    print_table(["#", "NAMESPACE", "POD", "STATUS", "RESTARTS", "CREATED", "IMAGE"], rows)


def select_from_options(prompt: str, options, allow_back: bool = True):
    while True:
        choice = input(prompt).strip().lower()
        if is_exit(choice):
            return None
        if allow_back and choice in {"b", "back"}:
            return "back"
        if choice.isdigit() and 1 <= int(choice) <= len(options):
            return options[int(choice) - 1]
        print("Invalid selection. Try again.")


def select_pod(pods):
    current = list(pods)
    while True:
        pod_prefix_input = input("Pod prefix filter (Enter for all): ").strip()
        if is_exit(pod_prefix_input):
            return None

        pod_prefix = pod_prefix_input.lower()
        matched = [
            pod
            for pod in current
            if pod.get("metadata", {}).get("name", "").lower().startswith(pod_prefix)
        ] if pod_prefix else list(current)

        if not matched:
            print("No pods matched that prefix. Try again.")
            continue

        print("\nMatched pods:")
        print_pod_selection_table(matched)

        choice = input("\nSelect pod number, r to refine again, or q to exit: ").strip().lower()
        if is_exit(choice):
            return None
        if choice in {"r", "refine"}:
            continue
        if choice.isdigit() and 1 <= int(choice) <= len(matched):
            return matched[int(choice) - 1]

        print("Invalid selection. Try again.")


def select_global_pod(pods, cluster_name: str):
    current = list(pods)
    while True:
        pattern_input = input("Pod name pattern (example: dhs): ").strip()
        if is_exit(pattern_input):
            return None

        pattern = pattern_input.lower()
        matched = [
            pod
            for pod in current
            if pattern in pod.get("metadata", {}).get("name", "").lower()
        ] if pattern else list(current)

        if not matched:
            print("No pods matched that pattern. Try again.")
            continue

        print("\nMatched pods across all namespaces:")
        print(f"Cluster/context: {cluster_name}")
        print_global_pod_selection_table(matched)

        choice = input("\nSelect pod number, r to search again, or q to exit: ").strip().lower()
        if is_exit(choice):
            return None
        if choice in {"r", "refine"}:
            continue
        if choice.isdigit() and 1 <= int(choice) <= len(matched):
            return matched[int(choice) - 1]

        print("Invalid selection. Try again.")


def show_pod_summary(pod: dict):
    metadata = pod.get("metadata", {})
    status = pod.get("status", {})
    spec = pod.get("spec", {})
    print("\nSelected pod details:")
    print(f"Name: {metadata.get('name', '<unknown-pod>')}")
    print(f"Namespace: {metadata.get('namespace', '<unknown-namespace>')}")
    print(f"Phase: {status.get('phase', 'Unknown')}")
    print(f"Created: {pod_created_at(pod)}")
    print(f"Pod IP: {status.get('podIP', '<none>')}")
    print(f"Node: {spec.get('nodeName', '<no-node>')}")
    print(f"Restarts: {sum_restart_count(pod)}")
    print(f"Images: {', '.join(pod_images(pod)) or '<no-images>'}")


def get_cluster_name(kube_prefix: str) -> str:
    code, stdout, _stderr = fetch_text(kube_prefix, "config current-context")
    if code != 0:
        return "<unknown-context>"
    cluster_name = stdout.strip()
    return cluster_name or "<unknown-context>"


def choose_container(pod: dict, purpose: str):
    names = container_names(pod)
    if not names:
        print("This pod has no containers in the spec.")
        return None
    if len(names) == 1:
        return names[0]

    print(f"\nContainers available for {purpose}:")
    for idx, name in enumerate(names, start=1):
        print(f"{idx}. {name}")
    return select_from_options("Select container number, b to go back, or q to exit: ", names)


def prompt_log_directory() -> str:
    log_dir = input("Log save directory [/c/logs]: ").strip()
    if is_exit(log_dir):
        return ""
    return log_dir or "/c/logs"


def sanitize_filename(value: str) -> str:
    cleaned = []
    for char in value:
        if char.isalnum() or char in {"-", "_", "."}:
            cleaned.append(char)
        else:
            cleaned.append("_")
    return "".join(cleaned).strip("_") or "pod-log"


def build_log_file_path(log_dir: str, pod_name: str, container_name: str, previous: bool = False) -> str:
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    suffix = "previous" if previous else "current"
    filename = sanitize_filename(f"{pod_name}_{container_name}_{suffix}_{timestamp}.log")
    return f"{log_dir.rstrip('/')}/{filename}"


def get_first_owner(resource: dict):
    owners = resource.get("metadata", {}).get("ownerReferences", [])
    return owners[0] if owners else None


def build_logs_command(namespace: str, pod_name: str, container_name: str, previous: bool = False, follow: bool = False) -> str:
    safe_namespace = shlex.quote(namespace)
    safe_pod = shlex.quote(pod_name)
    safe_container = shlex.quote(container_name)
    previous_flag = " --previous" if previous else ""
    follow_flag = " -f" if follow else ""
    return f"kubectl logs -n {safe_namespace} {safe_pod} -c {safe_container}{previous_flag}{follow_flag}"


def resolve_rollout_target(kube_prefix: str, namespace: str, pod: dict):
    owner = get_first_owner(pod)
    if not owner:
        return 1, None, "No owner resource found for this pod."

    owner_kind = owner.get("kind")
    owner_name = owner.get("name")
    safe_namespace = shlex.quote(namespace)

    if owner_kind == "ReplicaSet" and owner_name:
        safe_rs = shlex.quote(owner_name)
        code, rs_data, stderr = fetch_json(kube_prefix, f"get rs -n {safe_namespace} {safe_rs}")
        if code != 0:
            return code, None, stderr
        rs_owner = get_first_owner(rs_data)
        if rs_owner and rs_owner.get("kind") == "Deployment":
            return 0, ("deployment", rs_owner.get("name")), ""
        return 0, ("replicaset", owner_name), ""

    if owner_kind == "Deployment" and owner_name:
        return 0, ("deployment", owner_name), ""
    if owner_kind == "DaemonSet" and owner_name:
        return 0, ("daemonset", owner_name), ""

    return 1, None, f"Rollback is not configured for owner kind: {owner_kind or 'unknown'}"


def run_pod_logs(kube_prefix: str, namespace: str, pod: dict, previous: bool = False, follow: bool = False):
    pod_name = pod.get("metadata", {}).get("name", "")
    container_name = choose_container(pod, "logs")
    if container_name in {None, "back"}:
        return 0

    command = kube_prefix + build_logs_command(namespace, pod_name, container_name, previous=previous, follow=follow)
    return run_bash(command)


def open_live_logs_in_new_terminal(kube_prefix: str, namespace: str, pod: dict):
    pod_name = pod.get("metadata", {}).get("name", "")
    container_name = choose_container(pod, "live logs")
    if container_name in {None, "back"}:
        return 0

    logs_command = build_logs_command(namespace, pod_name, container_name, previous=False, follow=True)
    terminal_command = (
        kube_prefix
        + logs_command
        + "\nprintf '\nLive logs stopped. Press Enter to close...\n'\nread _\n"
    )
    title = f"logs-{pod_name[:30]}"
    return open_new_terminal(terminal_command, title)


def save_pod_logs_to_file(kube_prefix: str, namespace: str, pod: dict, previous: bool = False):
    pod_name = pod.get("metadata", {}).get("name", "")
    container_name = choose_container(pod, "saving logs")
    if container_name in {None, "back"}:
        return 0

    log_dir = prompt_log_directory()
    if not log_dir:
        return 0

    log_file = build_log_file_path(log_dir, pod_name, container_name, previous=previous)
    safe_log_dir = shlex.quote(log_dir)
    safe_log_file = shlex.quote(log_file)
    logs_command = build_logs_command(namespace, pod_name, container_name, previous=previous, follow=False)
    command = (
        kube_prefix
        + f"mkdir -p {safe_log_dir}\n"
        + f"{logs_command} > {safe_log_file}\n"
        + f"echo Saved logs to {safe_log_file}\n"
    )
    return run_bash(command)


def pod_logs_menu(kube_prefix: str, namespace: str, pod: dict) -> int:
    actions = [
        ("View current logs here", lambda: run_pod_logs(kube_prefix, namespace, pod, previous=False, follow=False)),
        ("View live logs here", lambda: run_pod_logs(kube_prefix, namespace, pod, previous=False, follow=True)),
        ("Open live logs in new terminal", lambda: open_live_logs_in_new_terminal(kube_prefix, namespace, pod)),
        ("View previous logs here", lambda: run_pod_logs(kube_prefix, namespace, pod, previous=True, follow=False)),
        ("Save current logs to file", lambda: save_pod_logs_to_file(kube_prefix, namespace, pod, previous=False)),
        ("Save previous logs to file", lambda: save_pod_logs_to_file(kube_prefix, namespace, pod, previous=True)),
        ("Back to pod actions", None),
    ]

    while True:
        print("\nLog actions:")
        for idx, (label, _) in enumerate(actions, start=1):
            print(f"{idx}. {label}")

        selected = select_from_options("Select log action number, b to go back, or q to exit: ", actions)
        if selected is None:
            return 0
        if selected == "back":
            return 0

        label, action = selected
        if label == "Back to pod actions":
            return 0

        code = action()
        if code != 0:
            print("\nLog command failed. Check kubectl access, container name, and log path.")


def run_describe_pod(kube_prefix: str, namespace: str, pod: dict):
    pod_name = pod.get("metadata", {}).get("name", "")
    safe_namespace = shlex.quote(namespace)
    safe_pod = shlex.quote(pod_name)
    return run_bash(kube_prefix + f"kubectl describe pod -n {safe_namespace} {safe_pod}")


def run_pod_events(kube_prefix: str, namespace: str, pod: dict):
    pod_name = pod.get("metadata", {}).get("name", "")
    safe_namespace = shlex.quote(namespace)
    safe_pod = shlex.quote(pod_name)
    command = kube_prefix + (
        "kubectl get events -n "
        f"{safe_namespace} --field-selector involvedObject.name={safe_pod} --sort-by=.lastTimestamp"
    )
    return run_bash(command)


def show_rollout_history(kube_prefix: str, namespace: str, pod: dict):
    code, target, stderr = resolve_rollout_target(kube_prefix, namespace, pod)
    if code != 0:
        print(stderr)
        return code

    resource_kind, resource_name = target
    safe_namespace = shlex.quote(namespace)
    safe_name = shlex.quote(resource_name)
    print(f"\nRollout target: {resource_kind}/{resource_name}")
    return run_bash(kube_prefix + f"kubectl rollout history {resource_kind}/{safe_name} -n {safe_namespace}")


def rollback_rollout(kube_prefix: str, namespace: str, pod: dict):
    code, target, stderr = resolve_rollout_target(kube_prefix, namespace, pod)
    if code != 0:
        print(stderr)
        return code

    resource_kind, resource_name = target
    if resource_kind not in {"deployment", "daemonset"}:
        print(f"Rollback is only enabled for deployment/daemonset. Found {resource_kind}/{resource_name}.")
        return 1

    confirm = input(f"Rollback {resource_kind}/{resource_name} to the previous revision? (y/N): ").strip().lower()
    if is_exit(confirm):
        return 0
    if confirm not in {"y", "yes"}:
        print("Rollback cancelled.")
        return 0

    safe_namespace = shlex.quote(namespace)
    safe_name = shlex.quote(resource_name)
    code = run_bash(kube_prefix + f"kubectl rollout undo {resource_kind}/{safe_name} -n {safe_namespace}")
    if code == 0:
        print("\nChecking rollout status...\n")
        return run_bash(kube_prefix + f"kubectl rollout status {resource_kind}/{safe_name} -n {safe_namespace}")
    return code


def pod_actions_menu(kube_prefix: str, namespace: str, pod: dict) -> str:
    actions = [
        ("Show pod summary", lambda: (show_pod_summary(pod), 0)[1]),
        ("Logs options", lambda: pod_logs_menu(kube_prefix, namespace, pod)),
        ("Describe pod", lambda: run_describe_pod(kube_prefix, namespace, pod)),
        ("Show pod events", lambda: run_pod_events(kube_prefix, namespace, pod)),
        ("Show deployed image history", lambda: show_rollout_history(kube_prefix, namespace, pod)),
        ("Rollback to previous deployed image", lambda: rollback_rollout(kube_prefix, namespace, pod)),
        ("Show namespace pod table", None),
        ("Choose another pod", None),
        ("Return to main menu", None),
    ]

    while True:
        print("\nAvailable actions:")
        for idx, (label, _) in enumerate(actions, start=1):
            print(f"{idx}. {label}")

        selected = select_from_options("Select action number, b to go back, or q to exit: ", actions)
        if selected is None:
            return "exit"
        if selected == "back":
            return "pod-list"

        label, action = selected
        if label == "Choose another pod":
            return "pod-list"
        if label == "Return to main menu":
            return "main-menu"
        if label == "Show namespace pod table":
            safe_namespace = shlex.quote(namespace)
            code = run_bash(kube_prefix + f"kubectl get pods -n {safe_namespace} -o wide")
            if code != 0:
                print("Failed to show namespace pod table.")
            continue

        code = action()
        if code != 0:
            print("\nCommand failed. Check kubectl access, pod state, and rollout support for this workload.")


def browse_namespace_flow(kube_prefix: str, namespaces) -> int:
    while True:
        namespace = select_namespace(namespaces)
        if namespace is None:
            print("Exited.")
            return 0

        safe_namespace = shlex.quote(namespace)
        code, pod_data, stderr = fetch_json(kube_prefix, f"get pods -n {safe_namespace}")
        if code != 0:
            print("Failed to fetch pods.")
            if stderr.strip():
                print(stderr.strip())
            return code

        pods = pod_data.get("items", []) if pod_data else []
        if not pods:
            print("No pods found in this namespace.")
            continue

        selected_pod = select_pod(pods)
        if selected_pod is None:
            print("Exited.")
            return 0

        show_pod_summary(selected_pod)
        next_step = pod_actions_menu(kube_prefix, namespace, selected_pod)
        if next_step == "exit":
            print("Exited.")
            return 0
        if next_step == "main-menu":
            return 0


def global_pod_search_flow(kube_prefix: str) -> int:
    cluster_name = get_cluster_name(kube_prefix)
    code, pod_data, stderr = fetch_json(kube_prefix, "get pods -A")
    if code != 0:
        print("Failed to search pods across all namespaces.")
        if stderr.strip():
            print(stderr.strip())
        return code

    pods = pod_data.get("items", []) if pod_data else []
    if not pods:
        print("No pods found in this cluster.")
        return 1

    while True:
        selected_pod = select_global_pod(pods, cluster_name)
        if selected_pod is None:
            print("Exited.")
            return 0

        namespace = selected_pod.get("metadata", {}).get("namespace", "")
        print(f"\nSelected cluster/context: {cluster_name}")
        show_pod_summary(selected_pod)
        next_step = pod_actions_menu(kube_prefix, namespace, selected_pod)
        if next_step == "exit":
            print("Exited.")
            return 0
        if next_step == "main-menu":
            return 0


def main() -> int:
    allowed_envs = {"dev", "qa", "uat", "prod"}

    while True:
        print("Kubernetes Pod Viewer")
        print("This runs: usekube <env> ; browse namespaces or search pods ; run pod actions")
        print("Type q/quit/exit at any prompt to stop.")

        env_input = input("Environment (dev/qa/uat/prod) [dev]: ").strip()
        if is_exit(env_input):
            print("Exited.")
            return 0
        env_name = env_input or "dev"
        if env_name not in allowed_envs:
            print("Invalid environment. Use one of: dev, qa, uat, prod")
            continue

        kube_prefix = build_kube_switch_prefix(env_name)

        print(f"\nFetching namespaces for env={env_name}...\n")
        ns_cmd = kube_prefix + "kubectl get ns --no-headers -o custom-columns=:metadata.name"
        code, stdout, stderr = run_bash_capture(ns_cmd)
        if code != 0:
            print("Failed to fetch namespaces.")
            if stderr.strip():
                print(stderr.strip())
            return code

        namespaces = [line.strip() for line in stdout.splitlines() if line.strip()]
        if not namespaces:
            print("No namespaces found.")
            return 1

        mode = select_mode()
        if mode is None:
            print("Exited.")
            return 0
        if mode == "namespace":
            browse_namespace_flow(kube_prefix, namespaces)
        else:
            global_pod_search_flow(kube_prefix)


if __name__ == "__main__":
    sys.exit(main())
