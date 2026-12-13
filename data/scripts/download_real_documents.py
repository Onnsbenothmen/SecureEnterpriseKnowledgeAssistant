from pathlib import Path
from urllib.request import Request, urlopen
import json
import time

# data/scripts/download_real_documents.py -> data/
DATA = Path(__file__).resolve().parents[1]
PROJECT_ROOT = DATA.parent

SOURCES = [
    {
        "filename": "hr/world_bank_hr_policy_and_staff_disclosures.pdf",
        "department": "HR",
        "title": "World Bank Group - Human Resources Policy and Staff Disclosures",
        "url": "https://documents1.worldbank.org/curated/en/099615002082414748/pdf/IDU13d57f7f015e6b141071a7a9153354f5df9ca.pdf",
        "format": "pdf",
        "access": "public",
    },
    {
        "filename": "it/nist_cybersecurity_framework_2_0.pdf",
        "department": "IT",
        "title": "NIST Cybersecurity Framework 2.0",
        "url": "https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=957258",
        "format": "pdf",
        "access": "public",
    },
    {
        "filename": "it/nist_quick_start_cybersecurity_framework.pdf",
        "department": "IT",
        "title": "NIST Getting Started with the Cybersecurity Framework - SP 1271",
        "url": "https://tsapps.nist.gov/publication/get_pdf.cfm?pub_id=932713",
        "format": "pdf",
        "access": "public",
    },
    {
        "filename": "finance/eu_commission_economic_financial_affairs_annual_report_2025.pdf",
        "department": "Finance",
        "title": "European Commission - DG Economic and Financial Affairs Annual Activity Report 2025",
        "url": "https://commission.europa.eu/document/download/3b3bcb92-e518-489b-8895-33065fc85f7d_en?filename=ecfin_aar_2025_en.pdf",
        "format": "pdf",
        "access": "public",
    },
    {
        "filename": "general/engie_code_de_conduite_ethique_fr.pdf",
        "department": "General",
        "title": "ENGIE - Code de conduite éthique (French)",
        "url": "https://www.engie.com/app/uploads/2026/03/ENGIE_Code-de-conduite-ethique_FR.pdf",
        "format": "pdf",
        "access": "public",
    },
]

def download(item):
    destination = DATA / item["filename"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    request = Request(
        item["url"],
        headers={"User-Agent": "SecureEnterpriseKnowledgeAssistantStudentProject/1.0"}
    )
    try:
        with urlopen(request, timeout=60) as response:
            content = response.read()
            content_type = response.headers.get("Content-Type", "")
        if len(content) < 1000:
            raise ValueError("Downloaded file is unexpectedly small.")
        if item["format"] == "pdf" and not content.startswith(b"%PDF"):
            raise ValueError(f"Response is not a PDF (Content-Type: {content_type}).")
        destination.write_bytes(content)
        print(f"[OK] {item['title']} ({len(content):,} bytes)")
        return True
    except Exception as exc:
        print(f"[ERROR] {item['title']}: {exc}")
        return False

def main():
    manifest = []
    for item in SOURCES:
        ok = download(item)
        manifest.append({
            **item,
            "local_path": "data/" + item["filename"],
            "downloaded": ok,
            "download_date": time.strftime("%Y-%m-%d"),
            "allowed_roles": ["Admin", item["department"]],
            "version": 1,
        })

    (DATA / "metadata.json").write_text(
        json.dumps(manifest, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )
    success = sum(x["downloaded"] for x in manifest)
    print(f"\nDownload finished: {success}/{len(manifest)} documents.")
    print(f"Metadata saved to: {DATA / 'metadata.json'}")
    if success == 0:
        print("No files were downloaded. Check your internet connection or the source URLs.")

if __name__ == "__main__":
    main()
