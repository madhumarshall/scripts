#!/usr/bin/env bash
# Purpose: Builds and runs ANY Java service (Maven or Gradle, Java 8 to the latest) with the right JDK picked automatically.
# How to run: Git Bash / Ubuntu: bash run_java_service.sh [run|build|info] [project-dir] [options] [-- extra app args]
# Alias (add to ~/.bashrc, see aliases.sh): alias run-java-service='bash "$SCRIPTS_HOME/shell/run_java_service.sh"'
# Alias: alias run-java='bash /path/to/my-scripts/shell/run_java_service.sh'
# Examples:
#   run-java                                   # menu: asks for the folder, then builds and runs it
#   run-java run ~/code/orders --profile dev --port 8081
#   run-java run . --java 11 --with-tests      # force JDK 11 and run the tests during the build
#   run-java run . --config-uri https://config.example.com --label main --debug 5005
#   run-java info .                            # only show what was detected (build tool, Java version, JDKs found)
#   run-java build .                           # build only
# Options: --java N  --profile NAME  --port N  --config-uri URL  --label NAME  --debug PORT  --with-tests
#          --mem 512m|1g  --env KEY=VALUE (repeatable)   everything after "--" is passed to the application.
# Secrets: pass them as environment variables (export DB_PASSWORD=...), never as arguments.
set -uo pipefail

CMD="run"; DIR=""; JAVA_WANT=""; PROFILE=""; PORT=""; CONFIG_URI=""; LABEL=""; DEBUG=""; TESTS=0; MEM=""
ENVS=(); APP_ARGS=()

die() { echo "ERROR: $*" >&2; exit 1; }
say() { echo "[run-java] $*"; }

# ---------- arguments ----------
if [[ "${1:-}" =~ ^(run|build|info)$ ]]; then CMD="$1"; shift; fi
if [[ -n "${1:-}" && "${1:0:1}" != "-" ]]; then DIR="$1"; shift; fi
while [ $# -gt 0 ]; do
  case "$1" in
    --java) JAVA_WANT="${2:?--java needs a number}"; shift 2 ;;
    --profile) PROFILE="${2:?}"; shift 2 ;;
    --port) PORT="${2:?}"; shift 2 ;;
    --config-uri) CONFIG_URI="${2:?}"; shift 2 ;;
    --label) LABEL="${2:?}"; shift 2 ;;
    --debug) DEBUG="${2:?}"; shift 2 ;;
    --mem) MEM="${2:?}"; shift 2 ;;
    --env) ENVS+=("${2:?}"); shift 2 ;;
    --with-tests) TESTS=1; shift ;;
    -h|--help) sed -n '2,19p' "$0"; exit 0 ;;
    --) shift; APP_ARGS+=("$@"); break ;;
    *) die "Unknown option: $1 (use --help)" ;;
  esac
done

if [ -z "$DIR" ]; then
  read -r -p "Project folder [$(pwd)]: " DIR
  DIR="${DIR:-$(pwd)}"
fi
DIR="${DIR/#\~/$HOME}"
[ -d "$DIR" ] || die "Folder not found: $DIR"
cd "$DIR" || exit 1

# ---------- detect build tool ----------
TOOL=""
if [ -f pom.xml ]; then TOOL="maven"
elif ls build.gradle build.gradle.kts >/dev/null 2>&1; then TOOL="gradle"
else die "No pom.xml or build.gradle(.kts) in $(pwd)"; fi

# ---------- detect required Java version ----------
norm() { local v="$1"; v="${v#1.}"; echo "${v%%.*}" | tr -cd '0-9'; }

detect_java_version() {
  local v="" f
  if [ "$TOOL" = maven ]; then
    f=pom.xml
    for tag in maven.compiler.release maven.compiler.source maven.compiler.target java.version release source target; do
      v="$(grep -m1 -oE "<$tag>[^<$]+</$tag>" "$f" 2>/dev/null | sed -E 's/<[^>]+>//g')"
      [ -n "$v" ] && { norm "$v"; return; }
    done
  else
    f="$(ls build.gradle.kts build.gradle 2>/dev/null | head -1)"
    v="$(grep -m1 -oE 'JavaLanguageVersion\.of\(([0-9]+)\)' "$f" 2>/dev/null | grep -oE '[0-9]+')"
    [ -z "$v" ] && v="$(grep -m1 -E '(sourceCompatibility|targetCompatibility|jvmTarget)' "$f" 2>/dev/null | grep -oE '(1\.)?[0-9]+(\.[0-9]+)?' | head -1)"
    [ -n "$v" ] && { norm "$v"; return; }
  fi
  echo ""
}

# Spring Boot raises the minimum Java: 2.x -> 8, 3.x -> 17, 4.x -> 17
spring_boot_min() {
  local sb
  sb="$(grep -m1 -A2 -E 'spring-boot-starter-parent|org.springframework.boot' pom.xml build.gradle build.gradle.kts 2>/dev/null \
        | grep -oE '[0-9]+\.[0-9]+\.[0-9]+' | head -1)"
  case "${sb%%.*}" in 3|4|5) echo 17 ;; 2) echo 8 ;; *) echo "" ;; esac
}

REQ="${JAVA_WANT:-$(detect_java_version)}"
SBMIN="$(spring_boot_min)"
if [ -n "$SBMIN" ] && { [ -z "$REQ" ] || [ "$REQ" -lt "$SBMIN" ]; }; then REQ="$SBMIN"; fi

# ---------- find installed JDKs ----------
declare -A JDKS   # major -> JAVA_HOME
add_jdk() {
  local home="$1" bin ver major
  bin="$home/bin/java"; [ -x "$bin" ] || bin="$home/bin/java.exe"; [ -x "$bin" ] || return
  ver="$("$bin" -version 2>&1 | head -1 | grep -oE '"[^"]+"' | tr -d '"')"
  [ -n "$ver" ] || return
  major="$(norm "$ver")"
  [ -n "$major" ] && [ -z "${JDKS[$major]:-}" ] && JDKS[$major]="$home"
}
scan_jdks() {
  local d
  [ -n "${JAVA_HOME:-}" ] && add_jdk "$JAVA_HOME"
  for d in /usr/lib/jvm/* /opt/java/* /opt/jdk* /usr/local/opt/openjdk* "$HOME"/.sdkman/candidates/java/* \
           "$HOME"/.jdks/* "$HOME"/.asdf/installs/java/* \
           "/c/Program Files/Java"/* "/c/Program Files/Amazon Corretto"/* "/c/Program Files/Eclipse Adoptium"/* \
           "/c/Program Files/Microsoft"/jdk* "/c/Program Files/Zulu"/* "/c/Program Files/OpenJDK"/*; do
    [ -d "$d" ] && add_jdk "$d"
  done
  command -v java >/dev/null 2>&1 && add_jdk "$(dirname "$(dirname "$(readlink -f "$(command -v java)" 2>/dev/null || command -v java)")")"
}
scan_jdks

pick_jdk() {  # exact match, else the lowest installed version that is newer than required
  local want="$1" m best=""
  [ -z "$want" ] && return
  [ -n "${JDKS[$want]:-}" ] && { echo "$want"; return; }
  for m in $(printf '%s\n' "${!JDKS[@]}" | sort -n); do
    [ "$m" -gt "$want" ] && { best="$m"; break; }
  done
  echo "$best"
}

if [ "$CMD" = info ] || [ -z "$REQ" ]; then
  say "build tool : $TOOL"
  say "needs Java : ${REQ:-unknown}"
  say "JDKs found : $(printf '%s\n' "${!JDKS[@]}" | sort -n | tr '\n' ' ')"
  [ "$CMD" = info ] && exit 0
  read -r -p "Could not detect the Java version. Which one to use? (e.g. 8, 11, 17, 21) " REQ
  [ -n "$REQ" ] || die "No Java version given"
fi

USE="$(pick_jdk "$REQ")"
if [ -z "$USE" ]; then
  say "Java $REQ is not installed. Installed: $(printf '%s\n' "${!JDKS[@]}" | sort -n | tr '\n' ' ')"
  echo "Install it, then run again:"
  echo "  Ubuntu : sudo apt install -y openjdk-$REQ-jdk      (Java 8: openjdk-8-jdk)"
  echo "  SDKMAN : curl -s https://get.sdkman.io | bash; sdk install java \$(sdk list java | grep -m1 \" $REQ\\.\" | awk '{print \$NF}')"
  echo "  Windows: winget install EclipseAdoptium.Temurin.$REQ.JDK"
  exit 1
fi
export JAVA_HOME="${JDKS[$USE]}"
export PATH="$JAVA_HOME/bin:$PATH"
[ "$USE" != "$REQ" ] && say "Java $REQ not found - using newer Java $USE"
say "$TOOL project, Java $USE ($JAVA_HOME)"

# ---------- build ----------
for kv in "${ENVS[@]:-}"; do [ -n "$kv" ] && export "${kv?}"; done
SKIP_ARGS=(); [ "$TESTS" = 0 ] && SKIP_ARGS=(-DskipTests)

if [ "$TOOL" = maven ]; then
  MVN="mvn"; [ -x ./mvnw ] && MVN="./mvnw"; command -v "$MVN" >/dev/null 2>&1 || [ -x "$MVN" ] || die "Maven not found (install maven or add mvnw)"
  say "Building: $MVN -q clean package ${SKIP_ARGS[*]}"
  "$MVN" -q clean package ${SKIP_ARGS[@]+"${SKIP_ARGS[@]}"} || die "Build failed"
  JAR="$(ls -t target/*.jar 2>/dev/null | grep -vE '(-sources|-javadoc|-plain|original-)' | head -1)"
else
  GR="gradle"; [ -x ./gradlew ] && GR="./gradlew"; command -v "$GR" >/dev/null 2>&1 || [ -x "$GR" ] || die "Gradle not found (install gradle or add gradlew)"
  GSKIP=(); [ "$TESTS" = 0 ] && GSKIP=(-x test)
  say "Building: $GR clean build ${GSKIP[*]}"
  "$GR" clean build ${GSKIP[@]+"${GSKIP[@]}"} || die "Build failed"
  JAR="$(ls -t build/libs/*.jar 2>/dev/null | grep -vE '(-sources|-javadoc|-plain)' | head -1)"
fi
[ "$CMD" = build ] && { say "Build finished: ${JAR:-no jar produced}"; exit 0; }
[ -n "$JAR" ] || die "No runnable jar found after the build (is this a library, or a war/multi-module project?)"

# ---------- run ----------
JVM=()
[ -n "$MEM" ] && JVM+=("-Xmx$MEM")
[ -n "$DEBUG" ] && JVM+=("-agentlib:jdwp=transport=dt_socket,server=y,suspend=n,address=*:$DEBUG")
[ -n "$PORT" ] && APP_ARGS+=("--server.port=$PORT")
[ -n "$PROFILE" ] && APP_ARGS+=("--spring.profiles.active=$PROFILE")
if [ -n "$CONFIG_URI" ]; then
  APP_ARGS+=("--spring.config.import=optional:configserver:$CONFIG_URI" "--spring.cloud.config.uri=$CONFIG_URI")
  [ -n "$LABEL" ] && APP_ARGS+=("--spring.cloud.config.label=$LABEL")
fi

say "Starting: java ${JVM[*]:-} -jar $JAR ${APP_ARGS[*]:-}   (Ctrl+C to stop)"
exec java ${JVM[@]+"${JVM[@]}"} -jar "$JAR" ${APP_ARGS[@]+"${APP_ARGS[@]}"}
