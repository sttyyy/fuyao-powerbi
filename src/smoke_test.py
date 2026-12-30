"""Windows offline smoke test. No Desktop, network requests or saved credentials."""
import base64
import csv
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from zipfile import ZipFile

root = Path(__file__).resolve().parents[1]
with TemporaryDirectory() as tmp, patch.dict(os.environ, LOCALAPPDATA=tmp, USERPROFILE=tmp,
                                             DEEPSEEK_API_KEY="", BOCHA_API_KEY=""):
    import assistant
    import exporter

    with (root / "data/Fact.csv").open(encoding="utf-8-sig") as f:
        facts = list(csv.DictReader(f))
    assert len(facts) == 4236
    assert len({(r["CompanyKey"], r["PeriodKey"], r["AccountKey"]) for r in facts}) == len(facts)
    with ZipFile(assistant.create_report()) as report:
        assert report.testzip() is None
        assert len([k for k in report.namelist() if k.endswith("/page.json")]) == 24
    print("24 pages, 4236 unique facts")
    rows = json.loads((root / "src/test_rows.json").read_text("utf8"))
    png = base64.b64encode(next((root / "examples").glob("*.png")).read_bytes()).decode()
    assert exporter.prompt().strip()
    with patch.object(Path, "home", return_value=Path(tmp)):
        for ext in ("audit", "xlsx", "docx", "pptx", "html", "pdf", "png"):
            result = exporter.generate(dict(rows=rows, export=ext, png="data:image/png;base64," + png))
            assert result["table"]
            if ext != "audit":
                file = Path(result["path"])
                assert file.stat().st_size > 0
                if ext in ("xlsx", "docx", "pptx"):
                    with ZipFile(file) as archive:
                        assert archive.testzip() is None
            print(ext, "OK")
