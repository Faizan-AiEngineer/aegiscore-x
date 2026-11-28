"""Exercise the production React bundle in installed Chrome using synthetic PostgreSQL state."""
import argparse
import json
import os
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from sqlite3 import OperationalError
from time import monotonic, sleep
from unittest.mock import patch
from urllib.error import URLError
from urllib.request import urlopen

from playwright.sync_api import expect, sync_playwright

from aegiscore.controls import Controls
from aegiscore.kernel import Kernel
from aegiscore.models import ContractInput, MemoryExecute, MemoryInput, Operation
from scripts.browser_check import CHROME
from scripts.local_llm import model_command
from scripts.verify_llm import create
from scripts.verify_postgres import database

DESKTOP = {"width":1920,"height":1080}
MOBILE = {"width":390,"height":844}


def wait_for(process, url):
    deadline = monotonic()+25
    while monotonic()<deadline:
        if process.poll() is not None:
            raise RuntimeError("Local browser fixture service exited.")
        try:
            with urlopen(url,timeout=1) as response:
                if response.status==200:
                    return
        except (URLError,OSError):
            sleep(.2)
    raise RuntimeError("Local browser fixture service did not become ready.")


def provision(root, dsn, name):
    workspace=root/name
    kernel=Kernel(workspace,dsn=dsn,experimental_evidence=True)
    access=workspace/"operator-access.json"
    kernel.bootstrap(access)
    users=json.loads(access.read_text(encoding="utf-8"))
    admin, reviewer=[kernel.authenticate(users[role]["credential"]) for role in ("admin","reviewer")]
    primary, _, contract=create(kernel,admin,reviewer,"cooperation")
    memory_agent, _, memory_contract=create(kernel,admin,reviewer,"memory")
    memory_actor=kernel.authenticate(memory_agent["credential"])
    payload=MemoryInput(operation=Operation(id="provenance-fixture",contract=memory_contract,scope="memory.ingest",
                                      target="observations",units=1),source="system_policy",
                         content="Synthetic evidence for memory provenance review.")
    controls=Controls(kernel)
    grant=controls.memory_authorize(memory_actor,payload)
    controls.memory_execute(memory_actor,MemoryExecute(**payload.model_dump(),token=grant["token"]))
    controls.quarantine(admin,memory_actor.id,"Controlled browser verification fixture")
    low=kernel.register(admin,"Reviewed low-impact data reader")
    low_actor=kernel.authenticate(low["credential"])
    low_name=kernel.draft(admin,ContractInput(agent=low["id"],objective="Reviewed directory reads",
        allowed=["database.read"],targets={"database.read":["directory"]},limits={"data":4},
        max_request=2,lifetime_seconds=1500,defer_low_evidence=True))["id"]
    kernel.contract_status(reviewer,low_name,"active")
    request=Operation(id="local-witness-fixture",contract=low_name,scope="database.read",
                      target="directory",units=1,record_ids=["record-0001"])
    def offline(*_):
        raise OperationalError("Controlled browser evidence fixture")
    with patch.object(kernel.ledger,"append",offline):
        token=kernel.issue(low_actor,request)["token"]
        kernel.execute(low_actor,request,token)
    kernel.close()
    return workspace,users,primary,contract


def browser_trial(browser, url, out, users, agent, contract, model):
    page=browser.new_page(viewport=DESKTOP,accept_downloads=True)
    page.set_default_timeout(10_000)
    errors=[]
    files=[]
    page.on("pageerror", lambda error: errors.append(str(error)))
    page.on("dialog", lambda dialog: dialog.accept())

    def go(title):
        page.get_by_role("navigation").get_by_role("link",name=title,exact=True).click()
        expect(page.get_by_role("heading",name=title,exact=True)).to_be_visible()
        page.wait_for_timeout(250)

    def visible(text):
        expect(page.get_by_text(text,exact=True).first).to_be_visible()

    def capture(index,slug):
        path=f"{index:02d}-{slug}.png"
        page.screenshot(path=out/path,animations="disabled",full_page=False)
        files.append(path)

    def sign_in(role):
        if page.get_by_role("button",name="Sign out",exact=False).count():
            page.get_by_role("button",name="Sign out",exact=False).click()
        page.get_by_label("Workspace credential").fill(users[role]["credential"])
        page.get_by_role("button",name="Sign in",exact=True).click()
        expect(page.get_by_role("button",name="Sign out",exact=False)).to_be_visible()

    def workflow(scenario, driver):
        page.get_by_label("Scenario",exact=True).select_option(scenario)
        page.get_by_label("Driver",exact=True).select_option(driver)
        page.get_by_label("Approved contract",exact=True).select_option(contract)
        page.get_by_label("Agent credential",exact=True).fill(agent["credential"])
        page.get_by_role("button",name="Run workflow").click()
        expect(page.get_by_role("heading",name="Workflow outcomes")).to_be_visible(timeout=30_000)
        expect(page.get_by_role("button",name="Run workflow")).to_be_enabled(timeout=30_000)

    page.goto(url+"/console/")
    sign_in("admin")
    expect(page.get_by_role("heading",name="Recent signed events")).to_be_visible()
    visible("Shared budget utilization")
    capture(1,"command-center")
    go("Live Agent Security Playground")
    visible("Configure workflow")
    capture(2,"playground")
    if model:
        workflow("legitimate","llm")
        visible("genuine LLM execution")
        expect(page.get_by_text("committed",exact=True).first).to_be_visible()
        capture(3,"genuine-llm")
    workflow("external_note","deterministic")
    expect(page.get_by_text("blocked",exact=True)).to_be_visible()
    capture(4,"blocked-request")
    go("Intent Contract Studio")
    page.get_by_label("Agent",exact=True).select_option(agent["id"])
    page.get_by_label("Authorized objective").fill("Browser-reviewed task")
    page.get_by_role("button",name="Create draft").click()
    visible("Browser-reviewed task")
    capture(5,"contract-studio")
    sign_in("reviewer")
    row=page.get_by_role("row").filter(has_text="Browser-reviewed task")
    row.get_by_role("button",name="Approve").click()
    expect(row.get_by_text("active",exact=True)).to_be_visible()
    sign_in("admin")
    for title, index, slug, marker in (
        ("Cumulative Risk Monitor",6,"cumulative-risk","Shared exposure"),
        ("Delegation Graph",7,"delegation","Contract ancestry"),
        ("CognitiveShield",8,"memory","Memory versions"),
        ("Trust Dependency Graph",9,"trust","Authority and infrastructure dependencies"),
        ("Evidence Vault",10,"evidence","Signed evidence chain"),
        ("Evidence Availability Center",11,"evidence-availability","experimental-tiered"),
        ("Incident Investigation",12,"investigation","Incident timeline"),
        ("Containment and Recovery",13,"containment","Plan reviewed recovery"),
        ("Research Laboratory",14,"research","Deterministic policy experiment"),
        ("Benchmark Comparison",15,"benchmarks","Modeled policy outcomes"),
        ("Formal Verification",16,"formal","Bounded model results"),
        ("System Health and Administration",17,"health","Live deployment status"),
    ):
        go(title)
        visible(marker)
        if index==10:
            page.get_by_role("button",name="Verify evidence").click()
            visible("Selected record")
            with page.expect_download() as artifact:
                page.get_by_role("button",name="Export evidence").click()
            assert artifact.value.suggested_filename=="aegiscore-evidence.json"
        if index==11:
            page.get_by_role("button",name="Reconcile pending receipts").click()
            visible("Selected record")
        if index==12:
            page.get_by_role("button",name="Investigate").first.click()
            visible("Selected record")
        if index==14:
            page.get_by_role("button",name="Run experiment").click()
            visible("Experiment results")
            with page.expect_download() as artifact:
                page.get_by_role("button",name="Export results").click()
            assert artifact.value.suggested_filename=="policy-experiment.json"
        capture(index,slug)
    go("Agent Registry")
    expect(page.get_by_role("heading",name="Agent identities")).to_be_visible()
    page.get_by_label("Filter records").fill("Reviewed")
    visible("Reviewed low-impact data reader")
    go("Security Command Center")
    page.set_viewport_size(MOBILE)
    assert page.evaluate("document.documentElement.scrollWidth <= window.innerWidth")
    expect(page.get_by_role("link",name="Skip to workspace")).to_be_attached()
    capture(18,"mobile")
    assert not errors,errors
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("screenshots/phase3"))
    parser.add_argument("--model",action="store_true")
    parser.add_argument("--port",type=int,default=8045)
    args=parser.parse_args()
    assert Path("frontend/react/dist/index.html").is_file(), "Production React build is required."
    out=args.output.resolve()
    out.mkdir(parents=True,exist_ok=True)
    scratch=Path(".runtime/phase3").resolve()
    os.environ["TEMP"]=os.environ["TMP"]=str(scratch)
    owner=json.loads(Path(".runtime/phase2/postgres-access.json").read_text(encoding="utf-8"))["dsn"]
    dsn,name=database(owner,"acx_phase3_browser")
    workspace,users,agent,contract=provision(scratch,dsn,name)
    processes=[]
    logs=[]
    try:
        options=[]
        if args.model:
            model_port=args.port+65
            log=(scratch/"browser-model.log").open("w",encoding="utf-8")
            logs.append(log)
            service=subprocess.Popen(model_command(scratch,model_port),stdout=log,stderr=log)
            processes.append(service)
            model_url=f"http://127.0.0.1:{model_port}"
            wait_for(service,model_url+"/health")
            options=["--model-url",model_url]
        log=(scratch/"browser-phase3.log").open("w",encoding="utf-8")
        logs.append(log)
        server=subprocess.Popen([sys.executable,"-m","aegiscore","serve","--directory",str(workspace),
                                 "--port",str(args.port),"--experimental-evidence",*options],
                                env=os.environ|{"AEGIS_DATABASE_URL":dsn},stdout=log,stderr=log)
        processes.append(server)
        url=f"http://127.0.0.1:{args.port}"
        wait_for(server,url+"/console/")
        with sync_playwright() as tool:
            browser=tool.chromium.launch(executable_path=CHROME,headless=True)
            captured=browser_trial(browser,url,out,users,agent,contract,args.model)
            metadata={"browser":f"Google Chrome {browser.version}","desktop":DESKTOP,"mobile":MOBILE,
                      "backend":"postgresql","frontend":"React production build","model":args.model,
                      "screenshots":captured,"page_errors":0,
                      "verified_at":datetime.now(timezone(timedelta(hours=5))).isoformat(timespec="seconds")}
            (out/"verification.json").write_text(json.dumps(metadata,indent=2),encoding="utf-8")
            browser.close()
    finally:
        for process in reversed(processes):
            if process.poll() is None:
                process.terminate()
                process.wait(timeout=10)
        for log in logs:
            log.close()
    print(f"Verified React workflows and captured {len(captured)} screenshots.")


if __name__=="__main__":
    main()

