# Azure AI Search Crash Course

This project is a crash course on using Azure AI Search to build intelligent search applications. The course demonstrates how to integrate Azure Cognitive Search with a Python Flask application to create a powerful and customizable search experience.

<img width="938" height="839" alt="image" src="https://github.com/user-attachments/assets/5b7b61eb-4a97-4b43-b226-1b9fb6d7dd65" />



<img width="860" height="618" alt="image" src="https://github.com/user-attachments/assets/c423f399-6413-4a56-9294-0062053c69b7" />

## Features
- **Flask Web Application**: A lightweight web framework for building the search interface.
- **Azure Cognitive Search Integration**: Leverage Azure's powerful search capabilities, including filtering, sorting, and faceted navigation.
- **Environment Configuration**: Use `.env` files to securely manage sensitive credentials.
- **Customizable Search Queries**: Modify search parameters such as filters, sort orders, and facets.

## Prerequisites
1. **Azure Subscription**: Ensure you have an active Azure subscription.
2. **Azure Cognitive Search Service**: Set up a search service in the Azure portal.
3. **Python Environment**: Install Python 3.8 or later.
4. **Dependencies**: Install required Python packages using `pip install -r requirements.txt`.

## Setup Instructions
1. Clone the repository:
   ```bash
   git clone <repository-url>
   cd AI-Search-Crash-Course/code
   ```
2. Create a `.env` file in the project root and add the following variables:
   ```env
   SEARCH_SERVICE_ENDPOINT=<your-search-service-endpoint>
   SEARCH_SERVICE_QUERY_KEY=<your-query-key>
   SEARCH_INDEX_NAME=<your-index-name>
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
4. Run the Flask application:
   ```bash
   python app.py
   ```

## File Structure
- `app.py`: Main Flask application file.
- `templates/`: HTML templates for the web interface.
- `static/`: Static assets like CSS and images.
- `requirements.txt`: Python dependencies.
- `.env`: Environment variables for Azure Cognitive Search credentials.

## Learn More
- [Azure Cognitive Search Documentation](https://learn.microsoft.com/en-us/azure/search/)
- [Flask Documentation](https://flask.palletsprojects.com/)

## License
This project is licensed under the MIT License.

---

## Security: Entra ID group filter (security trimming)
*Sécurité : filtre par groupes Entra ID*

Each chunk carries a `group_ids` field with the Entra ID groups allowed to read it.
At query time, the app adds a filter so a user only gets chunks from their own groups.
Forbidden chunks never leave the index, so they never reach the LLM.

*Chaque chunk porte les groupes Entra ID autorisés. À chaque question, l'application ajoute un filtre : l'utilisateur ne reçoit que les chunks de ses groupes.*

```
user signs in ─► Entra ID token (groups claim)
              ─► filter: group_ids/any(g: search.in(g, 'id1,id2', ','))
              ─► Azure AI Search returns only allowed chunks ─► LLM ─► answer
              ─► audit log (who, groups, documents returned)
```

| File | Role |
|---|---|
| `security/filters.py` | Builds the OData filter. No group → no search (fail closed). Rejects non-GUID values (OData injection). |
| `security/entra_auth.py` | Reads the user's groups: from the Entra ID token (`AUTH_MODE=entra`) or from demo users (`AUTH_MODE=demo`). |
| `security/audit.py` | One JSON line per search, optionally sent to Application Insights. |
| `scripts/add_group_ids_field.py` | Adds `group_ids` (filterable, not retrievable) to the index. |
| `scripts/assign_groups.py` | Writes groups on existing chunks from `security/group_mapping.json`. |
| `tests/test_security.py` | Unit tests, no Azure needed: `python -m pytest tests` |

### Try it / Essayer
1. Fill `.env` (including `SEARCH_SERVICE_ADMIN_KEY` for the scripts).
2. `python -m scripts.add_group_ids_field`
3. `python -m scripts.assign_groups` (dry run), then `python -m scripts.assign_groups --apply`
4. `python rag_app.py`, then open `/?as=alice` (brochures only), `/?as=bruno` (brochures + reviews) or `/?as=intern` (no group: refused).

### Production notes
- Set `AUTH_MODE=entra`, `ENTRA_TENANT_ID`, `ENTRA_API_AUDIENCE`, and enable the `groups` claim in the app registration.
- Above 200 groups Entra ID sends an "overage" pointer: groups must then come from Microsoft Graph (`/me/transitiveMemberOf`). The app refuses for now (fail closed).
- Better than `assign_groups.py`: set the groups during ingestion (blob metadata or source permissions mapped by the indexer), so new chunks are protected from the start.
