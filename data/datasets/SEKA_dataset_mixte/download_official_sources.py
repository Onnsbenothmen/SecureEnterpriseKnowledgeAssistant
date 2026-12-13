from pathlib import Path
from urllib.request import Request, urlopen
import json

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "sources_officielles"

SOURCES = [
 {"filename":"hr/world_bank_social_disclosures_staff_policies_2023.pdf","department":"HR","title":"World Bank Group - GRI Index 2023, Social Disclosures (staff policies)","url":"https://documents1.worldbank.org/curated/en/099615002082414748/pdf/IDU13d57f7f015e6b141071a7a9153354f5df9ca.pdf","publisher":"World Bank Group","language":"English","note":"Public report describing the Staff Manual and HR policy framework; not the full staff manual."},
 {"filename":"it/nist_csf_2_0_french.pdf","department":"IT","title":"NIST Cybersecurity Framework 2.0 - French translation","url":"https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=959072","publisher":"NIST","language":"French"},
 {"filename":"general/engie_code_conduite_ethique_fr.pdf","department":"General","title":"ENGIE - Code de conduite éthique","url":"https://www.engie.com/sites/default/files/assets/documents/2024-01/ENGIE_Code%20de%20conduite%20%C3%A9thique_FR.pdf","publisher":"ENGIE","language":"French"}
]

def main():
    for item in SOURCES:
        dest = OUT / item["filename"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        try:
            req = Request(item["url"], headers={"User-Agent":"SEKA-Academic-Project/1.0"})
            with urlopen(req, timeout=60) as response:
                data = response.read()
            if not data.startswith(b"%PDF"):
                raise ValueError("The URL did not return a PDF. Download it manually from the official source page.")
            dest.write_bytes(data)
            item["downloaded"] = True
            item["local_path"] = dest.relative_to(ROOT).as_posix()
            print("[OK]", item["title"])
        except Exception as exc:
            item["downloaded"] = False
            item["error"] = str(exc)
            print("[MANUAL/ERROR]", item["title"], "-", exc)
        item["source_type"] = "official_public"
        item["allowed_roles_demo"] = ["Admin", item["department"]]
        item["version"] = 1
    OUT.mkdir(exist_ok=True)
    (OUT/"metadata_official.json").write_text(json.dumps(SOURCES,ensure_ascii=False,indent=2),encoding="utf-8")
    print("Metadata saved. Review successes and errors in sources_officielles/metadata_official.json")

if __name__ == "__main__":
    main()
