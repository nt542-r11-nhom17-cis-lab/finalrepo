"""Enforce the approved, directly declared dependency inputs of finalrepo."""

import argparse
import hashlib
import json
from pathlib import Path
import re
import shlex
import shutil
import sys
import tempfile
from urllib.parse import urlsplit
from urllib.request import urlopen


POLICY_PATH = Path(".github/dependency-policy.json")
PINNED_IMAGE = re.compile(r"[^@\s]+@sha256:[0-9a-f]{64}")
PINNED_ACTION = re.compile(r"[^@\s]+@[0-9a-f]{40}")
DEPENDENCY_INPUT = re.compile(
    r"(?:^|[-_])(?:versions?|refs?|repositories|repository|images?|registr(?:y|ies)|urls?|sha256|checksum)(?:$|[-_])"
)
DOWNLOAD_COMMAND = re.compile(
    r"\b(?:curl|wget|(?:pip|pip3|npm|apt|apt-get|apk|dnf|brew|go|uv)\s+"
    r"(?:install|add|sync|ci|download)|git\s+clone|docker\s+pull)\b"
)
APPROVED_FETCH = re.compile(r"\bcheck-dependency-policy\.py\s+--fetch\s+([a-z][a-z0-9-]*)\b")


def load_policy(root):
    return json.loads((root / POLICY_PATH).read_text(encoding="utf-8"))


def require(condition, message):
    if not condition:
        raise ValueError(message)


def verify_image(reference, approved_images, location):
    require(
        isinstance(reference, str)
        and PINNED_IMAGE.fullmatch(reference)
        and reference in approved_images,
        f"{location}: unapproved image {reference}",
    )


def verify_dockerfile(root, policy):
    aliases = set()
    contents = (root / "Dockerfile").read_text(encoding="utf-8")
    contents = re.sub(r"\\\r?\n", " ", contents)
    for line in contents.splitlines():
        require(
            not re.match(r"\s*#\s*(?:syntax|escape)\s*=", line, re.I),
            "Dockerfile: custom frontends and escape directives require a policy review",
        )
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        instruction, *operands = line.strip().split(maxsplit=1)
        arguments = operands[0] if operands else ""
        match instruction.upper():
            case "FROM":
                fields = shlex.split(arguments, comments=False)
                require(
                    len(fields) == 1 or len(fields) == 3 and fields[1].lower() == "as",
                    f"Dockerfile: unsupported FROM {arguments}",
                )
                reference = fields[0]
                if reference.lower() not in aliases and reference != "scratch":
                    verify_image(reference, policy["docker_images"], "Dockerfile")
                if len(fields) == 3:
                    aliases.add(fields[2].lower())
            case "ADD" | "ONBUILD":
                raise ValueError(f"Dockerfile: {instruction} introduces an undeclared input")
            case "COPY":
                require(
                    "--from" not in arguments and "--mount" not in arguments,
                    "Dockerfile: external COPY inputs require a policy review",
                )
            case "RUN":
                require(
                    not DOWNLOAD_COMMAND.search(arguments)
                    and "http" not in arguments
                    and "--mount" not in arguments,
                    "Dockerfile: network acquisition requires a policy review",
                )
    require(bool(re.search(r"(?im)^[ \t]*FROM[ \t]", contents)), "Dockerfile: missing FROM")


def verify_action(reference, inputs, policy, location):
    require(
        isinstance(reference, str)
        and PINNED_ACTION.fullmatch(reference)
        and reference in policy["actions"],
        f"{location}: unapproved action {reference}",
    )
    pinned = policy["actions"][reference]
    actual = {
        key: value
        for key, value in inputs.items()
        if key in pinned or DEPENDENCY_INPUT.search(key)
    }
    require(actual == pinned, f"{location}: unapproved action input {actual}")


def verify_shell(body, policy, scope, location):
    acquisitions = [line for line in body.splitlines() if DOWNLOAD_COMMAND.search(line)]
    if acquisitions:
        approved_probe = policy["network_probes"].get(scope)
        fingerprint = hashlib.sha256(body.encode("utf-8")).hexdigest()
        require(fingerprint == approved_probe, f"{location}: unapproved direct download")
    for name in APPROVED_FETCH.findall(body):
        require(name in policy["downloads"], f"{location}: unapproved download tool {name}")


def verify_workflows(root, policy):
    import yaml

    paths = sorted(
        path for path in (root / ".github/workflows").iterdir()
        if path.suffix in {".yml", ".yaml"}
    )
    require(bool(paths), "No workflows found")
    for path in paths:
        workflow = yaml.safe_load(path.read_text(encoding="utf-8"))
        for job_name, job in workflow["jobs"].items():
            scope = f"{path.name}:{job_name}"
            if "uses" in job:
                verify_action(job["uses"], job.get("with", {}), policy, scope)
            else:
                label = job["runs-on"]
                require(label in policy["runner_labels"], f"{scope}: unapproved runner {label}")
            containers = list(job.get("services", {}).values())
            if "container" in job:
                containers.append(job["container"])
            for container in containers:
                image = container["image"] if isinstance(container, dict) else container
                verify_image(image, policy["docker_images"], scope)
            for number, step in enumerate(job.get("steps", []), start=1):
                location = f"{scope}:step {number}"
                if "uses" in step:
                    verify_action(step["uses"], step.get("with", {}), policy, location)
                if "run" in step:
                    verify_shell(step["run"], policy, scope, location)
    return len(paths)


def fetch_tool(policy, name, destination):
    require(name in policy["downloads"], f"Unapproved download tool {name}")
    entry = policy["downloads"][name]
    require(
        urlsplit(entry["url"]).scheme == "https"
        and re.fullmatch(r"[0-9a-f]{64}", entry["sha256"]),
        f"{name}: expected HTTPS and an approved SHA-256",
    )
    with tempfile.TemporaryDirectory(dir=destination.parent) as temporary:
        staged = Path(temporary) / "download"
        with urlopen(entry["url"], timeout=60) as source, staged.open("wb") as output:
            shutil.copyfileobj(source, output)
        with staged.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        require(digest == entry["sha256"], f"{name}: download SHA-256 mismatch")
        staged.replace(destination)
    print(f"Verified download {name} sha256:{digest}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path.cwd())
    parser.add_argument("--fetch", nargs=2, metavar=("TOOL", "OUTPUT"))
    args = parser.parse_args()
    try:
        policy = load_policy(args.root)
        if args.fetch:
            name, output = args.fetch
            fetch_tool(policy, name, Path(output))
        else:
            verify_dockerfile(args.root, policy)
            count = verify_workflows(args.root, policy)
            print(f"Verified Dockerfile and {count} workflows against the dependency policy")
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"Dependency policy: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
