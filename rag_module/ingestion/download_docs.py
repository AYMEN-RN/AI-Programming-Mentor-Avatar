
import json
import time
from pathlib import Path

import requests
from bs4 import BeautifulSoup


BASE_URL = "https://docs.python.org/3/"

DOCUMENTATION_PAGES = [
    "tutorial/introduction.html",
    "tutorial/controlflow.html",
    "tutorial/datastructures.html",
    "tutorial/errors.html",
    "tutorial/classes.html",
    "tutorial/modules.html",
    "library/exceptions.html",
    "library/stdtypes.html",
    "reference/expressions.html",
]

OUTPUT_DIR = Path(__file__).resolve().parents[1] / "data" / "raw"
OUTPUT_FILE = OUTPUT_DIR / "python_docs.jsonl"

HEADERS = {
    "User-Agent": "PythonRAGStudentProject/1.0"
}


def extract_document(url: str) -> dict | None:
    """Download a Python documentation page and extract its main text."""

    try:
        response = requests.get(
            url,
            headers=HEADERS,
            timeout=20
        )
        response.raise_for_status()

        # La documentation officielle Python utilise UTF-8
        html = response.content.decode("utf-8")
        soup = BeautifulSoup(html, "html.parser")

        # Extract the main documentation content.
        content = (
            soup.find("main")
            or soup.find("div", {"role": "main"})
            or soup.find("body")
        )

        if content is None:
            print(f"[WARNING] No content found: {url}")
            return None

        # Remove navigation and other irrelevant elements.
        for element in content.select(
            "nav, footer, script, style, .sphinxsidebar, .related"
        ):
            element.decompose()

        title_tag = soup.find("h1") or soup.find("title")
        title = title_tag.get_text(" ", strip=True) if title_tag else url

        text = content.get_text(separator="\n", strip=True)

        if not text:
            print(f"[WARNING] Empty document: {url}")
            return None

        return {
            "title": title,
            "url": url,
            "source": "official_python_documentation",
            "content": text
        }

    except requests.RequestException as error:
        print(f"[ERROR] Could not download {url}: {error}")
        return None


def main():
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    documents = []

    for page in DOCUMENTATION_PAGES:
        url = BASE_URL + page

        print(f"Downloading: {url}")

        document = extract_document(url)

        if document:
            documents.append(document)
            print(f"[OK] {document['title']}")

        time.sleep(0.3)

    with OUTPUT_FILE.open("w", encoding="utf-8") as file:
        for document in documents:
            file.write(json.dumps(document, ensure_ascii=False) + "\n")

    print("\n========== INGESTION SUMMARY ==========")
    print(f"Documents collected: {len(documents)}")
    print(f"Output file: {OUTPUT_FILE}")
    print("=======================================")


if __name__ == "__main__":
    main()
