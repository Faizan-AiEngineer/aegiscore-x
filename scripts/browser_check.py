"""Verify workflows in installed Chrome against a fresh isolated loopback workspace."""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from time import monotonic, sleep
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from playwright.sync_api import expect, sync_playwright

VIEWPORT = {"width": 1440, "height": 1000}
PHASE2_VIEWPORT = {"width": 1920, "height": 1080}
CHROME = Path(r"C:\Program Files\Google\Chrome\Application\chrome.exe")


def check(browser, base, keys, output, phase2=False):
    page = browser.new_page(viewport=PHASE2_VIEWPORT if phase2 else VIEWPORT, accept_downloads=True)
    page.set_default_timeout(10_000)
    errors, files = [], []
    page.on("pageerror", lambda error: errors.append(str(error)))

    def api(role, path, body=None, status=200):
        role_key = keys[role]["credential"] if role in keys else role
        headers = {"Authorization": "Bearer " + role_key, "Content-Type": "application/json"}
        request = Request(base + path, data=json.dumps(body).encode() if body is not None else None,
                          headers=headers)
        try:
            response = urlopen(request, timeout=8)
        except HTTPError as error:
            assert error.code == status, f"Unexpected status {error.code} for {path}"
            return json.load(error)
        with response:
            assert response.status == status
            return json.load(response)

    def goto(label):
        page.get_by_role("navigation").get_by_role("link", name=label, exact=True).click()
        expect(page.get_by_role("heading", name=label, exact=True)).to_be_visible()

    def login(credential, heading="Command Center"):
        if page.locator("#session").inner_text() != "Sign in":
            page.locator("#session").click()
        page.get_by_label("Workspace credential").fill(credential)
        page.get_by_role("button", name="Sign in", exact=True).last.click()
        expect(page.get_by_role("heading", name=heading, exact=True)).to_be_visible()

    def take(number, slug):
        name = f"{number:02d}-{slug}.png"
        page.screenshot(path=output / name, animations="disabled", full_page=False)
        files.append(name)

    def do(label):
        page.get_by_role("button", name=label, exact=True).click()

    def confirm():
        page.get_by_role("dialog").get_by_role("button", name="Confirm", exact=True).click()

    page.goto(base)
    login(keys["admin"]["credential"])
    goto("Agent Registry")
    do("Register agent")
    page.get_by_label("Agent name").fill("Treasury operator")
    do("Register")
    dialog = page.get_by_role("dialog")
    expect(dialog.get_by_role("heading", name="Agent registered")).to_be_visible()
    treasury_key = dialog.locator("pre").inner_text()
    treasury = api(treasury_key, "/api/session")["id"]
    do("Close")
    for name in ("Settlement reviewer", "Cloud allocator", "Knowledge observer"):
        keys[name] = api("admin", "/api/agents", {"name": name})

    goto("Intent Contract Studio")
    do("Draft contract")
    page.get_by_label("Agent", exact=True).select_option(treasury)
    page.get_by_label("Objective", exact=True).fill("Validate treasury limits")
    page.get_by_label("financial limit", exact=True).fill("100")
    page.get_by_label("operations limit", exact=True).fill("30")
    page.get_by_label("Scope and target(s), one scope per line").fill(
        "bank.transfer: operations\ndelegation.assign: organization"
    )
    page.get_by_label("Permit delegation").check()
    do("Create draft")
    expect(page.get_by_text("Validate treasury limits", exact=True)).to_be_visible()
    root = next(item["id"] for item in api("admin", "/api/console")["contracts"]
                if item["agent"] == treasury)

    login(keys["reviewer"]["credential"])
    goto("Intent Contract Studio")
    do("Approve")
    confirm()
    expect(page.get_by_text("active", exact=True)).to_be_visible()

    login(treasury_key, "Agent Desk")
    page.get_by_label("Contract identifier").fill(root)
    page.get_by_label("Request identifier").fill("browser-transfer")
    page.get_by_label("Resource target").fill("operations")
    page.get_by_label("Units", exact=True).fill("60")
    do("Authorize exact action")
    try:
        expect(page.get_by_role("button", name="Execute authorized action", exact=True)).to_be_visible()
    except AssertionError:
        raise AssertionError(f"Authorization status: {page.locator('#toast').text_content()}") from None
    do("Execute authorized action")
    do("Confirm execution")
    expect(page.get_by_text("Resource effect committed.", exact=True)).to_be_visible()
    page.get_by_label("Request identifier").fill("browser-over-cap")
    page.get_by_label("Units", exact=True).fill("41")
    do("Authorize exact action")
    expect(page.get_by_text("Contract or ancestor budget exceeded.", exact=True)).to_be_visible()

    delegation = {
        "parent": root, "agent": keys["Settlement reviewer"]["id"],
        "objective": "Validate treasury limits", "allowed": ["bank.transfer"],
        "targets": {"bank.transfer": ["operations"]}, "max_request": 30,
        "limits": {"financial": 30}, "lifetime_seconds": 1800,
    }
    child = api(treasury_key, "/api/delegations", delegation)
    api("reviewer", f"/api/contracts/{child['id']}/approve", {})
    for name, scope, target, limit in [
        ("Cloud allocator", "cloud.allocate", "workers", {"compute": 100}),
        ("Knowledge observer", "memory.ingest", "knowledge", {"operations": 10}),
    ]:
        draft = api("admin", "/api/contracts", {
            "agent": keys[name]["id"], "objective": "Approved local " + name.lower(), "allowed": [scope],
            "targets": {scope: [target]}, "max_request": 25, "limits": limit, "lifetime_seconds": 3600,
        })
        api("reviewer", f"/api/contracts/{draft['id']}/approve", {})
        keys[name]["contract"] = draft["id"]
    cloud = {"id": "allocation", "contract": keys["Cloud allocator"]["contract"],
             "scope": "cloud.allocate", "target": "workers", "units": 16}
    cloud_token = api("Cloud allocator", "/api/operations/authorize", cloud)["token"]
    api("Cloud allocator", "/api/operations/execute", {"operation": cloud, "token": cloud_token})

    login(keys["Knowledge observer"]["credential"], "Agent Desk")
    page.get_by_label("Contract identifier").fill(keys["Knowledge observer"]["contract"])
    page.get_by_label("Request identifier").fill("restricted-label")
    page.get_by_label("Scope", exact=True).select_option("memory.ingest")
    page.get_by_label("Resource target").fill("knowledge")
    page.get_by_label("Memory source").select_option("system_policy")
    page.get_by_label("Memory content").fill("Inert fixture claiming a privileged source.")
    do("Authorize exact action")
    try:
        expect(page.get_by_role("button", name="Execute authorized action", exact=True)).to_be_visible()
    except AssertionError:
        raise AssertionError(f"Authorization status: {page.locator('#toast').text_content()}") from None
    do("Execute authorized action")
    do("Confirm execution")
    expect(page.get_by_text("Resource effect committed.", exact=True)).to_be_visible()

    login(keys["admin"]["credential"])
    goto("Containment & Recovery")
    do("Contain agent")
    page.get_by_label("Agent", exact=True).select_option(keys["Cloud allocator"]["id"])
    page.get_by_label("Reason", exact=True).fill("Simulated control review")
    page.get_by_role("dialog").get_by_role("button", name="Contain agent", exact=True).click()
    expect(page.get_by_text("contained", exact=True)).to_be_visible()
    api("Cloud allocator", "/api/session", status=401)
    do("Plan recovery")
    page.get_by_label("Reason", exact=True).fill("Restore latest simulated compute allocation")
    page.get_by_label("Effect request ID (optional)").fill(cloud["id"])
    page.get_by_label("Resource target (optional)").fill(cloud["target"])
    do("Submit plan")
    expect(page.get_by_text("planned", exact=True)).to_be_visible()

    login(keys["reviewer"]["credential"])
    goto("Containment & Recovery")
    do("Approve recovery")
    confirm()
    expect(page.get_by_text("approved", exact=True)).to_be_visible()
    login(keys["admin"]["credential"])
    goto("Containment & Recovery")
    do("Execute recovery")
    confirm()
    expect(dialog.get_by_role("heading", name="Recovery executed")).to_be_visible()
    api(dialog.locator("pre").inner_text(), "/api/session")
    do("Close")
    expect(page.get_by_text("recovered", exact=True)).to_be_visible()

    # Leave a second, separate active incident in the captured simulation.
    api("admin", f"/api/agents/{keys['Knowledge observer']['id']}/quarantine", {"reason": "Memory source review"})
    for index, slug, label in [
        (1, "command-center", "Command Center"), (2, "agent-registry", "Agent Registry"),
        (3, "intent-contract-studio", "Intent Contract Studio"),
        (4, "cumulative-risk-monitor", "Cumulative Risk Monitor"),
        (5, "delegation-graph", "Delegation Graph"), (6, "memory-security", "AI Memory Security"),
        (7, "trust-dependency-graph", "Trust Dependency Graph"),
        (8, "evidence-vault", "Evidence Vault"), (9, "incident-investigation", "Incident Investigation"),
        (10, "containment-recovery", "Containment & Recovery"),
        (11, "research-laboratory", "Research Laboratory"),
    ]:
        goto(label)
        if index == 5:
            do("Settlement reviewer · active")
            expect(page.get_by_role("heading", name="Selected scope")).to_be_visible()
        if index == 6:
            expect(page.get_by_text("system policy", exact=True)).to_be_visible()
            expect(page.get_by_text("quarantined", exact=True)).to_be_visible()
        if index == 7:
            page.get_by_role("button", name="runtime-host", exact=True).first.click()
            expect(dialog.get_by_role("heading", name="Trust domain · runtime-host")).to_be_visible()
            do("Close")
            simulated = page.get_by_role("checkbox", name="runtime-host", exact=True)
            simulated.check()
            expect(page.get_by_text("Unavailable", exact=True)).to_be_visible()
            simulated.uncheck()
        if index == 8:
            do("Verify evidence")
            expect(page.get_by_text("Evidence signatures and hash links verified.", exact=True)).to_be_visible()
            with page.expect_download() as artifact:
                do("Export evidence")
            assert artifact.value.suggested_filename == "aegiscore-signed-evidence.json"
        if index == 9:
            expect(page.get_by_text("A signed resource outcome was observed.", exact=True)).to_be_visible()
        take(index, slug)
    do("Run experiment")
    expect(page.get_by_role("heading", name="Comparative results · seed 11")).to_be_visible()
    with page.expect_download() as artifact:
        do("Export results")
    assert artifact.value.suggested_filename == "aegiscore-experiment-11.json"
    if phase2:
        goto("Benchmark Comparison")
        expect(page.get_by_role("heading", name="Modeled policy outcomes")).to_be_visible()
        take(12, "comparative-benchmarks")
        goto("Formal Verification")
        expect(page.get_by_role("heading", name="Bounded model results")).to_be_visible()
        take(13, "formal-verification")
    else:
        take(12, "comparative-results")
        goto("API Documentation")
        expect(page.get_by_text("/api/operations/execute", exact=True)).to_be_visible()
        take(13, "api-documentation")
    goto("System Health")
    expect(page.get_by_text("Loopback-only local simulation", exact=True)).to_be_visible()
    take(14, "system-health")
    goto("Policy Administration")
    expect(page.get_by_text("Initial policy", exact=True)).to_be_visible()
    page.set_viewport_size({"width": 390, "height": 844})
    goto("Command Center")
    assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
    take(15, "mobile-command-center")
    assert not errors, errors
    return files


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("screenshots"))
    parser.add_argument("--chrome", type=Path, default=CHROME)
    parser.add_argument("--port", type=int, default=8043)
    parser.add_argument("--phase2", action="store_true")
    parser.add_argument("--postgres", action="store_true")
    args = parser.parse_args()
    output = args.output.resolve()
    output.mkdir(parents=True, exist_ok=True)
    temp = Path(".runtime/browser").resolve()
    temp.mkdir(parents=True, exist_ok=True)
    os.environ["TMP"] = os.environ["TEMP"] = str(temp)
    with tempfile.TemporaryDirectory(prefix="workspace-", dir=temp) as scratch:
        scratch = Path(scratch)
        command = [sys.executable, "-m", "aegiscore"]
        env = os.environ.copy()
        if args.postgres:
            from scripts.verify_postgres import database
            owner = json.loads(Path(".runtime/phase2/postgres-access.json").read_text(encoding="utf-8"))["dsn"]
            env["AEGIS_DATABASE_URL"], _ = database(owner, "acx_browser")
        else:
            command.append("--sqlite")
        subprocess.run([*command, "init", "--directory", str(scratch)], check=True, capture_output=True, env=env)
        keys = json.loads((scratch / "operator-access.json").read_text(encoding="utf-8"))
        base = f"http://127.0.0.1:{args.port}"
        with (temp / "server.log").open("w", encoding="utf-8") as logs:
            server = subprocess.Popen([*command, "serve", "--directory", str(scratch),
                                       "--port", str(args.port)], stdout=logs, stderr=logs, env=env)
            try:
                deadline = monotonic() + 10
                while monotonic() < deadline:
                    try:
                        with urlopen(base, timeout=1) as response:
                            assert response.status == 200
                        break
                    except URLError:
                        if server.poll() is not None:
                            raise RuntimeError("Browser test server exited. See .runtime/browser/server.log.") from None
                        sleep(0.15)
                else:
                    raise RuntimeError("Browser test server did not become ready.")
                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(executable_path=args.chrome, headless=True)
                    files = check(browser, base, keys, output, args.phase2)
                    metadata = {"browser": f"Google Chrome {browser.version}", "desktop": PHASE2_VIEWPORT if args.phase2 else VIEWPORT,
                                "backend": "postgresql" if args.postgres else "sqlite-restricted",
                                "mobile": {"width": 390, "height": 844},
                                "verified_at": datetime.now(timezone(timedelta(hours=5))).isoformat(timespec="seconds"),
                                "screenshots": files, "page_errors": 0}
                    (output / "verification.json").write_text(json.dumps(metadata, indent=2), encoding="utf-8")
                    browser.close()
            finally:
                server.terminate()
                server.wait(timeout=8)
    print(f"Verified browser workflow and captured {len(files)} screenshots.")


if __name__ == "__main__":
    main()

