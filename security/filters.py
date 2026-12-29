"""
Security trimming filter for Azure AI Search.

Each chunk in the index carries a `group_ids` field (Collection(Edm.String))
holding the Entra ID group object IDs allowed to read it. At query time we only
return chunks that share at least one group with the signed-in user.

Filtre de sécurité : un utilisateur ne voit que les chunks dont au moins un
groupe Entra ID est aussi l'un de ses groupes.
"""
import re

GROUP_FIELD = "group_ids"

# Entra ID group object IDs are GUIDs. Anything else is rejected, which also
# prevents OData injection through a crafted group value.
_GUID = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


class AccessDenied(Exception):
    """Raised when a user has no usable group: we never search without a filter."""


def clean_groups(groups):
    """Keep only well-formed, unique GUIDs, in a stable order."""
    seen, out = set(), []
    for g in groups or []:
        g = str(g).strip().lower()
        if _GUID.match(g) and g not in seen:
            seen.add(g)
            out.append(g)
    return out


def build_group_filter(groups):
    """
    Return the OData filter for the user's groups, e.g.
        group_ids/any(g: search.in(g, 'id1,id2', ','))

    search.in is used instead of a chain of `eq ... or ...`: it stays fast
    with hundreds of groups.

    Fail closed: no valid group means no search at all.
    """
    valid = clean_groups(groups)
    if not valid:
        raise AccessDenied("No valid Entra ID group for this user: search refused.")
    return f"{GROUP_FIELD}/any(g: search.in(g, '{','.join(valid)}', ','))"


def combine_filters(security_filter, user_filter=None):
    """
    Add the security filter to an optional business filter.
    The security filter is always applied, never replaced.
    """
    if user_filter:
        return f"({security_filter}) and ({user_filter})"
    return security_filter
