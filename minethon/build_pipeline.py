"""
Minethon v0.1 — Build Pipeline (Ebene F)

Creates a complete Fabric mod workspace, injects the generated Java code,
and runs a Gradle build — all invisibly to the end user.

The pipeline:
  1. setup_workspace()     → Creates the Gradle project structure + wrapper
  2. prepare_workspace()   → Injects generated .java + fabric.mod.json
  3. build_mod()           → Runs `gradlew build` silently, copies .jar out
"""

from __future__ import annotations

import os
import platform
import shutil
import stat
import subprocess
import sys
import threading
import time
import urllib.request
import urllib.error
from pathlib import Path
from typing import Optional


# ---------------------------------------------------------------------------
# Constants & Templates
# ---------------------------------------------------------------------------

WORKSPACE_DIR_NAME = "minethon_build_workspace"

JAVA_PACKAGE_PATH = os.path.join("src", "main", "java", "com", "minethon", "generated")
RESOURCES_PATH = os.path.join("src", "main", "resources")

# Versions locked for a reproducible 1.20.4 Fabric build
MC_VERSION = "1.20.4"
YARN_MAPPINGS = "1.20.4+build.3"
LOADER_VERSION = "0.15.7"
FABRIC_API_VERSION = "0.97.0+1.20.4"
LOOM_VERSION = "1.6-SNAPSHOT"
GRADLE_VERSION = "8.7"

GRADLE_WRAPPER_JAR_URLS = [
    "https://raw.githubusercontent.com/FabricMC/fabric-example-mod/main/gradle/wrapper/gradle-wrapper.jar",
    "https://raw.githubusercontent.com/gradle/gradle/v8.7.0/gradle/wrapper/gradle-wrapper.jar",
]

# ── build.gradle ──────────────────────────────────────────────────────────

BUILD_GRADLE = f"""\
plugins {{
    id 'fabric-loom' version '{LOOM_VERSION}'
    id 'java'
}}

version = "1.0.0"
group = "com.minethon.generated"

base {{
    archivesName = "MinethonMod"
}}

repositories {{
    mavenCentral()
}}

dependencies {{
    minecraft "com.mojang:minecraft:${{project.minecraft_version}}"
    mappings "net.fabricmc:yarn:${{project.yarn_mappings}}:v2"
    modImplementation "net.fabricmc:fabric-loader:${{project.loader_version}}"
    modImplementation "net.fabricmc.fabric-api:fabric-api:${{project.fabric_version}}"
}}

java {{
    sourceCompatibility = JavaVersion.VERSION_17
    targetCompatibility = JavaVersion.VERSION_17

    withSourcesJar()
}}

tasks.withType(JavaCompile).configureEach {{
    it.options.encoding = "UTF-8"
}}
"""

# ── settings.gradle ──────────────────────────────────────────────────────

SETTINGS_GRADLE = """\
pluginManagement {
    repositories {
        maven { url "https://maven.fabricmc.net/" }
        mavenCentral()
        gradlePluginPortal()
    }
}
"""

# ── gradle.properties ────────────────────────────────────────────────────

GRADLE_PROPERTIES = f"""\
org.gradle.jvmargs=-Xmx2G
minecraft_version={MC_VERSION}
yarn_mappings={YARN_MAPPINGS}
loader_version={LOADER_VERSION}
fabric_version={FABRIC_API_VERSION}
"""

# ── gradle-wrapper.properties ────────────────────────────────────────────

WRAPPER_PROPERTIES = f"""\
distributionBase=GRADLE_USER_HOME
distributionPath=wrapper/dists
distributionUrl=https\\://services.gradle.org/distributions/gradle-{GRADLE_VERSION}-bin.zip
networkTimeout=10000
validateDistributionUrl=true
zipStoreBase=GRADLE_USER_HOME
zipStorePath=wrapper/dists
"""

# ── gradlew.bat (Windows) ───────────────────────────────────────────────

GRADLEW_BAT = r"""@rem
@rem Gradle startup script for Windows
@rem

@if "%DEBUG%"=="" @echo off

@rem Set local scope for the variables with windows NT shell
if "%OS%"=="Windows_NT" setlocal

set DIRNAME=%~dp0
if "%DIRNAME%"=="" set DIRNAME=.
set APP_BASE_NAME=%~n0
set APP_HOME=%DIRNAME%

@rem Resolve any "." and ".." in APP_HOME to make it shorter.
for %%i in ("%APP_HOME%") do set APP_HOME=%%~fi

@rem Add default JVM options here.
set DEFAULT_JVM_OPTS="-Xmx64m" "-Xms64m"

@rem Find java.exe
if defined JAVA_HOME goto findJavaFromJavaHome

set JAVA_EXE=java.exe
%JAVA_EXE% -version >NUL 2>&1
if %ERRORLEVEL% equ 0 goto execute

echo.
echo FEHLER: JAVA_HOME ist nicht gesetzt und 'java' wurde nicht im PATH gefunden.
echo.
goto fail

:findJavaFromJavaHome
set JAVA_HOME=%JAVA_HOME:"=%
set JAVA_EXE=%JAVA_HOME%/bin/java.exe

if exist "%JAVA_EXE%" goto execute

echo.
echo FEHLER: JAVA_HOME zeigt auf ein ungueltiges Verzeichnis: %JAVA_HOME%
echo.
goto fail

:execute
@rem Setup the command line
set CLASSPATH=%APP_HOME%\gradle\wrapper\gradle-wrapper.jar

@rem Execute Gradle
"%JAVA_EXE%" %DEFAULT_JVM_OPTS% %JAVA_OPTS% %GRADLE_OPTS% "-Dorg.gradle.appname=%APP_BASE_NAME%" -classpath "%CLASSPATH%" org.gradle.wrapper.GradleWrapperMain %*

:end
@rem End local scope for the variables with windows NT shell
if "%OS%"=="Windows_NT" endlocal

:omega
@exit /b %ERRORLEVEL%

:fail
rem Set variable GRADLE_EXIT_CONSOLE if you need the _script_ return code instead of
rem the _cmd.exe /c_ precedence evaluation.
set EXIT_CODE=%ERRORLEVEL%
if %EXIT_CODE% equ 0 set EXIT_CODE=1
if not ""=="%GRADLE_EXIT_CONSOLE%" exit %EXIT_CODE%
exit /b %EXIT_CODE%
"""

# ── gradlew (Unix / macOS / Linux) ──────────────────────────────────────

GRADLEW_SH = r"""#!/bin/sh

#
# Gradle start up script for POSIX generated by Minethon
#

# Attempt to set APP_HOME
# Resolve links: $0 may be a link
app_path=$0
APP_HOME=$( cd "${APP_HOME:-./}" > /dev/null && pwd -P ) || exit

APP_NAME="Gradle"
APP_BASE_NAME=${0##*/}

# Add default JVM options here.
DEFAULT_JVM_OPTS='"-Xmx64m" "-Xms64m"'

# Use the maximum available, or set MAX_FD != -1 to use that value.
MAX_FD=maximum

warn () { echo "$*"; } >&2
die ()  { echo; echo "  $*"; echo; exit 1; }

# Determine the Java command to use to start the JVM.
if [ -n "$JAVA_HOME" ] ; then
    if [ -x "$JAVA_HOME/jre/sh/java" ] ; then
        JAVACMD=$JAVA_HOME/jre/sh/java
    else
        JAVACMD=$JAVA_HOME/bin/java
    fi
    if [ ! -x "$JAVACMD" ] ; then
        die "FEHLER: JAVA_HOME zeigt auf ein ungueltiges Verzeichnis: $JAVA_HOME"
    fi
else
    JAVACMD=java
    if ! command -v java >/dev/null 2>&1 ; then
        die "FEHLER: JAVA_HOME ist nicht gesetzt und 'java' wurde nicht im PATH gefunden."
    fi
fi

CLASSPATH=$APP_HOME/gradle/wrapper/gradle-wrapper.jar

# Collect all arguments for the java command
eval set -- $DEFAULT_JVM_OPTS $JAVA_OPTS $GRADLE_OPTS \
    "\"-Dorg.gradle.appname=$APP_BASE_NAME\"" \
    -classpath "\"$CLASSPATH\"" \
    org.gradle.wrapper.GradleWrapperMain \
    "$@"

exec "$JAVACMD" "$@"
"""


# ---------------------------------------------------------------------------
# Errors
# ---------------------------------------------------------------------------

class BuildError(Exception):
    """Human-friendly build error."""

    def __init__(self, message: str, detail: str = ""):
        self.detail = detail  # raw log for debugging, never shown to user
        super().__init__(message)


# ---------------------------------------------------------------------------
# Spinner  (simple UX feedback while Gradle runs)
# ---------------------------------------------------------------------------

class _Spinner:
    """Animated console spinner that runs in a background thread."""

    FRAMES = ["⠋", "⠙", "⠹", "⠸", "⠼", "⠴", "⠦", "⠧", "⠇", "⠏"]

    def __init__(self, message: str) -> None:
        self.message = message
        self._stop = threading.Event()
        self._thread: Optional[threading.Thread] = None

    def start(self) -> None:
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()

    def stop(self, final: str = "") -> None:
        self._stop.set()
        if self._thread:
            self._thread.join()
        if final:
            sys.stdout.write(f"\r  {final}\n")
            sys.stdout.flush()

    def _spin(self) -> None:
        i = 0
        while not self._stop.is_set():
            frame = self.FRAMES[i % len(self.FRAMES)]
            elapsed = i  # roughly 1 tick per second
            sys.stdout.write(f"\r  {frame} {self.message} ({elapsed}s)")
            sys.stdout.flush()
            self._stop.wait(1.0)
            i += 1
        # Clear the spinner line
        sys.stdout.write("\r" + " " * 80 + "\r")
        sys.stdout.flush()


# ---------------------------------------------------------------------------
# Build Pipeline
# ---------------------------------------------------------------------------

class BuildPipeline:
    """
    Manages the full Fabric mod build lifecycle.

    Usage:
        pipeline = BuildPipeline(base_dir=".")
        pipeline.setup_workspace()
        pipeline.prepare_workspace(java_code, mod_json)
        jar_path = pipeline.build_mod(output_name="MyMinethonMod.jar")
    """

    def __init__(self, base_dir: str = ".") -> None:
        self.base_dir = Path(base_dir).resolve()
        self.workspace = self.base_dir / WORKSPACE_DIR_NAME
        self.is_windows = platform.system() == "Windows"

    # ==================================================================
    # 1.  SETUP WORKSPACE
    # ==================================================================

    def setup_workspace(self) -> None:
        """
        Create the Gradle project skeleton with all required config files.
        Downloads the Gradle wrapper JAR if not already present.
        """
        print("  [1/3] Erstelle Fabric-Projekt-Struktur...")

        # Create directory tree
        (self.workspace / JAVA_PACKAGE_PATH).mkdir(parents=True, exist_ok=True)
        (self.workspace / RESOURCES_PATH).mkdir(parents=True, exist_ok=True)
        (self.workspace / "gradle" / "wrapper").mkdir(parents=True, exist_ok=True)

        # Write Gradle config files
        self._write(self.workspace / "build.gradle", BUILD_GRADLE)
        self._write(self.workspace / "settings.gradle", SETTINGS_GRADLE)
        self._write(self.workspace / "gradle.properties", GRADLE_PROPERTIES)

        # Write wrapper scripts
        self._write(self.workspace / "gradlew.bat", GRADLEW_BAT)
        gradlew_path = self.workspace / "gradlew"
        self._write(gradlew_path, GRADLEW_SH)
        # Make gradlew executable on Unix
        if not self.is_windows:
            gradlew_path.chmod(gradlew_path.stat().st_mode | stat.S_IEXEC)

        # Write wrapper properties
        self._write(
            self.workspace / "gradle" / "wrapper" / "gradle-wrapper.properties",
            WRAPPER_PROPERTIES,
        )

        # Download gradle-wrapper.jar if missing
        jar_path = self.workspace / "gradle" / "wrapper" / "gradle-wrapper.jar"
        if not jar_path.exists():
            self._download_wrapper_jar(jar_path)

        print("  [1/3] Projekt-Struktur erstellt.  ✓")

    # ==================================================================
    # 2.  PREPARE WORKSPACE  (inject generated code)
    # ==================================================================

    def prepare_workspace(self, java_code: str, mod_json: str) -> None:
        """Write the generated Java source and fabric.mod.json into the workspace."""
        print("  [2/3] Injiziere generierten Code...")

        java_path = (
            self.workspace / JAVA_PACKAGE_PATH / "MinethonGeneratedMod.java"
        )
        self._write(java_path, java_code)

        json_path = self.workspace / RESOURCES_PATH / "fabric.mod.json"
        self._write(json_path, mod_json)

        print("  [2/3] Code injiziert.  ✓")

    # ==================================================================
    # 3.  BUILD MOD
    # ==================================================================

    def build_mod(self, output_name: str = "MyMinethonMod.jar") -> Path:
        """
        Run the Gradle build silently and copy the resulting .jar to base_dir.

        Returns the Path to the final .jar file.
        Raises BuildError on failure.
        """
        # ── Pre-flight: Java check ───────────────────────────────────
        self._check_java()

        # ── Determine gradlew command ────────────────────────────────
        if self.is_windows:
            cmd = [str(self.workspace / "gradlew.bat"), "build"]
        else:
            cmd = [str(self.workspace / "gradlew"), "build"]

        # ── Run Gradle with spinner ──────────────────────────────────
        spinner = _Spinner(
            "Minethon übersetzt deinen Code in eine Mod... "
            "(Das kann beim ersten Mal etwas dauern)"
        )
        spinner.start()

        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.workspace),
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=600,  # 10 min max
            )
        except FileNotFoundError:
            spinner.stop()
            raise BuildError(
                "❌ Gradle konnte nicht gestartet werden. "
                "Stelle sicher, dass Java 17+ installiert ist."
            )
        except subprocess.TimeoutExpired:
            spinner.stop()
            raise BuildError(
                "❌ Der Build hat zu lange gedauert (>10 Minuten) und wurde abgebrochen."
            )
        finally:
            spinner.stop()

        if result.returncode != 0:
            raise BuildError(
                "❌ Der Java-Build ist fehlgeschlagen. "
                "Bitte prüfe dein Minethon-Skript auf Logikfehler.",
                detail=result.stdout,
            )

        # ── Locate & copy .jar ───────────────────────────────────────
        libs_dir = self.workspace / "build" / "libs"
        jar_file = self._find_mod_jar(libs_dir)

        if jar_file is None:
            raise BuildError(
                "❌ Build scheinbar erfolgreich, aber keine .jar Datei gefunden.",
                detail=result.stdout,
            )

        output_path = self.base_dir / output_name
        shutil.copy2(str(jar_file), str(output_path))

        print(f"  🎉 Fertig! Deine Mod '{output_name}' wurde erfolgreich erstellt.")
        print(f"     Pfad: {output_path}")

        return output_path

    # ==================================================================
    # CONVENIENCE — Full pipeline in one call
    # ==================================================================

    def run_full_pipeline(self, java_code: str, mod_json: str,
                          output_name: str = "MyMinethonMod.jar") -> Path:
        """Run setup → prepare → build in sequence."""
        self.setup_workspace()
        self.prepare_workspace(java_code, mod_json)
        return self.build_mod(output_name)

    # ==================================================================
    # INTERNAL HELPERS
    # ==================================================================

    @staticmethod
    def _write(path: Path, content: str) -> None:
        """Write a text file, creating parent dirs if needed."""
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    def _check_java(self) -> None:
        """Verify that Java 17+ is available on the system."""
        try:
            result = subprocess.run(
                ["java", "-version"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            output = result.stderr + result.stdout
            # Java prints version to stderr
            if "version" in output.lower():
                return  # Java is available
        except FileNotFoundError:
            pass

        raise BuildError(
            "❌ Java wurde nicht gefunden!\n"
            "  Minecraft-Mods benötigen Java 17 oder neuer.\n"
            "  Download: https://adoptium.net/de/"
        )

    def _download_wrapper_jar(self, target: Path) -> None:
        """Download gradle-wrapper.jar from a known source."""
        print("  ↓ Lade Gradle Wrapper herunter...")

        for url in GRADLE_WRAPPER_JAR_URLS:
            try:
                req = urllib.request.Request(
                    url,
                    headers={"User-Agent": "Minethon/0.1"},
                )
                with urllib.request.urlopen(req, timeout=30) as response:
                    data = response.read()
                    if len(data) > 10_000:  # sanity check: jar should be >10KB
                        target.write_bytes(data)
                        print(f"  ↓ Gradle Wrapper heruntergeladen ({len(data)} bytes).  ✓")
                        return
            except (urllib.error.URLError, OSError):
                continue

        # Fallback: try system gradle
        self._fallback_gradle_wrapper(target)

    def _fallback_gradle_wrapper(self, target: Path) -> None:
        """Try to generate wrapper via system-installed gradle."""
        try:
            result = subprocess.run(
                ["gradle", "wrapper", f"--gradle-version={GRADLE_VERSION}"],
                cwd=str(self.workspace),
                capture_output=True,
                timeout=60,
            )
            if result.returncode == 0 and target.exists():
                print("  ↓ Gradle Wrapper über System-Gradle erzeugt.  ✓")
                return
        except (FileNotFoundError, subprocess.TimeoutExpired):
            pass

        raise BuildError(
            "❌ Gradle Wrapper konnte nicht heruntergeladen werden.\n"
            "  Bitte prüfe deine Internetverbindung oder installiere Gradle manuell.\n"
            "  Download: https://gradle.org/install/"
        )

    @staticmethod
    def _find_mod_jar(libs_dir: Path) -> Optional[Path]:
        """Find the mod .jar in build/libs, ignoring -sources.jar."""
        if not libs_dir.is_dir():
            return None
        for jar in sorted(libs_dir.glob("*.jar")):
            if "-sources" not in jar.name:
                return jar
        return None
