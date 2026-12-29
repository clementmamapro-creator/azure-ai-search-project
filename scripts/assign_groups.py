"""
Step 2 — write the allowed Entra ID groups on every chunk already indexed.

Run:  python -m scripts.assign_groups          (dry run, shows what would change)
      python -m scripts.assign_groups --apply  (writes to the index)

Rules come from security/group_mapping.json (folder -> groups). A chunk whose
path matches no rule gets an empty list, so nobody can see it (fail closed).

In production, groups are usually set during ingestion instead (blob metadata
or the source system's permissions, mapped into the index by the indexer).
This script is the simplest way to practice on an index that already exists.

Étape 2 : écrire les groupes autorisés sur chaque chunk déjà indexé.
"""
import base64
import json
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient

from security.audit import audit
from security.filters import GROUP_FIELD, clean_groups

load_dotenv()

KEY_FIELD = os.getenv("SEARCH_INDEX_KEY_FIELD", "chunk_id")
PATH_FIELD = "metadata_storage_path"
MAPPING = json.loads(
    (Path(__file__).resolve().parent.parent / "security" / "group_mapping.json").read_text(encoding="utf-8")
)


def decode_path(value):
    """The indexer often stores the blob path base64-encoded. Decode it if so."""
    if not value or value.startswith("http"):
        return value or ""
    try:
        padded = value + "=" * (-len(value) % 4)
        return base64.urlsafe_b64decode(padded).decode("utf-8", errors="ignore")
    except Exception:
        return value


def groups_for(path):
    for rule in MAPPING["rules"]:
        if rule["path_contains"] in path:
            return clean_groups(rule["groups"])
    return []


def main(apply=False):
    client = SearchClient(
        os.environ["SEARCH_SERVICE_ENDPOINT"],
        os.environ["SEARCH_INDEX_NAME"],
        AzureKeyCredential(os.environ["SEARCH_SERVICE_ADMIN_KEY"]),
    )

    updates, unmatched = [], 0
    for doc in client.search("*", select=[KEY_FIELD, PATH_FIELD]):
        path = decode_path(doc.get(PATH_FIELD))
        groups = groups_for(path)
        if not groups:
            unmatched += 1
        updates.append({KEY_FIELD: doc[KEY_FIELD], GROUP_FIELD: groups})

    print(f"{len(updates)} chunks found, {unmatched} with no matching rule (will stay invisible).")
    if not apply:
        for u in updates[:10]:
            print("  ", u)
        print("Dry run. Add --apply to write.")
        return

    for i in range(0, len(updates), 1000):  # the API accepts up to 1000 docs per batch
        client.merge_documents(updates[i:i + 1000])
    audit("GROUPS_ASSIGNED", user="script", chunks=len(updates), unmatched=unmatched)
    print("Done.")


if __name__ == "__main__":
    main(apply="--apply" in sys.argv)
