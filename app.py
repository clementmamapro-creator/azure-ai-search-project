import os
from flask import Flask, request, render_template, redirect, url_for
from dotenv import load_dotenv

# Import search namespaces
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient

from security.audit import audit
from security.entra_auth import AuthError, get_current_user
from security.filters import AccessDenied, build_group_filter, combine_filters


app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY") or os.urandom(24)

# Azure Search constants
load_dotenv()
search_endpoint = os.getenv('SEARCH_SERVICE_ENDPOINT')
search_key = os.getenv('SEARCH_SERVICE_QUERY_KEY')
search_index = os.getenv('SEARCH_INDEX_NAME')

# Wrapper function for request to search index
def search_query(search_text, user_groups, filter_by=None, sort_order=None):
    try:
        # Security filter first: the user only gets chunks of their Entra ID groups.
        filter_by = combine_filters(build_group_filter(user_groups), filter_by)

        azure_credential = AzureKeyCredential(search_key)
        search_client = SearchClient(search_endpoint, search_index, azure_credential)

        results = search_client.search(
            search_text,
            search_mode="any",
            include_total_count=True,
            filter=filter_by,
            order_by=sort_order,
            top=10,
            select=[
                "chunk",
                "title",
                "keyPhrases",
                "persons",
                "locations",
                "metadata_storage_path"
            ]
        )

        return list(results)  # convert iterator → list

    except Exception as ex:
        raise ex

# Home page route
@app.route("/")
def home():
    return render_template("default.html")

# Search results route
@app.route("/search", methods=['GET'])
def search():
    try:
        search_text = request.args["search"]
        user, groups = get_current_user()

        results = search_query(search_text, groups)
        audit("SEARCH_OK", user, query=search_text, groups=groups,
              returned=[r.get("title") for r in results])

        return render_template(
            "search.html",
            search_results=results,
            search_terms=search_text
        )


    except AuthError as error:
        audit("AUTH_FAILED", "anonymous", reason=str(error))
        return render_template("error.html", error_message=error), 401
    except AccessDenied as error:
        audit("ACCESS_DENIED", user, query=search_text, reason=str(error))
        return render_template("error.html", error_message=error), 403
    except Exception as error:
        return render_template("error.html", error_message=error)

if __name__ == "__main__":
    app.run(debug=True)
