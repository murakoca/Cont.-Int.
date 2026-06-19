"""
Pipeline Engine - Core logic for CI/CD stages
Handles both simulation and real execution
"""

import os
import subprocess
import threading
import time
import random
from enum import Enum
from dataclasses import dataclass, field
from typing import Optional, List, Callable, Dict, Any


class StageStatus(Enum):
    PENDING = "pending"
    RUNNING = "running"
    SUCCESS = "success"
    FAILED = "failed"
    SKIPPED = "skipped"
    WAITING = "waiting"


class RunMode(Enum):
    SIMULATION = "simulation"
    REAL = "real"


@dataclass
class StageResult:
    stage_name: str
    status: StageStatus
    output: List[str] = field(default_factory=list)
    duration: float = 0.0
    error: Optional[str] = None
    metrics: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PipelineConfig:
    project_path: str = ""
    run_mode: RunMode = RunMode.SIMULATION
    # Real mode settings
    server_type: str = ""          # jenkins, github_actions, gitlab_ci, local
    server_url: str = ""
    server_user: str = ""
    server_token: str = ""
    docker_enabled: bool = False
    kubernetes_enabled: bool = False
    sonarqube_enabled: bool = False
    sonarqube_url: str = ""
    sonarqube_token: str = ""
    deploy_target: str = ""        # local, remote_ssh, docker, k8s
    ssh_host: str = ""
    ssh_user: str = ""
    ssh_key_path: str = ""
    registry_url: str = ""
    image_name: str = ""


STAGE_DEFINITIONS = [
    {
        "id": "code",
        "name": "CODE",
        "subtitle": "Commit Changes",
        "icon": "</>",
        "color": "#00f5ff",
        "description": "Source code analysis, linting, and commit validation",
        "sim_steps": [
            "📁 Scanning project directory...",
            "🔍 Detecting programming language...",
            "📋 Reading project structure...",
            "✅ Validating file encoding (UTF-8)...",
            "🔎 Running static analysis...",
            "📊 Counting lines of code...",
            "✅ Code stage completed successfully",
        ],
        "real_steps": [
            "git status",
            "git log --oneline -5",
            "git diff --stat HEAD~1",
        ]
    },
    {
        "id": "integrate",
        "name": "INTEGRATE",
        "subtitle": "Merge & Build",
        "icon": "⛓",
        "color": "#7c3aed",
        "description": "Branch integration, merge conflict detection, dependency resolution",
        "sim_steps": [
            "🌿 Checking current branch...",
            "🔀 Simulating merge with main...",
            "🔍 Scanning for merge conflicts...",
            "📦 Resolving dependency graph...",
            "🔗 Checking integration points...",
            "✅ No conflicts detected",
            "✅ Integration stage completed",
        ],
        "real_steps": [
            "git branch -a",
            "git fetch origin",
        ]
    },
    {
        "id": "build",
        "name": "BUILD",
        "subtitle": "Compile Source",
        "icon": "🔨",
        "color": "#f59e0b",
        "description": "Compile source code, install dependencies, create build artifacts",
        "sim_steps": [
            "📦 Installing dependencies...",
            "🔨 Compiling source files...",
            "🗜️  Optimizing assets...",
            "📁 Creating build directory...",
            "🔗 Linking libraries...",
            "📊 Build size: 2.4 MB",
            "✅ Build completed in 12.3s",
        ],
        "real_steps": [
            "detect_and_build",  # Special: auto-detect build system
        ]
    },
    {
        "id": "test",
        "name": "TEST",
        "subtitle": "Automated Tests",
        "icon": "✓",
        "color": "#10b981",
        "description": "Unit tests, integration tests, coverage report generation",
        "sim_steps": [
            "🧪 Discovering test files...",
            "🔬 Running unit tests...",
            "⚡ Test 1/5: test_core.py ... PASSED",
            "⚡ Test 2/5: test_utils.py ... PASSED",
            "⚡ Test 3/5: test_api.py ... PASSED",
            "⚡ Test 4/5: test_integration.py ... PASSED",
            "⚡ Test 5/5: test_edge_cases.py ... PASSED",
            "📊 Coverage: 87.3%",
            "✅ All 5 tests passed",
        ],
        "real_steps": [
            "detect_and_test",  # Special: auto-detect test framework
        ]
    },
    {
        "id": "quality",
        "name": "QUALITY",
        "subtitle": "Code Quality Scan",
        "icon": "🛡",
        "color": "#3b82f6",
        "description": "SonarQube / flake8 / pylint quality gate, security vulnerabilities",
        "sim_steps": [
            "🔍 Initializing quality scanner...",
            "📋 Analyzing code complexity...",
            "🐛 Checking for bugs (0 found)...",
            "🔒 Security vulnerability scan...",
            "📏 Code duplication: 2.1%",
            "📊 Maintainability index: A",
            "🏆 Quality Gate: PASSED",
            "✅ Quality stage completed",
        ],
        "real_steps": [
            "run_linter",
            "run_sonarqube",
        ]
    },
    {
        "id": "package",
        "name": "PACKAGE",
        "subtitle": "Create Artifact",
        "icon": "📦",
        "color": "#ec4899",
        "description": "Docker image build, artifact archiving, registry push",
        "sim_steps": [
            "🐳 Preparing Docker build context...",
            "📋 Reading Dockerfile...",
            "🔨 Building image layer 1/4...",
            "🔨 Building image layer 2/4...",
            "🔨 Building image layer 3/4...",
            "🔨 Building image layer 4/4...",
            "🏷️  Tagging image: myapp:latest",
            "✅ Image built: 145 MB",
            "✅ Package stage completed",
        ],
        "real_steps": [
            "docker build",
            "docker tag",
        ]
    },
    {
        "id": "deploy",
        "name": "DEPLOY",
        "subtitle": "Release to Environment",
        "icon": "🚀",
        "color": "#f97316",
        "description": "Deploy to target environment (local/SSH/Docker/Kubernetes)",
        "sim_steps": [
            "🎯 Connecting to deploy target...",
            "📋 Checking target health...",
            "⬆️  Uploading artifact...",
            "🔄 Stopping old container...",
            "▶️  Starting new container...",
            "🏥 Running health checks...",
            "🟢 Service is healthy",
            "✅ Deployment completed successfully",
        ],
        "real_steps": [
            "deploy_artifact",
        ]
    },
    {
        "id": "monitor",
        "name": "MONITOR",
        "subtitle": "Monitor & Feedback",
        "icon": "📡",
        "color": "#06b6d4",
        "description": "Post-deployment monitoring, metrics collection, alerts",
        "sim_steps": [
            "📡 Initializing monitoring...",
            "💚 CPU Usage: 12%",
            "💚 Memory: 256 MB / 1024 MB",
            "💚 Response time: 45ms",
            "💚 Error rate: 0.00%",
            "📊 Dashboard updated",
            "🔔 Alerts configured",
            "✅ Monitoring active — Pipeline Complete! 🎉",
        ],
        "real_steps": [
            "check_health",
            "collect_metrics",
        ]
    },
]


class PipelineEngine:
    """Core engine managing pipeline execution"""

    def __init__(self):
        self.config = PipelineConfig()
        self.stages = STAGE_DEFINITIONS.copy()
        self.results: Dict[str, StageResult] = {}
        self._stop_requested = False
        self._current_thread: Optional[threading.Thread] = None

    def set_config(self, config: PipelineConfig):
        self.config = config

    def stop(self):
        self._stop_requested = True

    def detect_project_info(self) -> Dict[str, str]:
        """Auto-detect language, framework, build tool from project path"""
        path = self.config.project_path
        info = {
            "language": "Unknown",
            "framework": "Unknown",
            "build_tool": "Unknown",
            "test_framework": "Unknown",
            "has_docker": "No",
            "files_count": "0",
        }

        if not path or not os.path.isdir(path):
            return info

        files = []
        for root, dirs, filenames in os.walk(path):
            dirs[:] = [d for d in dirs if d not in ['.git', '__pycache__', 'node_modules', '.venv', 'venv']]
            for f in filenames:
                files.append(f)

        info["files_count"] = str(len(files))

        # Language detection
        ext_counts = {}
        for f in files:
            ext = os.path.splitext(f)[1].lower()
            if ext:
                ext_counts[ext] = ext_counts.get(ext, 0) + 1

        if ext_counts.get('.py', 0) > 0:
            info["language"] = "Python"
            if 'requirements.txt' in files:
                info["build_tool"] = "pip"
            if 'pyproject.toml' in files:
                info["build_tool"] = "poetry/pip"
            if 'setup.py' in files or 'setup.cfg' in files:
                info["build_tool"] = "setuptools"
            # Test framework
            if 'pytest.ini' in files or 'conftest.py' in files:
                info["test_framework"] = "pytest"
            elif 'tox.ini' in files:
                info["test_framework"] = "tox"
            else:
                info["test_framework"] = "pytest (auto-detect)"

        elif ext_counts.get('.js', 0) > 0 or ext_counts.get('.ts', 0) > 0:
            info["language"] = "JavaScript/TypeScript"
            if 'package.json' in files:
                info["build_tool"] = "npm/yarn"
            info["test_framework"] = "jest/mocha"

        elif ext_counts.get('.java', 0) > 0:
            info["language"] = "Java"
            if 'pom.xml' in files:
                info["build_tool"] = "Maven"
            elif 'build.gradle' in files:
                info["build_tool"] = "Gradle"
            info["test_framework"] = "JUnit"

        elif ext_counts.get('.go', 0) > 0:
            info["language"] = "Go"
            info["build_tool"] = "go build"
            info["test_framework"] = "go test"

        # Docker
        if 'Dockerfile' in files or 'docker-compose.yml' in files:
            info["has_docker"] = "Yes"

        # Framework hints
        if info["language"] == "Python":
            if 'manage.py' in files:
                info["framework"] = "Django"
            elif any('flask' in f.lower() for f in files):
                info["framework"] = "Flask"
            elif 'app.py' in files or 'main.py' in files:
                info["framework"] = "FastAPI/Generic"

        return info

    def run_simulation_stage(
        self,
        stage_def: dict,
        on_log: Callable,
        on_progress: Callable,
    ) -> StageResult:
        """Simulate a pipeline stage with realistic delays"""
        result = StageResult(stage_name=stage_def["name"], status=StageStatus.RUNNING)
        start = time.time()
        steps = stage_def["sim_steps"]

        for i, step in enumerate(steps):
            if self._stop_requested:
                result.status = StageStatus.FAILED
                result.error = "Pipeline stopped by user"
                return result

            time.sleep(random.uniform(0.4, 0.9))
            on_log(step)
            on_progress(int((i + 1) / len(steps) * 100))

        result.status = StageStatus.SUCCESS
        result.duration = time.time() - start
        return result

    def run_real_stage(
        self,
        stage_def: dict,
        on_log: Callable,
        on_progress: Callable,
    ) -> StageResult:
        """Execute a real pipeline stage"""
        result = StageResult(stage_name=stage_def["name"], status=StageStatus.RUNNING)
        start = time.time()
        path = self.config.project_path

        try:
            stage_id = stage_def["id"]
            stage_passed = True  # default for stages that are purely informational (code/integrate)

            if stage_id == "code":
                self._real_code_stage(path, on_log, on_progress)

            elif stage_id == "integrate":
                self._real_integrate_stage(path, on_log, on_progress)

            elif stage_id == "build":
                stage_passed = self._real_build_stage(path, on_log, on_progress)

            elif stage_id == "test":
                stage_passed = self._real_test_stage(path, on_log, on_progress)

            elif stage_id == "quality":
                stage_passed = self._real_quality_stage(path, on_log, on_progress)

            elif stage_id == "package":
                stage_passed = self._real_package_stage(path, on_log, on_progress)

            elif stage_id == "deploy":
                stage_passed = self._real_deploy_stage(path, on_log, on_progress)

            elif stage_id == "monitor":
                stage_passed = self._real_monitor_stage(path, on_log, on_progress)

            result.status = StageStatus.SUCCESS if stage_passed else StageStatus.FAILED
            if not stage_passed and not result.error:
                result.error = f"{stage_def['name']} reported a real failure — see console output above"

        except Exception as e:
            result.status = StageStatus.FAILED
            result.error = str(e)
            on_log(f"❌ Error: {e}")

        result.duration = time.time() - start
        return result

    def _run_cmd(self, cmd: str, cwd: str, on_log: Callable, max_lines: Optional[int] = None) -> tuple:
        """
        Run a shell command and stream output.
        max_lines, if given, truncates DISPLAYED output to the first N lines —
        done in Python so the real process exit code is never masked by a
        shell pipe to head/tail (which always exits 0 itself).
        """
        on_log(f"$ {cmd}")
        try:
            proc = subprocess.Popen(
                cmd, shell=True, cwd=cwd,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, bufsize=1
            )
            output = []
            shown = 0
            truncated_notice_shown = False
            for line in proc.stdout:
                line = line.rstrip()
                if line:
                    output.append(line)
                    if max_lines is None or shown < max_lines:
                        on_log(f"  {line}")
                        shown += 1
                    elif not truncated_notice_shown:
                        on_log(f"  ... (output truncated, {len(output)}+ lines total)")
                        truncated_notice_shown = True
            proc.wait()
            return proc.returncode, output
        except Exception as e:
            on_log(f"  ⚠ {e}")
            return 1, []

    def _pip_install(self, args: str, path: str, on_log: Callable, max_lines: Optional[int] = None) -> tuple:
        """
        Portable pip install: tries a normal install first. Only adds the
        Debian-specific --break-system-packages flag (PEP 668) on retry, and
        only if pip's own error output actually names that flag — so this
        stays correct on Windows/macOS/venvs/older pip where the flag
        doesn't exist or isn't needed, instead of hardcoding it everywhere.
        """
        rc, out = self._run_cmd(f"pip install {args}", path, on_log, max_lines=max_lines)
        if rc != 0 and any("externally-managed-environment" in l or "break-system-packages" in l for l in out):
            on_log("  ℹ Environment is externally managed — retrying with --break-system-packages")
            rc, out = self._run_cmd(f"pip install {args} --break-system-packages", path, on_log, max_lines=max_lines)
        return rc, out

    def _real_code_stage(self, path, on_log, on_progress):
        on_log("📁 Scanning project structure...")
        on_progress(10)
        info = self.detect_project_info()
        on_log(f"  Language: {info['language']}")
        on_log(f"  Framework: {info['framework']}")
        on_log(f"  Files: {info['files_count']}")
        on_progress(40)

        # Git status
        rc, out = self._run_cmd("git status --short", path, on_log)
        on_progress(60)

        # Git log
        self._run_cmd("git log --oneline -3", path, on_log)
        on_progress(80)

        on_log("✅ Code analysis complete")
        on_progress(100)

    def _real_integrate_stage(self, path, on_log, on_progress):
        on_log("🌿 Checking branches...")
        on_progress(20)
        self._run_cmd("git branch -v", path, on_log)
        on_progress(50)
        self._run_cmd("git fetch --dry-run 2>&1 || echo 'No remote configured'", path, on_log)
        on_progress(80)
        on_log("✅ Integration checks passed")
        on_progress(100)

    def _real_build_stage(self, path, on_log, on_progress) -> bool:
        """Returns True if the build genuinely succeeded, False if the critical build command failed."""
        on_log("🔨 Auto-detecting build system...")
        on_progress(10)
        info = self.detect_project_info()
        build_rc = 0  # tracks the exit code of the command that actually defines build success

        if info["language"] == "Python":
            if os.path.exists(os.path.join(path, "requirements.txt")):
                on_log("📦 Installing Python dependencies...")
                build_rc, _ = self._pip_install("-r requirements.txt -q", path, on_log, max_lines=15)
            elif os.path.exists(os.path.join(path, "pyproject.toml")):
                on_log("📦 Installing via pyproject.toml...")
                build_rc, _ = self._pip_install(".", path, on_log, max_lines=15)
            on_progress(70)
            on_log("🔍 Syntax check...")
            compile_rc, _ = self._run_cmd(
                "python -m py_compile $(find . -name '*.py' -not -path './.git/*' | head -50)",
                path, on_log
            )
            if compile_rc == 0:
                on_log("  No syntax errors")
            build_rc = build_rc or compile_rc

        elif info["language"] == "JavaScript/TypeScript":
            on_log("📦 Installing npm dependencies...")
            build_rc, _ = self._run_cmd("npm install", path, on_log, max_lines=20)
            on_progress(50)
            has_build_script = subprocess.run(
                "node -e \"const p=require('./package.json'); process.exit(p.scripts && p.scripts.build ? 0 : 1)\"",
                shell=True, cwd=path, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            ).returncode == 0
            if has_build_script:
                rc2, _ = self._run_cmd("npm run build", path, on_log, max_lines=20)
                build_rc = build_rc or rc2
            else:
                on_log("  ℹ No 'build' script defined in package.json — dependency install is the build step here")

        elif info["language"] == "Java":
            if os.path.exists(os.path.join(path, "pom.xml")):
                build_rc, _ = self._run_cmd("mvn compile -q", path, on_log, max_lines=30)
            elif os.path.exists(os.path.join(path, "build.gradle")):
                build_rc, _ = self._run_cmd("gradle build", path, on_log, max_lines=30)
            else:
                on_log("  ⚠ No pom.xml or build.gradle found")
                build_rc = 1

        elif info["language"] == "Go":
            build_rc, _ = self._run_cmd("go build ./...", path, on_log, max_lines=30)

        else:
            on_log(f"  ℹ No build step defined for language: {info['language']}")

        on_progress(100)
        success = (build_rc == 0)
        on_log("✅ Build completed" if success else f"❌ Build failed (exit code {build_rc})")
        return success

    def _real_test_stage(self, path, on_log, on_progress) -> bool:
        """Returns True only if the test runner actually exited 0 (all tests passed)."""
        on_log("🧪 Auto-detecting test framework...")
        on_progress(10)
        info = self.detect_project_info()
        test_rc = 0
        tests_were_run = False

        if info["language"] == "Python":
            has_pytest = subprocess.run("python -m pytest --version", shell=True, cwd=path,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_pytest:
                on_log("🔬 Running pytest...")
                on_progress(30)
                test_rc, out = self._run_cmd("python -m pytest --tb=short -v", path, on_log, max_lines=50)
                tests_were_run = True
                if test_rc == 5:
                    on_log("  ℹ pytest exited with 'no tests collected' — nothing to verify")
                on_progress(80)

                has_cov = subprocess.run("python -c 'import pytest_cov'", shell=True, cwd=path,
                                          stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
                if has_cov:
                    self._run_cmd("python -m pytest --cov=. --cov-report=term-missing", path, on_log, max_lines=15)
                else:
                    on_log("  ℹ pytest-cov not installed — skipping coverage report (pip install pytest-cov to enable)")
            else:
                on_log("  ⚠ pytest is not installed — run the BUILD stage for real first, or install it manually")
                test_rc = 1

        elif info["language"] == "JavaScript/TypeScript":
            test_rc, _ = self._run_cmd("npm test -- --watchAll=false", path, on_log, max_lines=30)
            tests_were_run = True

        elif info["language"] == "Java":
            test_rc, _ = self._run_cmd("mvn test -q", path, on_log, max_lines=30)
            tests_were_run = True

        elif info["language"] == "Go":
            test_rc, _ = self._run_cmd("go test ./... -v", path, on_log, max_lines=30)
            tests_were_run = True

        else:
            on_log(f"  ℹ No test runner defined for language: {info['language']}")
            test_rc = 1

        on_progress(100)
        # "No tests collected" (rc 5) is treated as a pass-through, not a hard failure —
        # there's simply nothing to assert yet, which is different from a real failing assertion.
        success = (test_rc == 0) or (test_rc == 5 and tests_were_run)
        if success:
            on_log("✅ Test stage completed")
        else:
            on_log(f"❌ Tests failed (exit code {test_rc}) — see output above for which assertions failed")
        return success

    def _real_quality_stage(self, path, on_log, on_progress) -> bool:
        """
        Quality scanning is informational by design (matches real-world CI setups
        where linters report findings without auto-failing the build, unless a
        team configures a strict gate). Returns False only if a configured tool
        (e.g. SonarQube) was explicitly requested but could not run at all.
        """
        on_log("🔍 Running code quality checks...")
        on_progress(10)
        info = self.detect_project_info()
        any_tool_ran = False
        sonar_requested_but_failed = False

        if info["language"] == "Python":
            has_flake8 = subprocess.run("python -m flake8 --version", shell=True, cwd=path,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_flake8:
                on_log("📋 Running flake8...")
                rc, out = self._run_cmd(
                    "python -m flake8 . --max-line-length=120 --exclude=.git,__pycache__,.venv,venv",
                    path, on_log, max_lines=30
                )
                any_tool_ran = True
                on_log(f"  📊 flake8 found {len(out)} issue(s)" if rc != 0 else "  📊 flake8: no issues found")
            else:
                on_log("  ℹ flake8 not installed — skipping (pip install flake8 to enable)")
            on_progress(40)

            has_pylint = subprocess.run("python -m pylint --version", shell=True, cwd=path,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_pylint:
                on_log("📋 Running pylint (sample)...")
                self._run_cmd(
                    "python -m pylint $(find . -name '*.py' -not -path './.git/*' | head -5) --score=y",
                    path, on_log, max_lines=15
                )
                any_tool_ran = True
            else:
                on_log("  ℹ pylint not installed — skipping (pip install pylint to enable)")
            on_progress(70)

        elif info["language"] == "JavaScript/TypeScript":
            has_eslint = subprocess.run("npx --no-install eslint --version", shell=True, cwd=path,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_eslint:
                self._run_cmd("npx eslint .", path, on_log, max_lines=30)
                any_tool_ran = True
            else:
                on_log("  ℹ eslint not configured for this project — skipping")

        if self.config.sonarqube_enabled and self.config.sonarqube_url:
            has_sonar = subprocess.run("sonar-scanner --version", shell=True, cwd=path,
                                        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_sonar:
                on_log(f"🌐 Connecting to SonarQube at {self.config.sonarqube_url}...")
                rc, _ = self._run_cmd(
                    f"sonar-scanner -Dsonar.host.url={self.config.sonarqube_url} "
                    f"-Dsonar.login={self.config.sonarqube_token}",
                    path, on_log, max_lines=15
                )
                any_tool_ran = True
                sonar_requested_but_failed = (rc != 0)
            else:
                on_log("  ⚠ sonar-scanner CLI not found on this machine — install it to enable real SonarQube scans")
                sonar_requested_but_failed = True

        on_progress(100)
        if not any_tool_ran:
            on_log("  ℹ No quality tools were available to run on this machine")
        on_log("✅ Quality checks complete (informational — findings above don't block the pipeline)")
        return not sonar_requested_but_failed

    def _real_package_stage(self, path, on_log, on_progress) -> bool:
        """Returns True only if the artifact was actually produced (real exit code 0)."""
        pkg_rc = 0

        if self.config.docker_enabled:
            has_docker = subprocess.run("docker --version", shell=True,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if not has_docker:
                on_log("  ⚠ Docker is not installed or not on PATH — cannot build a real image")
                return False

            on_log("🐳 Building Docker image...")
            on_progress(10)
            image_tag = self.config.image_name or "myapp:latest"

            if not os.path.exists(os.path.join(path, "Dockerfile")):
                on_log("⚠ No Dockerfile found — creating minimal Dockerfile...")
                info = self.detect_project_info()
                dockerfile = self._generate_dockerfile(info)
                df_path = os.path.join(path, "Dockerfile.generated")
                with open(df_path, 'w') as f:
                    f.write(dockerfile)
                on_log(f"  Generated: {df_path}")
                cmd = f"docker build -f Dockerfile.generated -t {image_tag} ."
            else:
                cmd = f"docker build -t {image_tag} ."

            pkg_rc, _ = self._run_cmd(cmd, path, on_log, max_lines=40)
            on_progress(80)

            if pkg_rc == 0 and self.config.registry_url:
                on_log(f"⬆ Pushing to {self.config.registry_url}...")
                tagged = f"{self.config.registry_url}/{image_tag}"
                tag_rc, _ = self._run_cmd(f"docker tag {image_tag} {tagged}", path, on_log)
                if tag_rc == 0:
                    push_rc, _ = self._run_cmd(f"docker push {tagged}", path, on_log, max_lines=10)
                    pkg_rc = pkg_rc or push_rc
        else:
            on_log("📦 Creating distribution package...")
            info = self.detect_project_info()
            if info["language"] == "Python":
                has_build = subprocess.run("python -m build --version", shell=True, cwd=path,
                                            stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
                if has_build:
                    pkg_rc, _ = self._run_cmd("python -m build", path, on_log, max_lines=10)
                elif os.path.exists(os.path.join(path, "setup.py")):
                    on_log("  ℹ 'build' module not installed — falling back to setup.py sdist")
                    pkg_rc, _ = self._run_cmd("python setup.py sdist", path, on_log, max_lines=10)
                else:
                    on_log("  ⚠ Neither the 'build' module nor setup.py is available — install with: pip install build")
                    pkg_rc = 1
            else:
                on_log("  ℹ No packaging tool defined for this language in this app yet")
                pkg_rc = 1

        on_progress(100)
        success = (pkg_rc == 0)
        on_log("✅ Package stage completed — artifact ready" if success else f"❌ Packaging failed (exit code {pkg_rc})")
        return success

    def _real_deploy_stage(self, path, on_log, on_progress) -> bool:
        """Returns True only if the real deploy command actually exited 0."""
        target = self.config.deploy_target
        on_log(f"🚀 Deploying to: {target}")
        on_progress(10)
        deploy_rc = 0

        if target == "local":
            on_log("🖥  Deploying locally...")
            on_progress(40)
            image_tag = self.config.image_name or "myapp:latest"
            if self.config.docker_enabled:
                self._run_cmd("docker stop myapp-container", path, on_log)  # ok if this fails (container may not exist)
                deploy_rc, _ = self._run_cmd(f"docker run -d --name myapp-container {image_tag}", path, on_log, max_lines=10)
            else:
                on_log("  Application files are in place; start the app manually or wire up a process manager")

        elif target == "docker":
            on_log("🐳 Deploying with Docker Compose...")
            on_progress(30)
            if os.path.exists(os.path.join(path, "docker-compose.yml")):
                deploy_rc, _ = self._run_cmd("docker-compose up -d --build", path, on_log, max_lines=20)
            else:
                on_log("  ⚠ No docker-compose.yml found in the project")
                deploy_rc = 1

        elif target == "ssh":
            on_log(f"🔐 Connecting to {self.config.ssh_host} via SSH...")
            on_progress(30)
            if self.config.ssh_host and self.config.ssh_user:
                key_opt = f"-i {self.config.ssh_key_path}" if self.config.ssh_key_path else ""
                # BatchMode=yes + ConnectTimeout: fail fast instead of hanging on a
                # password prompt that this subprocess could never answer anyway.
                cmd = (
                    f"ssh -o BatchMode=yes -o ConnectTimeout=10 -o StrictHostKeyChecking=accept-new "
                    f"{key_opt} {self.config.ssh_user}@{self.config.ssh_host} 'echo SSH connection successful'"
                )
                deploy_rc, out = self._run_cmd(cmd, path, on_log, max_lines=10)
                if deploy_rc != 0 and any("Permission denied" in l for l in out):
                    on_log("  ℹ Key-based auth failed — BatchMode blocks password prompts; set up an SSH key for real deploys")
            else:
                on_log("  ⚠ SSH host/user not configured")
                deploy_rc = 1

        elif target == "kubernetes":
            on_log("☸ Deploying to Kubernetes...")
            on_progress(30)
            kubectl_rc, _ = self._run_cmd("kubectl version --client", path, on_log, max_lines=5)
            if kubectl_rc != 0:
                on_log("  ⚠ kubectl is not installed or not configured")
                return False
            on_progress(60)
            if os.path.exists(os.path.join(path, "k8s")):
                deploy_rc, _ = self._run_cmd("kubectl apply -f k8s/", path, on_log, max_lines=20)
            else:
                on_log("  ⚠ No k8s/ manifests directory found")
                deploy_rc = 1
        else:
            on_log(f"  ⚠ Unknown deploy target: {target}")
            deploy_rc = 1

        on_progress(100)
        success = (deploy_rc == 0)
        on_log("✅ Deploy stage completed" if success else f"❌ Deployment failed (exit code {deploy_rc})")
        return success

    def _real_monitor_stage(self, path, on_log, on_progress) -> bool:
        on_log("📡 Collecting system metrics...")
        on_progress(20)

        try:
            import psutil
            cpu = psutil.cpu_percent(interval=1)
            mem = psutil.virtual_memory()
            disk = psutil.disk_usage('/')

            on_log(f"  💻 CPU Usage: {cpu:.1f}%")
            on_log(f"  🧠 Memory: {mem.used // 1024 // 1024} MB / {mem.total // 1024 // 1024} MB ({mem.percent:.1f}%)")
            on_log(f"  💾 Disk: {disk.used // 1024 // 1024 // 1024} GB / {disk.total // 1024 // 1024 // 1024} GB ({disk.percent:.1f}%)")
            on_progress(60)
        except ImportError:
            on_log("  ⚠ psutil not available for metrics — pip install psutil to enable")

        if self.config.docker_enabled:
            has_docker = subprocess.run("docker --version", shell=True,
                                         stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL).returncode == 0
            if has_docker:
                on_log("🐳 Checking container health...")
                self._run_cmd("docker ps --format 'table {{.Names}}\\t{{.Status}}'", path, on_log, max_lines=5)
            else:
                on_log("  ℹ Docker not available — skipping container health check")

        on_progress(90)
        on_log("🔔 Monitoring configured")
        on_log("🎉 Pipeline completed successfully!")
        on_progress(100)
        return True  # monitoring is observational; it reports but never blocks the pipeline

    def _generate_dockerfile(self, info: dict) -> str:
        """Generate a minimal Dockerfile based on project info"""
        lang = info.get("language", "")

        if "Python" in lang:
            return """FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt* ./
RUN pip install -r requirements.txt 2>/dev/null || echo "No requirements.txt"
COPY . .
EXPOSE 8000
CMD ["python", "main.py"]
"""
        elif "JavaScript" in lang or "TypeScript" in lang:
            return """FROM node:18-slim
WORKDIR /app
COPY package*.json ./
RUN npm ci --only=production
COPY . .
EXPOSE 3000
CMD ["node", "index.js"]
"""
        elif "Java" in lang:
            return """FROM openjdk:17-slim
WORKDIR /app
COPY target/*.jar app.jar
EXPOSE 8080
CMD ["java", "-jar", "app.jar"]
"""
        elif "Go" in lang:
            return """FROM golang:1.21-alpine AS builder
WORKDIR /app
COPY . .
RUN go build -o main .

FROM alpine:latest
COPY --from=builder /app/main .
EXPOSE 8080
CMD ["./main"]
"""
        else:
            return """FROM ubuntu:22.04
WORKDIR /app
COPY . .
CMD ["/bin/bash"]
"""
