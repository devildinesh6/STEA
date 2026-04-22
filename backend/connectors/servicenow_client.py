# backend/connectors/servicenow_client.py
# ============================================================
# ServiceNow Table API Client
# Handles all communication with ServiceNow instance
# ============================================================

import requests # type: ignore
import os
import urllib3
from dotenv import load_dotenv # type: ignore

urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
load_dotenv()

class ServiceNowClient:
    """
    Client for interacting with ServiceNow Table API.
    Think of this like our boto3 client but for ServiceNow.
    """

    def __init__(self):
        self.instance   = os.getenv("SNOW_INSTANCE")
        self.username   = os.getenv("SNOW_USERNAME")
        self.password   = os.getenv("SNOW_PASSWORD")
        self.headers    = {
            "Content-Type"  : "application/json",
            "Accept"        : "application/json"
        }
        self.auth = (self.username, self.password)

    def _build_url(self, table, sys_id=None):
        """
        Builds the Table API URL.
        
        Examples:
          table="incident"          → /api/now/table/incident
          table="incident", sys_id  → /api/now/table/incident/{sys_id}
        """
        base = f"{self.instance}/api/now/table/{table}"
        return f"{base}/{sys_id}" if sys_id else base

    # ─────────────────────────────────────────
    # GET - Fetch incidents
    # ─────────────────────────────────────────

    def get_incident(self, sys_id):
        """
        Fetch a single incident by sys_id.
        sys_id is ServiceNow's unique record ID.
        """
        url = self._build_url("incident", sys_id)

        response = requests.get(
            url,
            auth=self.auth,
            headers=self.headers,
            verify=False
        )
        response.raise_for_status()
        return response.json()["result"]

    def get_incidents(self, limit=10, query=None):
        """
        Fetch multiple incidents.
        
        Args:
            limit: How many incidents to return
            query: ServiceNow encoded query string
                   e.g. "state=1^priority=2" means
                   state=New AND priority=High
        """
        url = self._build_url("incident")
        params = {
            "sysparm_limit"  : limit,
            "sysparm_query"  : query or "active=true",
            "sysparm_fields" : (
                "sys_id,number,short_description,"
                "description,state,priority,"
                "category,caller_id,assigned_to,"
                "work_notes,sys_created_on"
            )
        }

        response = requests.get(
            url,
            auth=self.auth,
            headers=self.headers,
            params=params,
            verify=False
        )
        response.raise_for_status()
        return response.json()["result"]

    def get_new_incidents(self, limit=10):
        """
        Fetch only NEW incidents that need enrichment.
        State 1 = New in ServiceNow
        """
        return self.get_incidents(
            limit=limit,
            query="state=1^active=true"
        )

    # ─────────────────────────────────────────
    # POST - Create new incident
    # ─────────────────────────────────────────

    def create_incident(self, title, description,
                        category="software", priority=3,
                        caller="admin"):
        """
        Create a new incident in ServiceNow.
        
        Priority values:
          1 = Critical
          2 = High
          3 = Moderate  ← default
          4 = Low
        """
        url = self._build_url("incident")
        payload = {
            "short_description" : title,
            "description"       : description,
            "category"          : category,
            "priority"          : str(priority),
            "caller_id"         : caller,
            "state"             : "1"  # 1 = New
        }

        response = requests.post(
            url,
            auth=self.auth,
            headers=self.headers,
            json=payload,
            verify=False
        )
        response.raise_for_status()
        return response.json()["result"]

    # ─────────────────────────────────────────
    # PATCH - Update existing incident
    # ─────────────────────────────────────────

    def update_incident(self, sys_id, updates):
        """
        Update an existing incident.
        
        Args:
            sys_id  : ServiceNow record ID
            updates : dict of fields to update
        
        Example:
            update_incident(sys_id, {
                "work_notes" : "Please provide error code",
                "state"      : "2"
            })
        """
        url = self._build_url("incident", sys_id)

        response = requests.patch(
            url,
            auth=self.auth,
            headers=self.headers,
            json=updates,
            verify=False
        )
        response.raise_for_status()
        return response.json()["result"]

    def add_enrichment_checklist(self, sys_id, checklist_message):
        """
        Adds the AI-generated enrichment checklist to a ticket.
        Updates work_notes + changes state to Awaiting User Input.
        
        State values:
          1  = New
          2  = In Progress
          3  = On Hold      ← we use this for Awaiting Input
          6  = Resolved
          7  = Closed
        """
        return self.update_incident(sys_id, {
            "work_notes"    : checklist_message,
            "state"         : "3",   # On Hold = Awaiting User Input
            "hold_reason"   : "4"    # 4 = Awaiting User Info
        })

    def mark_enriched(self, sys_id):
        """
        Marks ticket as enriched and ready for support team.
        Changes state back to In Progress.
        """
        return self.update_incident(sys_id, {
            "state"      : "2",  # In Progress
            "work_notes" : "✅ Ticket has been enriched with required information. Assigning to support team."
        })
    
    def get_on_hold_incidents(self, limit=20):
        """
        Fetch tickets currently On Hold (state=3).
        These are tickets waiting for user response
        after enrichment checklist was posted.

        State 3 = On Hold = Awaiting User Info
        """
        return self.get_incidents(
            limit=limit,
            query="state=3^active=true^hold_reason=4"
        )

    def get_ticket_comments(self, sys_id):
        """
        Fetch comments from a ticket.
        Users reply here after seeing the checklist.

        Uses sys_journal_field table which stores
        all comments and work notes in ServiceNow.

        Args:
            sys_id: ServiceNow incident sys_id

        Returns:
            list of comment dicts with value and timestamp
        """
        try:
            url    = f"{self.instance}/api/now/table/sys_journal_field"
            params = {
                "sysparm_query"  : (
                    f"element_id={sys_id}"
                    f"^element=comments"    # comments only
                                            # not work_notes
                ),
                "sysparm_fields" : "value,sys_created_on",
                "sysparm_orderby": "sys_created_on",
                "sysparm_limit"  : 10
            }
            response = requests.get(
                url,
                auth    = self.auth,
                headers = self.headers,
                params  = params,
                verify=False
            )
            response.raise_for_status()
            return response.json().get("result", [])

        except Exception as e:
            return []

    def resolve_incident(self, sys_id, resolution_note=""):
        """
        Resolve a ticket automatically.
        Called when user confirms issue is fixed.

        State 6 = Resolved in ServiceNow

        Args:
            sys_id          : ServiceNow incident sys_id
            resolution_note : What the user said to resolve
        """
        note = resolution_note or "User confirmed issue resolved."
        return self.update_incident(sys_id, {
            "state"      : "6",
            "close_code" : "Resolved by caller",
            "close_notes": (
                f"✅ Auto-resolved by STEA\n"
                f"User confirmed: {note}"
            ),
            "work_notes" : (
                "🤖 STEA detected user confirmation.\n"
                "Ticket automatically resolved. ✅"
            )
        })