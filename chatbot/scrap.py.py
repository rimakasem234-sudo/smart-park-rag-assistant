import requests
from bs4 import BeautifulSoup
from deep_translator import GoogleTranslator
import time
import json
import random
import unicodedata

# SOURCE CONFIGURATION
TARGETS = [
    # Official FAI pages — primary authority on the reserve
    {
        "url": "https://fondoambiente.it/luoghi/i-giganti-della-sila",
        "category": "history_general",
    },
    {
        "url": "https://fondoambiente.it/luoghi/i-giganti-della-sila/visita",
        "category": "visit_info",
    },
    # Calabria tourism official guide
    {
        "url": "https://calabriastraordinaria.it/en/places/the-giants-of-sila-nature-reserve",
        "category": "nature_guide",
    },
    # Hiking overview — trails and landscape context
    {
        "url": "https://www.komoot.com/guide/501775/hiking-around-sila-national-park",
        "category": "trails_hiking",
    },
    # Italian Wikipedia — very dense factual content about the reserve itself
    {
        "url": "https://it.wikipedia.org/wiki/Riserva_naturale_orientata_biogenetica_I_Giganti_della_Sila",
        "category": "history_general",
    },
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    )
}

# Boilerplate patterns to discard before saving
BOILERPLATE_FRAGMENTS = [
    "cookie", "privacy policy", "terms of service", "javascript",
    "P.I.:", "C.F.:", "PEC:", "scan the QR", "App Store", "Google Play",
    "Trustpilot", "join 45 million", "RUNTS", "newsletter",
    "subscribe", "follow us", "social media", "@",
]


def clean_text(text: str) -> str:
    """Normalise whitespace."""
    if not text:
        return ""
    # Normalise unicode
    text = unicodedata.normalize("NFKC", text)
    return " ".join(text.split())


def is_boilerplate(text: str) -> bool:
    """Return True for navigation/footer/cookie fragments with no knowledge value."""
    lower = text.lower()
    if len(text) < 60:
        return True
    return any(fragment.lower() in lower for fragment in BOILERPLATE_FRAGMENTS)


def looks_italian(text: str) -> bool:
    italian_markers = [
        " il ", " la ", " le ", " gli ", " un ", " una ", " dei ", " delle ",
        " del ", " della ", " dello ", " nella ", " nelle ", " negli ",
        " questo ", " questa ", " questi ", " queste ",
        " che ", " con ", " per ", " dal ", " dalla ",
    ]
    lower = " " + text.lower() + " "
    return any(marker in lower for marker in italian_markers)


def scrape_and_translate(targets: list[dict]) -> list[dict]:
    data_knowledge_base: list[dict] = []
    translator = GoogleTranslator(source="auto", target="en")

    print("Starting enhanced scraping for I Giganti della Sila...")

    for target in targets:
        url = target["url"]
        category = target["category"]
        print(f"\nFetching ({category}): {url}")

        try:
            response = requests.get(url, headers=HEADERS, timeout=15)
            if response.status_code != 200:
                print(f"  ✗ HTTP {response.status_code}")
                continue

            soup = BeautifulSoup(response.content, "html.parser")

            # Remove script / style / nav / footer noise before parsing
            for tag in soup(["script", "style", "nav", "footer", "header", "aside"]):
                tag.decompose()

            content_blocks = soup.find_all(["h1", "h2", "h3", "p", "li", "article"])

            page_content: list[dict] = []
            for block in content_blocks:
                original_text = block.get_text(strip=True)

                if is_boilerplate(original_text):
                    continue

                if not (60 <= len(original_text) <= 3000):
                    continue

                try:
                    if looks_italian(original_text):
                        translated_text = translator.translate(original_text)
                        time.sleep(random.uniform(0.6, 1.8))
                    else:
                        translated_text = original_text

                    if not translated_text:
                        continue

                    entry = {
                        "source_url": url,
                        "category": category,
                        "type": block.name,
                        "content": clean_text(translated_text),
                    }
                    page_content.append(entry)

                except Exception as e:
                    print(f"  Translation error (retrying in 3s): {e}")
                    time.sleep(3)

            # Deduplicate by content within this page
            unique_content = list({v["content"]: v for v in page_content}.values())
            data_knowledge_base.extend(unique_content)
            print(f"  ✓ Saved {len(unique_content)} unique blocks.")

        except Exception as e:
            print(f"  ✗ Error scraping {url}: {e}")

    return data_knowledge_base


if __name__ == "__main__":
    scraped_data = scrape_and_translate(TARGETS)

    output_filename = "sila_park_full_knowledge.json"
    with open(output_filename, "w", encoding="utf-8") as f:
        json.dump(scraped_data, f, indent=4, ensure_ascii=False)

    print(f"\n✓ Success! Collected {len(scraped_data)} data points.")
    print(f"  Data saved to {output_filename}")
