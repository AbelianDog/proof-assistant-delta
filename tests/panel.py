"""Exercise the local HTTP panel against a real Delta session."""
from pathlib import Path
import json
import subprocess
import sys
from urllib.error import HTTPError
from urllib.request import Request, urlopen

root = Path(__file__).resolve().parents[1]
source = root / "examples/proofs/goals.delta"
before = source.read_bytes()
proc = subprocess.Popen([sys.executable, "-B", root/"src/panel.py", source,
                         "--delta", Path(sys.argv[1]).resolve()], stdout=subprocess.PIPE,
                        cwd=root, text=True)
try:
    url = proc.stdout.readline().strip()
    assert url.startswith("http://127.0.0.1:")
    origin = url.rsplit("/", 2)[0]

    def check(item, site=origin):
        request = Request(url+"check", data=json.dumps(item).encode(),
                          headers={"Content-Type": "application/json", "Origin": site})
        with urlopen(request, timeout=15) as response:
            return json.load(response)

    with urlopen(url, timeout=5) as page:
        html = page.read().decode()
        assert "NONCE" not in html and 'src="panel.js"' in html
        assert 'src="design.js"' in html
    assert 'src="manual.js"' in html and 'data-action="back"' in html
    with urlopen(url+"manual.js", timeout=5) as script:
        assert b"class DeltaManual" in script.read()
    with urlopen(url+"design.js", timeout=5) as script:
        assert b"delta-panel/1" in script.read()
        assert html.index('src="katex.min.js"') < html.index('src="words.js"') < html.index('src="panel.js"')
    with urlopen(url+"katex.min.js", timeout=5) as script:
        assert b"renderToString" in script.read()
    with urlopen(url+"words.js", timeout=5) as script:
        assert b"function deltaWords" in script.read()
    with urlopen(url+"panel.js", timeout=5) as script:
        assert b"acquireVsCodeApi" in script.read()
    try:
        check({}, "https://example.invalid")
        raise AssertionError("accepted cross-origin request")
    except HTTPError as error:
        assert error.code == 403
    loaded = check({"loadOnly":True})
    assert "state" not in loaded and loaded["text"] == source.read_text(encoding="utf8")
    assert 'data-action="toggle"' not in html
    initial = check({})
    assert not initial["state"]["diagnostics"]
    imported = check({"text":'import "../../theories/classical/pa/logic.delta";'})["state"]["imports"]
    assert any(i["file"].endswith("pa/logic.delta") and "Refl" in i["text"] for i in imported)
    assert not check({"text":'import "../../README.md";'})["state"]["imports"]
    sequence = (root/"examples/proofs/steps.delta").read_text(encoding="utf-8")
    packet = json.dumps(dict(text=sequence.replace("MP 2 3;", "Unknown;"), stream=True))
    req = Request(url+"check", data=packet.encode(),
                  headers={"Content-Type":"application/json","Origin":origin})
    with urlopen(req, timeout=15) as response:
        frames = [json.loads(line)["state"] for line in response]
    assert len(frames) >= 2 and frames[0]["checking"] == 18, frames
    assert frames[-1]["diagnostics"][0]["severity"] == 1 and "checking" not in frames[-1]
    result = check({"text":sequence})["state"]
    assert not result["diagnostics"], result
    row = sequence.splitlines().index("proof SelfLaw in PC: A -> A :=")
    proof = result["proofs"][str(row)]
    assert proof["end"] == row+4
    assert [s.split()[0] for s in proof["steps"]] == ["1","2","3.1","3","4"], proof
    assert proof["steps"][-1] == "4  A -> A", proof
    partial = check({"text":sequence.replace("MP 2 3;", "MP 2 ?;")})["state"]
    assert partial["diagnostics"][0]["severity"] == 2
    assert partial["proofs"][str(row)]["steps"] == proof["steps"][:-1]
    assert proof["rows"] == list(range(row+1,row+5))
    live = sequence[:sequence.index("proof SelfLaw")]+sequence[sequence.index("proof SelfLaw"):].replace(";","")
    prefix = live.split("    A -> A by MP")[0]
    draft = check({"text":prefix})["state"]
    assert draft["diagnostics"][0]["severity"] == 2, draft
    broken = check({"text":live.replace("MP 2 3","Unknown")})["state"]
    assert broken["diagnostics"][0]["severity"] == 1, broken
    assert broken["proofs"][str(row)]["steps"] == proof["steps"][:-1], broken
    restored = check({"text":live})["state"]
    assert restored["proofs"][str(row)]["reused"] == 3, restored
    deeper = live.replace("\n    A -> (A -> A) by", "\n        A -> (A -> A) by")
    assert check({"text":deeper})["state"]["diagnostics"][0]["severity"] == 1
    assert not check({"text":live})["state"]["diagnostics"]
    assert check({"text":live.rstrip()+" extra"})["state"]["diagnostics"][0]["severity"] == 1
    changed = check({"text":live.replace("by PC1","by Unknown",1)})["state"]
    assert str(row) not in changed["proofs"], changed
    text = initial["text"]
    draft = check({"text": text.replace("MP Link Given", "MP Link ?")})["state"]
    assert draft["diagnostics"][0]["severity"] == 2
    assert any("Goal 1 |- P" in view for view in draft["lines"].values())
    bad = check({"text": text.replace("MP Link Given", "MP Link Link")})["state"]
    assert bad["diagnostics"][0]["severity"] == 1
    assert not check({"text": text})["state"]["diagnostics"]
    assert source.read_bytes() == before
    print("Browser panel HTTP integration passed")
finally:
    proc.terminate()
    proc.wait(timeout=5)
