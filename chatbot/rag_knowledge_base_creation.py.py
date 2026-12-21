import json
import os
import hashlib
import shutil
from langchain_chroma import Chroma
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_core.documents import Document

# Configuration
JSON_FILE = "sila_park_full_knowledge.json"
PERSIST_DIRECTORY = "./chroma_db"

ANCHOR_DOCUMENTS = [
    {
        "content": (
            "I Giganti della Sila (The Giants of Sila) is a Biogenetic Guided Nature Reserve "
            "located within the Sila National Park in Calabria, southern Italy. "
            "It is NOT the same as Sila National Park. "
            "It is a smaller, distinct reserve managed by FAI – Fondo Ambiente Italiano "
            "(the Italian National Trust) since 2016, when it was entrusted by the Sila National Park Authority. "
            "The reserve is famous for its monumental Laricio Pines (Pinus nigra ssp. laricio) "
            "that are up to 350 years old, reach 45 metres in height, and have trunk diameters of up to 2 metres. "
            "These trees are considered the last living witnesses of the ancient Silva Bruzia celebrated by Latin writers. "
            "Other names for this reserve: Giganti della Sila, Giants of Sila, Sila Giants, I Giganti, the reserve."
        ),
        "category": "identity_anchor",
        "type": "anchor",
        "source": "knowledge_base_anchor",
    },
    {
        "content": (
            "The Giants of Sila reserve contains approximately 58 monumental Laricio Pine trees "
            "(Pinus nigra ssp. laricio), over 100 years old on average, planted in the 17th century "
            "by the Barons Mollo. The forest also includes mountain maples. "
            "The trees can reach up to 45 metres in height with trunks up to 2 metres wide. "
            "The reserve sits on the Sila plateau in the Calabrian Apennines. "
            "It is a Biogenetic Guided Nature Reserve, meaning its primary goal is to study, "
            "genetically conserve, and protect the historical-natural heritage of the ancient forest. "
            "Human intervention is minimal so that the natural evolution of the forest can be observed."
        ),
        "category": "nature_guide",
        "type": "anchor",
        "source": "knowledge_base_anchor",
    },
    {
        "content": (
            "The Casino Mollo is a 17th-century hunting lodge located inside the I Giganti della Sila reserve. "
            "It was donated to FAI (Fondo Ambiente Italiano) in 2016 by Maria Silvia, Beatrice, and Giovanna Mollo "
            "in memory of their brother Vincenzo Maria. "
            "FAI is restoring the Casino Mollo to become a visitor centre telling the history of the reserve "
            "from the 17th century to today. "
            "The Mollo family, who were Barons, originally owned the nearby hunting lodge and commissioned "
            "the planting of the Laricio Pines in the 17th century."
        ),
        "category": "history_general",
        "type": "anchor",
        "source": "knowledge_base_anchor",
    },
    {
        "content": (
            "Visiting I Giganti della Sila: The reserve is open to the public. "
            "Opening hours vary by season: "
            "April–May: Tuesday–Friday 10:00–16:00, Saturday–Sunday 10:00–17:00. "
            "June: Tuesday–Sunday 10:00–17:00. "
            "July–August–September: Monday–Sunday 10:00–18:00. "
            "October: Tuesday–Friday 10:00–16:00, Saturday–Sunday 10:00–17:00. "
            "November: Thursday–Sunday 10:00–14:00. "
            "The reserve is closed in winter. Last admission 30 minutes before closing. "
            "Guided tours last approximately 1 hour. "
            "Contact: faisila@fondoambiente.it | Phone: +39 366 615 2986. "
            "Standard ticket: €6. Reduced (students up to 25): €4. FAI members: free. "
            "Family ticket (2 adults + 2 children): €14. Children under 5: free. "
            "Dogs are allowed on a leash. Comfortable shoes are recommended."
        ),
        "category": "visit_info",
        "type": "anchor",
        "source": "knowledge_base_anchor",
    },
    {
        "content": (
            "How to reach I Giganti della Sila reserve by car: "
            "From the Tyrrhenian side or A2 motorway: take the A2 motorway, exit at Cosenza (South or North), "
            "then continue towards Camigliatello Silano on the SS 107 (Silana-Crotonese) until the exit "
            "for 'Croce di Magara'. Follow signs for 3 km to reach the reserve. "
            "From the Ionian side: from SS 106 near Crotone, take the SS 107 to the 'Croce di Magara' exit, "
            "then follow signs for 3 km. "
            "The nearest accommodation is Hotel Tasso, Via Tasso, 87052 Spezzano Sila (CS). "
            "The reserve is located in the municipality of Spezzano della Sila."
        ),
        "category": "visit_info",
        "type": "anchor",
        "source": "knowledge_base_anchor",
    },
]

# These content fragments are website boilerplate, not useful knowledge.
# They waste retrieval slots and confuse the model with irrelevant text.
BOILERPLATE_PATTERNS = [
    "P.I.:",
    "C.F.:",
    "PEC:",
    "RUNTS",
    "Cookie",
    "cookie",
    "Privacy Policy",
    "Terms of Service",
    "scan the QR",
    "App Store",
    "Google Play",
    "Trustpilot",
    "komoot",
    "join 45 million",
]


def is_boilerplate(text: str) -> bool:
    """Returns True if the text is website boilerplate with no informational value."""
    if len(text.strip()) < 40:
        return True
    return any(pattern in text for pattern in BOILERPLATE_PATTERNS)


def load_data() -> list[Document]:
    """Loads the JSON and converts it to LangChain Documents, with anchor docs first."""
    if not os.path.exists(JSON_FILE):
        raise FileNotFoundError(f"File {JSON_FILE} not found. Run the scraper first!")

    # Build anchor documents first — they will always be at the start of
    # the corpus and tend to get retrieved for any entity-related query.
    documents: list[Document] = []
    for entry in ANCHOR_DOCUMENTS:
        doc = Document(
            page_content=entry["content"],
            metadata={
                "source": entry["source"],
                "category": entry["category"],
                "type": entry["type"],
            },
        )
        documents.append(doc)
    print(f"Added {len(ANCHOR_DOCUMENTS)} anchor documents.")

    # Load scraped data
    with open(JSON_FILE, "r", encoding="utf-8") as f:
        data = json.load(f)

    print(f"Loading {len(data)} scraped chunks...")

    seen_hashes: set[str] = set()
    skipped_boilerplate = 0
    skipped_duplicate = 0

    for entry in data:
        content = entry.get("content", "").strip()

        # Filter boilerplate
        if is_boilerplate(content):
            skipped_boilerplate += 1
            continue

        # Deduplicate by content hash
        content_hash = hashlib.md5(content.encode()).hexdigest()
        if content_hash in seen_hashes:
            skipped_duplicate += 1
            continue
        seen_hashes.add(content_hash)

        metadata = {
            "source": entry.get("source_url", ""),
            "category": entry.get("category", "general"),
            "type": entry.get("type", "text"),
        }
        documents.append(Document(page_content=content, metadata=metadata))

    print(
        f"Scraped docs loaded: {len(documents) - len(ANCHOR_DOCUMENTS)} "
        f"(skipped {skipped_boilerplate} boilerplate, {skipped_duplicate} duplicates)"
    )
    return documents


def create_vector_db(documents: list[Document]) -> None:
    """Creates the Vector Database from documents."""

    if os.path.exists(PERSIST_DIRECTORY):
        shutil.rmtree(PERSIST_DIRECTORY)

    print("Initializing Embedding Model (all-MiniLM-L6-v2)...")
    embeddings = HuggingFaceEmbeddings(model_name="sentence-transformers/all-MiniLM-L6-v2")

    print(f"Saving {len(documents)} documents to {PERSIST_DIRECTORY}...")
    Chroma.from_documents(
        documents=documents,
        embedding=embeddings,
        persist_directory=PERSIST_DIRECTORY,
    )
    print("Indexing complete. The knowledge base is ready.")


if __name__ == "__main__":
    docs = load_data()
    create_vector_db(docs)
