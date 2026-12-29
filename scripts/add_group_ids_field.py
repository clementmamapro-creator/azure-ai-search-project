"""
Step 1 — add the `group_ids` field to the existing index.

Run once:  python -m scripts.add_group_ids_field

Needs an ADMIN key (SEARCH_SERVICE_ADMIN_KEY), not the query key: changing an
index schema is an admin operation. Adding a field to an existing index is
allowed; existing documents simply have no value for it until step 2.

Étape 1 : ajouter le champ `group_ids` à l'index (une seule fois, clé admin).
"""
import os

from dotenv import load_dotenv
from azure.core.credentials import AzureKeyCredential
from azure.search.documents.indexes import SearchIndexClient
from azure.search.documents.indexes.models import SearchField, SearchFieldDataType

from security.filters import GROUP_FIELD

load_dotenv()


def main():
    client = SearchIndexClient(
        os.environ["SEARCH_SERVICE_ENDPOINT"],
        AzureKeyCredential(os.environ["SEARCH_SERVICE_ADMIN_KEY"]),
    )
    index = client.get_index(os.environ["SEARCH_INDEX_NAME"])

    if any(f.name == GROUP_FIELD for f in index.fields):
        print(f"'{GROUP_FIELD}' already exists in {index.name}: nothing to do.")
        return

    index.fields.append(
        SearchField(
            name=GROUP_FIELD,
            type=SearchFieldDataType.Collection(SearchFieldDataType.String),
            filterable=True,   # needed for the security filter
            searchable=False,  # nobody searches by group ID
            retrievable=False, # never sent back to the browser
        )
    )
    client.create_or_update_index(index)
    print(f"Added '{GROUP_FIELD}' to {index.name}.")


if __name__ == "__main__":
    main()
