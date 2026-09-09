import os
import json
from pathlib import Path

DESKTOP_DIR = Path("C:/Users/phani/Desktop")
BRAIN_ROOT = Path("C:/Users/phani/.gemini/antigravity/brain")

projects = {}

# 1. Scan Desktop Projects
if DESKTOP_DIR.exists():
    for item in DESKTOP_DIR.iterdir():
        if item.is_dir() and not item.name.startswith((".", "New folder", "office-files", "test", "workspace")):
            p_name = item.name
            p_path = str(item)
            p_tech = []
            p_desc = f"Project '{p_name}' developed by Phani."

            # Check package.json
            pkg_file = item / "package.json"
            if pkg_file.exists():
                try:
                    with open(pkg_file, "r", encoding="utf-8") as f:
                        pkg = json.load(f)
                        p_desc = pkg.get("description") or p_desc
                        deps = list(pkg.get("dependencies", {}).keys()) + list(pkg.get("devDependencies", {}).keys())
                        p_tech.extend(deps[:8])
                        if "react" in deps or "react-dom" in deps: p_tech.append("React")
                        if "electron" in deps: p_tech.append("Electron")
                        if "next" in deps: p_tech.append("Next.js")
                        if "vite" in deps: p_tech.append("Vite")
                        if "tailwindcss" in deps: p_tech.append("Tailwind CSS")
                except Exception:
                    pass

            # Check requirements.txt or pyproject.toml
            req_file = item / "requirements.txt"
            if req_file.exists():
                p_tech.append("Python")
                try:
                    with open(req_file, "r", encoding="utf-8") as f:
                        lines = [line.strip().split("==")[0].split(">=")[0] for line in f if line.strip() and not line.startswith("#")]
                        p_tech.extend(lines[:8])
                except Exception:
                    pass

            # Check README.md
            readme_file = item / "README.md"
            if readme_file.exists():
                try:
                    with open(readme_file, "r", encoding="utf-8", errors="ignore") as f:
                        content = f.read(500)
                        lines = [l.strip("# ").strip() for l in content.split("\n") if l.strip() and not l.startswith("```")]
                        if lines:
                            p_desc = " - ".join(lines[:2])
                except Exception:
                    pass

            # Identify languages present
            exts = set()
            for sub in item.iterdir():
                if sub.is_file():
                    exts.add(sub.suffix)

            if ".py" in exts and "Python" not in p_tech: p_tech.append("Python")
            if ".js" in exts and "JavaScript" not in p_tech: p_tech.append("JavaScript")
            if ".ts" in exts or ".tsx" in exts and "TypeScript" not in p_tech: p_tech.append("TypeScript")
            if ".html" in exts and "HTML5" not in p_tech: p_tech.append("HTML5")
            if ".css" in exts and "CSS3" not in p_tech: p_tech.append("CSS3")

            projects[p_name] = {
                "name": p_name,
                "path": p_path,
                "description": p_desc,
                "tech_stack": list(set(p_tech))
            }

# Print discovered projects
print(json.dumps(projects, indent=2))
